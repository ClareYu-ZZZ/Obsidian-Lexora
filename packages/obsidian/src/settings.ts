import { App, FuzzySuggestModal, Modal, Notice, PluginSettingTab, Setting, requestUrl } from 'obsidian';
import type ElpPlugin from './main';
import { fetchOpenaiTts } from './audio';
import { supplementSize } from './online-dict';
import { checkForUpdate } from './updates';

export interface ElpSettings {
  /** Vault-relative path to the dictionary csv (ECDICT format). */
  dictCsvPath: string;
  /** Base folder for all plugin data inside the vault. */
  baseFolder: string;
  /** Folders in which highlighting is active; empty = whole vault. */
  highlightScopes: string[];
  /** Also highlight mastered words (dimmed style). */
  includeMastered: boolean;
  /** Blur definitions in hover cards until mouseover (active recall). */
  blurDefinitions: boolean;
  highlightStyle: 'underline' | 'background';
  defaultBookId: string;
  /** Path of a known-words txt for one-shot import. */
  knownWordsPath: string;
  /** Pronounce the word right after collecting it. */
  autoPronounce: boolean;
  /** ---- P2 content pipeline ---- */
  feedsFile: string;
  lessonsFolder: string;
  mineLevels: string;
  maxWordsVideo: number;
  maxWordsArticle: number;
  maxSentences: number;
  minRank: number;
  /** ---- P3 companion worker ---- */
  workerUrl: string;
  workerToken: string;
  /** Piper 音色（空=服务默认） */
  ttsVoice: string;
  /** 单词发音源：词典真人读音 / 伴侣服务 TTS / 系统语音。 */
  wordAudioSource: 'dict' | 'worker' | 'system';
  /** 句子朗读引擎：worker=Piper（NAS 本地），openai=OpenAI TTS（ChatGPT 同款，带语气）。 */
  ttsProvider: 'worker' | 'openai';
  openaiKey: string;
  openaiVoice: string;
  openaiModel: string;
  /** ---- 欧路同步 ---- */
  eudicToken: string;
  eudicCategoryId: string;
  eudicCategoryName: string;
  eudicAutoSync: boolean;
  /** 词汇量测试历史 */
  vocabTests: Array<{ date: string; estimate: number }>;
  /** ---- Lexora Pro ---- */
  licenseKey: string;
  /** Unix ms when the 14-day trial started; absent = not started. */
  trialStartedAt?: number;
  /** 账号（worker 2.0）：登录 token、邮箱、/v1/me 缓存与时间、最近订单。 */
  accountToken?: string;
  accountEmail?: string;
  accountMe?: import('./account').AccountMe;
  accountMeAt?: number;
  /** licenseKey 是否由账号自动签发（退出登录时一并清除）。 */
  licenseKeyFromAccount?: boolean;
  lastOrderId?: string;
  /** 试用绑定的设备指纹（首台开始试用的设备；免费档单设备约束）。 */
  trialDeviceId?: string;
  /** Monthly lesson-generation counter. */
  lessonUsage?: { month: string; used: number };
  /** ---- 更新与统计 ---- */
  updateCheckEnabled: boolean;
  /** Bilibili SESSDATA（可选，仅用于拉取 CC 字幕；部分字幕需登录可见）。 */
  bilibiliSessdata?: string;
  /** YouTube Cookie（可选，仅本机直连 YouTube 时附带；用于绕过 bot 校验/看登录可见字幕）。 */
  youtubeCookie?: string;
  /** 官方推荐源缓存（控制台维护，7 天有效）。 */
  officialFeedsCache?: { at: number; feeds: Array<{ name: string; url: string; hint: string; region?: 'cn' | 'global' }> };
  /** 每篇教程最近学习位置（notePath → 句序/总句数/时间戳），上限 100 条按时间淘汰。 */
  lessonProgress?: Record<string, { idx: number; total: number; at: number }>;
  lastUpdateCheckAt?: number;
  lastNotifiedVersion?: string;
}

export const DEFAULT_SETTINGS: ElpSettings = {
  dictCsvPath: '',
  baseFolder: 'English',
  highlightScopes: [],
  includeMastered: false,
  blurDefinitions: false,
  highlightStyle: 'underline',
  defaultBookId: '',
  knownWordsPath: '',
  autoPronounce: true,
  feedsFile: 'English/feeds.json',
  lessonsFolder: '50-Resources/Lexora',
  mineLevels: 'cet6,ky,toefl,ielts,gre',
  maxWordsVideo: 35,
  maxWordsArticle: 25,
  maxSentences: 12,
  minRank: 6000,
  workerUrl: '',
  workerToken: '',
  ttsVoice: '',
  wordAudioSource: 'dict',
  ttsProvider: 'worker',
  openaiKey: '',
  openaiVoice: 'nova',
  openaiModel: 'gpt-4o-mini-tts',
  eudicToken: '',
  eudicCategoryId: '',
  eudicCategoryName: '',
  eudicAutoSync: false,
  vocabTests: [],
  licenseKey: '',
  updateCheckEnabled: true,
};

export function mineLevelsOf(s: ElpSettings): string[] {
  return s.mineLevels.split(',').map((x) => x.trim()).filter(Boolean);
}

export function booksFolder(s: ElpSettings): string {
  return `${s.baseFolder}/books`;
}

export function dictCacheFolder(s: ElpSettings): string {
  return `${s.baseFolder}/dict-cache`;
}

export function inScope(s: ElpSettings, path: string | undefined | null): boolean {
  if (!path || !path.endsWith('.md')) return false;
  // 排除插件数据子目录（词本/词库缓存/TTS 缓存），教程笔记本身要高亮
  for (const sub of ['books', 'dict-cache', 'tts-cache']) {
    if (path.startsWith(`${s.baseFolder}/${sub}/`)) return false;
  }
  // 教程目录始终高亮（生词表/长难句/全文都在这儿）
  const lessons = s.lessonsFolder.replace(/\/$/, '');
  if (lessons && (path === lessons || path.startsWith(lessons + '/'))) return true;
  if (s.highlightScopes.length === 0) return true;
  return s.highlightScopes.some((scope) => {
    const p = scope.trim().replace(/\/$/, '');
    return p !== '' && (path === p || path.startsWith(p + '/'));
  });
}

export class ElpSettingTab extends PluginSettingTab {
  constructor(app: App, private plugin: ElpPlugin) {
    super(app, plugin);
  }

  /**
   * Obsidian 1.13+ 声明式设置：全部设置项可被全局设置搜索索引。
   * display() 用同一份定义做命令式渲染，兼容 1.7.2–1.12。
   * 注意：本方法必须廉价且无副作用（Obsidian 在索引时会调用）。
   */
  getSettingDefinitions(): ElpGroupDef[] {
    const plugin = this.plugin;
    return [
      { type: 'group', heading: 'Pro 订阅', items: [
        { name: '账号', render: (s) => {
          const acct = plugin.account;
          s.setDesc(acct.loggedIn ? `已登录：${acct.email}。订阅、兑换码、邀请与设备管理都在主页「订阅」页签。` : '邮箱验证码登录，新账号自动获得 3 天 Pro 试用；购买与兑换在主页「订阅」页签完成。')
            .addButton((b) => b.setButtonText(acct.loggedIn ? '打开订阅页' : '登录 / 注册').setCta().onClick(() => void plugin.openHome('subscription')));
        } },
        { name: '状态', render: (s) => {
          s.setDesc(`${plugin.license.statusText()} · ${plugin.license.quotaText()}`)
            .addButton((b) => b.setButtonText('刷新').onClick(async () => {
              await plugin.license.refresh();
              this.rerender();
            }));
        } },
        { name: 'License key（旧版 / 离线）', desc: '登录账号后此处会自动填入服务端签发的离线凭证，无需手动管理。仍持有旧版 LEXORA1.… key 的用户可直接粘贴使用，或在订阅页的「兑换码」栏导入账号。', render: (s) => {
          s.addText((t) => {
            t.setPlaceholder('LEXORA1.…')
              .setValue(plugin.settings.licenseKey)
              .onChange((v) => { plugin.settings.licenseKey = v.trim(); });
            t.inputEl.addClass('elp-input-full');
          }).addButton((b) => b.setButtonText('应用').setCta().onClick(async () => {
            await plugin.saveSettings();
            const st = await plugin.license.refresh();
            new Notice(st.tier === 'pro' ? 'Pro 已激活 ✓' : (st.keyError ?? '未激活'));
            this.rerender();
          }));
        } },
      ] },

      { type: 'group', heading: 'Bilibili', items: [
        { name: 'SESSDATA（可选）', desc: '仅用于获取 CC 字幕（B 站部分字幕需登录可见）。浏览器登录 bilibili.com 后从 Cookie 中复制；只保存在本机，不会发送到任何第三方。', render: (s) => {
          s.addText((t) => {
            t.setValue(plugin.settings.bilibiliSessdata ?? '').onChange(async (v) => {
              plugin.settings.bilibiliSessdata = v.trim();
              await plugin.saveSettings();
            });
            t.inputEl.type = 'password';
            t.inputEl.addClass('elp-input-240');
          });
        } },
      ] },

      { type: 'group', heading: 'YouTube', items: [
        { name: 'Cookie（可选）', desc: '仅在你的网络能直连 YouTube 时有用：附在本机发往 youtube.com 的请求上，用于绕过机器人校验、获取登录可见字幕。浏览器登录 youtube.com 后复制完整 Cookie；只保存在本机，绝不发送到 Lexora 服务器或任何第三方。', render: (s) => {
          s.addText((t) => {
            t.setValue(plugin.settings.youtubeCookie ?? '').onChange(async (v) => {
              plugin.settings.youtubeCookie = v.trim();
              await plugin.saveSettings();
            });
            t.inputEl.type = 'password';
            t.inputEl.addClass('elp-input-240');
          }).addButton((b) => b.setButtonText('检测直连').onClick(async () => {
            const { probeOverseas } = await import('./yt-net');
            b.setButtonText('检测中…');
            const ok = await probeOverseas(plugin, true);
            b.setButtonText('检测直连');
            new Notice(ok ? '当前网络可直连 YouTube ✓ 境外源已启用' : '当前网络无法直连 YouTube，境外源保持隐藏');
          }));
        } },
      ] },

      { type: 'group', heading: '词典', items: [
        { name: '词典 CSV 路径', desc: 'vault 内的 ECDICT 格式 csv（插件不内置词库数据）。改动后需重建索引。', render: (s) => {
          s.addText((t) =>
            t.setPlaceholder('99-Meta/scripts/ecdict.csv')
              .setValue(plugin.settings.dictCsvPath)
              .onChange(async (v) => {
                plugin.settings.dictCsvPath = v.trim();
                await plugin.saveSettings();
              }),
          );
        } },
        { name: '词典索引', render: (s) => {
          s.setDesc('状态读取中…');
          void plugin.dict.meta().then((meta) => {
            s.setDesc(meta
              ? `已就绪：${meta.entries.toLocaleString()} 条，构建于 ${meta.builtAt.slice(0, 10)}`
              : '未构建。填好 csv 路径后点击右侧按钮。');
          });
          s.addButton((b) =>
            b.setButtonText('重建索引').setCta().onClick(async () => {
              await plugin.rebuildDictIndex();
              this.rerender();
            }),
          );
        } },
        { name: '本地补充词库', render: (s) => {
          s.setDesc('本地词库查不到的词会在线查询并自动存入 dict-cache/supplement.json，下次离线可用。');
          void supplementSize(plugin).then((n) => {
            s.setDesc(`已累积 ${n} 词。本地词库查不到的词（收词、悬停、复习时）会在线查询并自动存入 dict-cache/supplement.json，下次离线可用。`);
          });
        } },
      ] },

      { type: 'group', heading: '高亮', items: [
        { name: '高亮范围', desc: '只在这些文件夹内高亮，每行一个；留空 = 全库（插件数据目录除外）。', render: (s) => {
          s.addTextArea((t) =>
            t.setPlaceholder('50-Resources/YouTube\n50-Resources/Articles\n20-Notes')
              .setValue(plugin.settings.highlightScopes.join('\n'))
              .onChange(async (v) => {
                plugin.settings.highlightScopes = v.split('\n').map((x) => x.trim()).filter(Boolean);
                await plugin.saveSettings();
                plugin.refreshAll();
              }),
          );
        } },
        { name: '高亮样式', render: (s) => {
          s.addDropdown((d) =>
            d.addOptions({ underline: '下划线', background: '背景色' })
              .setValue(plugin.settings.highlightStyle)
              .onChange(async (v) => {
                plugin.settings.highlightStyle = v as ElpSettings['highlightStyle'];
                await plugin.saveSettings();
                plugin.applyBodyClasses();
              }),
          );
        } },
        { name: '高亮已掌握的词', desc: '开启后已掌握的词以淡化样式显示，关闭则完全不高亮。', render: (s) => {
          s.addToggle((t) =>
            t.setValue(plugin.settings.includeMastered).onChange(async (v) => {
              plugin.settings.includeMastered = v;
              await plugin.saveSettings();
              plugin.refreshAll();
            }),
          );
        } },
        { name: '悬停卡片模糊释义', desc: '先回忆，鼠标移到释义上才显示。', control: { type: 'toggle', key: 'blurDefinitions' } },
      ] },

      { type: 'group', heading: '单词本', items: [
        { name: '默认单词本', desc: '右键快速收词的目标词本。', render: (s) => {
          s.addDropdown((d) => {
            for (const b of plugin.store.listBooks()) d.addOption(b.id, b.name);
            const cur = plugin.settings.defaultBookId;
            if (cur && plugin.store.getBook(cur)) d.setValue(cur);
            d.onChange(async (v) => {
              plugin.settings.defaultBookId = v;
              await plugin.saveSettings();
            });
          }).addButton((b) =>
            b.setButtonText('新建词本').onClick(async () => {
              const name = `新词本 ${plugin.store.listBooks().length + 1}`;
              await plugin.store.createBook(name);
              plugin.refreshAll();
              this.rerender();
              new Notice(`已创建「${name}」，可在词本文件中改名`);
            }),
          );
        } },
        { name: '收词后自动发音', control: { type: 'toggle', key: 'autoPronounce' } },
      ] },

      { type: 'group', heading: '教程生成', items: [
        { name: '收词考试范围', desc: '逗号分隔：cet4,cet6,ky,toefl,ielts,gre；留空则纯按词频。', render: (s) => {
          s.addText((t) =>
            t.setValue(plugin.settings.mineLevels).onChange(async (v) => {
              plugin.settings.mineLevels = v.trim();
              await plugin.saveSettings();
            }),
          );
        } },
        { name: '每篇生词上限（视频 / 文章）', render: (s) => {
          s.addText((t) =>
            t.setValue(String(plugin.settings.maxWordsVideo)).onChange(async (v) => {
              plugin.settings.maxWordsVideo = parseInt(v, 10) || 35;
              await plugin.saveSettings();
            }),
          ).addText((t) =>
            t.setValue(String(plugin.settings.maxWordsArticle)).onChange(async (v) => {
              plugin.settings.maxWordsArticle = parseInt(v, 10) || 25;
              await plugin.saveSettings();
            }),
          );
        } },
        { name: '长难句条数 / 词频阈值', desc: '词频排名超过阈值的罕见词即使不带考试标签也收。', render: (s) => {
          s.addText((t) =>
            t.setValue(String(plugin.settings.maxSentences)).onChange(async (v) => {
              plugin.settings.maxSentences = parseInt(v, 10) || 12;
              await plugin.saveSettings();
            }),
          ).addText((t) =>
            t.setValue(String(plugin.settings.minRank)).onChange(async (v) => {
              plugin.settings.minRank = parseInt(v, 10) || 6000;
              await plugin.saveSettings();
            }),
          );
        } },
        { name: '教程输出目录', render: (s) => {
          s.addText((t) =>
            t.setValue(plugin.settings.lessonsFolder).onChange(async (v) => {
              plugin.settings.lessonsFolder = v.trim() || '50-Resources/Lexora';
              await plugin.saveSettings();
            }),
          );
        } },
      ] },

      { type: 'group', heading: '伴侣服务（elp-worker）', items: [
        { name: '服务地址', desc: 'NAS/本机上的 elp-worker，如 http://192.168.1.10:8321；无字幕媒体转写需要它。', render: (s) => {
          s.addText((t) =>
            t.setPlaceholder('http://<nas>:8321')
              .setValue(plugin.settings.workerUrl)
              .onChange(async (v) => {
                plugin.settings.workerUrl = v.trim();
                await plugin.saveSettings();
              }),
          );
        } },
        { name: '访问 token', desc: '服务启动时打印/LEXORA_TOKEN；局域网访问必填（配对可自动填写）。连接官方/托管 worker 时，这里直接填你的 Pro license key。', render: (s) => {
          s.addText((t) =>
            t.setValue(plugin.settings.workerToken).onChange(async (v) => {
              plugin.settings.workerToken = v.trim();
              await plugin.saveSettings();
            }),
          ).addButton((b) =>
            b.setButtonText('测试连接').onClick(async () => {
              const caps = await plugin.worker.capabilities();
              new Notice(caps
                ? `已连接 ${caps.name} · 转写:${caps.features.transcribe ? '✓' : '✗'} · TTS:${caps.features.tts ? '✓' : '✗'} · whisper ${caps.models?.whisper ?? '-'}`
                : '连接失败：检查地址 / token / 服务是否在跑');
            }),
          );
        } },
        { name: '配对', desc: '免抄 token：启动 worker 后 15 分钟内，输入地址和日志里打印的 6 位配对码即可自动完成配置（docker compose logs | grep 配对码）。', render: (s) => {
          s.addButton((b) =>
            b.setButtonText('配对…').setCta().onClick(() => {
              new WorkerPairModal(this.app, plugin, () => this.rerender()).open();
            }),
          );
        } },
        { name: '句子朗读引擎', desc: 'Piper 在 NAS 本地合成、免费；OpenAI TTS 即 ChatGPT 的朗读（带语气、更拟真），按量计费约 $0.015/千字，密钥只存本机。单词真人读音不受此影响。', control: { type: 'dropdown', key: 'ttsProvider', options: { worker: 'Piper（伴侣服务，免费）', openai: 'OpenAI TTS（ChatGPT 同款）' } } },
        { name: 'OpenAI API Key', desc: 'platform.openai.com → API keys。仅在引擎选 OpenAI 时使用。', render: (s) => {
          s.addText((t) => {
            t.inputEl.type = 'password';
            t.setPlaceholder('sk-…').setValue(plugin.settings.openaiKey);
            t.onChange(async (v) => {
              plugin.settings.openaiKey = v.trim();
              await plugin.saveSettings();
            });
          });
        } },
        { name: 'OpenAI 音色', desc: 'nova/shimmer 女声自然，onyx 男声沉稳，fable 英音叙事感；换音色后新合成生效（已缓存的句子不变）。', render: (s) => {
          s.addDropdown((d) => {
            for (const v of ['alloy', 'ash', 'ballad', 'coral', 'echo', 'fable', 'nova', 'onyx', 'sage', 'shimmer', 'verse']) {
              d.addOption(v, v);
            }
            d.setValue(plugin.settings.openaiVoice);
            d.onChange(async (v) => {
              plugin.settings.openaiVoice = v;
              await plugin.saveSettings();
            });
          }).addButton((b) => b.setButtonText('试听').onClick(async () => {
            const buf = await fetchOpenaiTts(plugin, "Hello! I'm your reading voice. Let's learn English together.");
            if (!buf) { new Notice('试听失败：检查 API Key 与网络'); return; }
            const url = URL.createObjectURL(new Blob([buf], { type: 'audio/mpeg' }));
            const audio = new Audio(url);
            audio.onended = () => URL.revokeObjectURL(url);
            void audio.play();
          }));
        } },
        { name: '单词发音源', desc: '单词/短语的读音来源。词典真人读音最清晰（同旧套件的实现，在线获取并缓存到 vault）；句子朗读始终走伴侣服务 TTS。', control: { type: 'dropdown', key: 'wordAudioSource', options: { dict: '词典真人读音（推荐）', worker: '伴侣服务 TTS', system: '系统语音' } } },
        { name: 'TTS 音色', desc: '来自伴侣服务的 Piper 音色列表；换音色后新合成的发音生效（已缓存的不变）。', render: (s) => {
          void plugin.worker.capabilities().then((caps) => {
            const voices = caps?.voices ?? [];
            s.addDropdown((d) => {
              d.addOption('', `服务默认（${caps?.models?.piper ?? 'auto'}）`);
              for (const v of voices) d.addOption(v, v);
              d.setValue(plugin.settings.ttsVoice);
              d.onChange(async (v) => {
                plugin.settings.ttsVoice = v;
                await plugin.saveSettings();
              });
            });
            if (!caps) s.setDesc('未连接伴侣服务，暂不可选（浏览器兑底音不受此项影响）。');
            s.addButton((b) =>
              b.setButtonText('试听').onClick(async () => {
                try {
                  const buf = await plugin.worker.tts(
                    'Learning English with Lexora feels natural and clear.',
                    plugin.settings.ttsVoice,
                  );
                  const url = URL.createObjectURL(new Blob([buf], { type: 'audio/wav' }));
                  const audio = new Audio(url);
                  audio.onended = () => URL.revokeObjectURL(url);
                  void audio.play();
                } catch (e) {
                  new Notice(`试听失败：${(e as Error).message}`);
                }
              }),
            );
          });
        } },
      ] },

      { type: 'group', heading: '欧路同步', items: [
        { name: '欧路开放 API token', desc: 'my.eudic.net → 开放 API 获取；只用于把生词推送到欧路生词本。', render: (s) => {
          s.addText((t) =>
            t.setValue(plugin.settings.eudicToken).onChange(async (v) => {
              plugin.settings.eudicToken = v.trim();
              await plugin.saveSettings();
            }),
          ).addButton((b) =>
            b.setButtonText('拉取词本列表').onClick(async () => {
              try {
                const cats = await plugin.eudic.listCategories();
                if (cats.length === 0) { new Notice('欧路账号里没有生词本'); return; }
                plugin.settings.eudicCategoryId = plugin.settings.eudicCategoryId || cats[0].id;
                this.eudicCats = cats;
                await plugin.saveSettings();
                new Notice(`拉到 ${cats.length} 个生词本`);
                this.rerender();
              } catch (e) {
                new Notice(`拉取失败：${(e as Error).message}`);
              }
            }),
          );
        } },
        { name: '目标生词本', render: (s) => {
          const cats = this.eudicCats;
          s.setDesc(plugin.settings.eudicCategoryName
            ? `当前：${plugin.settings.eudicCategoryName}（欧路词本存在于欧路 App，不会出现在 Lexora 单词本里；这里只是选择推送目标）`
            : '点上方「拉取词本列表」后选择');
          if (cats?.length) {
            s.addDropdown((d) => {
              for (const c of cats) d.addOption(c.id, c.name);
              if (plugin.settings.eudicCategoryId) d.setValue(plugin.settings.eudicCategoryId);
              d.onChange(async (v) => {
                plugin.settings.eudicCategoryId = v;
                plugin.settings.eudicCategoryName = cats.find((c) => c.id === v)?.name ?? '';
                await plugin.saveSettings();
              });
              const cur = cats.find((c) => c.id === plugin.settings.eudicCategoryId);
              if (cur) {
                plugin.settings.eudicCategoryName = cur.name;
                void plugin.saveSettings();
              }
            });
          }
        } },
        { name: '从欧路导入词本到 Lexora', desc: '把欧路生词本拉进来变成本地词本（同名复用），词卡自动用词库补全，高亮/复习/例句全套可用。', render: (s) => {
          s.addButton((b) =>
            b.setButtonText('选择并导入').setCta().onClick(async () => {
              try {
                const cats = await plugin.eudic.listCategories();
                if (cats.length === 0) { new Notice('欧路账号里没有生词本'); return; }
                new EudicPickModal(this.app, cats, (cat) => void plugin.eudic.importCategory(cat)).open();
              } catch (e) {
                new Notice(`拉取失败：${(e as Error).message}`);
              }
            }),
          );
        } },
        { name: '收词时自动同步到欧路', desc: '新收录的词自动推送到上面的生词本，手机欧路里继续背。', control: { type: 'toggle', key: 'eudicAutoSync' } },
      ] },

      { type: 'group', heading: '更新', items: [
        { name: '启动时检查更新', desc: '每天最多查询一次 GitHub Releases；发现新版本弹一次提示。', render: (s) => {
          s.addToggle((t) =>
            t.setValue(plugin.settings.updateCheckEnabled).onChange(async (v) => {
              plugin.settings.updateCheckEnabled = v;
              await plugin.saveSettings();
            }),
          ).addButton((b) =>
            b.setButtonText('立即检查').onClick(() => void checkForUpdate(plugin, true)),
          );
        } },
      ] },

      { type: 'group', heading: '导入', items: [
        { name: 'known-words.txt 路径', desc: '一行一个词；命令「导入已掌握词表」会读取它。', render: (s) => {
          s.addText((t) =>
            t.setPlaceholder('50-Resources/Vocabulary/known-words.txt')
              .setValue(plugin.settings.knownWordsPath)
              .onChange(async (v) => {
                plugin.settings.knownWordsPath = v.trim();
                await plugin.saveSettings();
              }),
          );
        } },
      ] },
    ];
  }

  /** 旧版（< 1.13）回退：用同一份定义命令式渲染。1.13+ 上 Obsidian 走声明式路径，不调用本方法。 */
  display(): void {
    const { containerEl } = this;
    containerEl.empty();
    for (const group of this.getSettingDefinitions()) {
      new Setting(containerEl).setName(group.heading).setHeading();
      for (const item of group.items) this.renderItem(containerEl, item);
    }
  }

  private renderItem(el: HTMLElement, item: ElpItemDef): void {
    const s = new Setting(el).setName(item.name);
    if (item.desc) s.setDesc(item.desc);
    if (item.render) { item.render(s); return; }
    const c = item.control;
    if (!c) return;
    const bag = this.plugin.settings as unknown as Record<string, unknown>;
    if (c.type === 'toggle') {
      s.addToggle((t) => t.setValue(Boolean(bag[c.key])).onChange(async (v) => {
        bag[c.key] = v;
        await this.plugin.saveSettings();
      }));
    } else if (c.type === 'dropdown') {
      s.addDropdown((d) => {
        d.addOptions(c.options ?? {});
        const cur = bag[c.key];
        d.setValue(typeof cur === 'string' ? cur : '');
        d.onChange(async (v) => {
          bag[c.key] = v;
          await this.plugin.saveSettings();
        });
      });
    } else {
      s.addText((t) => {
        if (c.placeholder) t.setPlaceholder(c.placeholder);
        const cur = bag[c.key];
        t.setValue(typeof cur === 'string' ? cur : '').onChange(async (v) => {
          bag[c.key] = v;
          await this.plugin.saveSettings();
        });
      });
    }
  }

  /** 重绘：1.13+ 走声明式 update()，旧版走 display()。 */
  private rerender(): void {
    const u = (this as unknown as { update?: () => void }).update;
    if (typeof u === 'function') u.call(this);
    else this.display();
  }

  private eudicCats?: Array<{ id: string; name: string }>;
}

type ElpControlDef =
  | { type: 'toggle'; key: string }
  | { type: 'text'; key: string; placeholder?: string }
  | { type: 'dropdown'; key: string; options: Record<string, string> };
type ElpItemDef =
  | { name: string; desc?: string; control: ElpControlDef; render?: never }
  | { name: string; desc?: string; render: (s: Setting) => void; control?: never };
type ElpGroupDef = { type: 'group'; heading: string; items: ElpItemDef[] };

class EudicPickModal extends FuzzySuggestModal<{ id: string; name: string }> {
  constructor(
    app: App,
    private cats: Array<{ id: string; name: string }>,
    private onPick: (c: { id: string; name: string }) => void,
  ) {
    super(app);
    this.setPlaceholder('选择要导入的欧路生词本');
  }
  getItems() { return this.cats; }
  getItemText(c: { id: string; name: string }): string { return c.name; }
  onChooseItem(c: { id: string; name: string }): void { this.onPick(c); }
}


/** 配对弹窗：地址 + 6 位配对码 → POST /v1/pair → 自动写入地址与 token。 */
class WorkerPairModal extends Modal {
  constructor(app: App, private plugin: ElpPlugin, private onDone: () => void) {
    super(app);
  }

  onOpen(): void {
    const { contentEl } = this;
    contentEl.createEl('h3', { text: '配对 elp-worker' });
    let url = this.plugin.settings.workerUrl || 'http://';
    let code = '';
    new Setting(contentEl)
      .setName('服务地址')
      .addText((t) => {
        t.setPlaceholder('http://<nas>:8321').setValue(url).onChange((v) => (url = v.trim()));
        t.inputEl.addClass('elp-input-220');
      });
    new Setting(contentEl)
      .setName('配对码')
      .setDesc('worker 启动日志里打印的 6 位数字')
      .addText((t) => t.setPlaceholder('123456').onChange((v) => (code = v.trim())));
    new Setting(contentEl).addButton((b) =>
      b.setButtonText('配对').setCta().onClick(async () => {
        const base = url.replace(/\/+$/, '');
        if (!/^https?:\/\//.test(base) || !/^\d{6}$/.test(code)) {
          new Notice('请填写完整地址（含 http://）和 6 位配对码');
          return;
        }
        try {
          const res = await requestUrl({
            url: `${base}/v1/pair`,
            method: 'POST',
            contentType: 'application/json',
            body: JSON.stringify({ code }),
            throw: false,
          });
          const body = res.json as { token?: string; detail?: string } | undefined;
        if (res.status !== 200 || !body?.token) {
            const detail = body?.detail ?? `HTTP ${res.status}`;
            new Notice(`配对失败：${detail}`);
            return;
          }
          this.plugin.settings.workerUrl = base;
          this.plugin.settings.workerToken = body.token;
          await this.plugin.saveSettings();
          const caps = await this.plugin.worker.capabilities();
          new Notice(caps ? `配对成功：${caps.name} ✓` : '已保存 token，但能力检查未通过，请点「测试连接」排查');
          this.close();
          this.onDone();
        } catch (e) {
          new Notice(`配对失败：${(e as Error).message}`);
        }
      }),
    );
  }

  onClose(): void {
    this.contentEl.empty();
  }
}
