# Lexora

**在 Obsidian 里学英语：把你喜欢的视频、播客和文章变成逐句精听的课程，生词收进单词本，按记忆曲线安排复习。**

*Learn English inside Obsidian: turn videos, podcasts and articles into sentence-by-sentence lessons, collect new words into word books, and review them with spaced repetition. The interface is in Chinese; an English summary is at the end.*

<p>
  <img src="docs/public/screenshots/notes.png" alt="学习笔记：继续上次学习与进度" width="720">
</p>

## 能做什么

- **订阅你想学的内容**：B 站 UP 主、YouTube 频道、播客、英文新闻和博客，或者直接用本地的视频、音频、文章
- **一键生成课程**：自动挑出值得学的生词和长难句，全文按句切分，每一句都能单独播放原声
- **逐句精听与跟读**：区间循环、变速、盲听，录下自己的跟读和原声对比，跟读进度一目了然
- **边读边收词**：笔记里的生词自动高亮，鼠标悬停看释义和例句，一键收进单词本
- **科学背单词**：FSRS 记忆算法安排复习；除了认词，还有听音辨意、听写、例句拼写等模式
- **数据都是你自己的**：课程、单词本都是 vault 里的普通 Markdown 和 JSON 文件，卸载插件也照样能看

<p>
  <img src="docs/public/screenshots/player.png" alt="播放器：逐句精听与跟读打卡" width="300">
  &nbsp;
  <img src="docs/public/screenshots/review.png" alt="背单词：听写模式，例句来自你学过的课程" width="520">
</p>

## 安装

1. 设置 → 第三方插件 → **浏览**，搜索 **Lexora**，安装并启用
2. 左侧边栏会出现 Lexora 图标，点它打开主页

> 之前用 BRAT 装过测试版？在 BRAT 里移除 `ClareYu-ZZZ/Obsidian-Lexora`，再从插件市场安装即可，设置、单词本和课程都会保留。

## 开始之前：必须做的一项配置

**导入词典**。生成课程时要靠词典判断哪些词值得学、属于哪个考试范围，所以第一次使用前需要导入一次（只需一次）：

1. 下载开源词典 [ECDICT](https://github.com/skywind3000/ECDICT) 仓库里的 `ecdict.csv`
2. 把它放进你的 vault 任意位置，例如 `99-Meta/ecdict.csv`
3. 打开 Lexora 设置 → **词典** → 「词典 CSV 路径」填上这个路径
4. 点「词典索引」右侧的 **重建索引**，等提示「词典就绪」即可

没导入词典时，查词悬停卡会自动在线获取释义，但生成课程会提示「词典索引未构建」。

## 第一节课

1. 打开主页 → **订阅中心** → 「＋ 添加来源」，从推荐源里挑一个订阅（比如 NPR 新闻播客），或粘贴任意 RSS、播客、B 站 UP 主主页、YouTube 频道链接
2. 在内容卡片上点 **生成教程**
3. 生成好的课程出现在 **学习笔记** 页，点开就能逐句听、跟读、收词
4. 收进单词本的词，到 **背单词** 页按计划复习

也可以用命令面板（Ctrl/Cmd + P）：「从当前笔记生成教程」把正在看的英文文章变成课程；「从本地媒体生成教程」处理电脑里的视频和音频（带字幕文件可直接生成，没有字幕需要转写服务）。

## 常用配置

所有配置都在 设置 → Lexora。下面按使用频率排列，大多数保持默认即可。

### 教程生成

| 配置项 | 作用 | 建议 |
|---|---|---|
| 收词考试范围 | 只挑这些考试范围里的词作为生词 | 默认 `cet6,ky,toefl,ielts,gre`；基础薄弱可加 `cet4`；留空则只按词频挑 |
| 每篇生词上限 | 视频 / 文章每篇最多挑多少生词 | 默认 35 / 25，觉得太多就调低 |
| 长难句条数 / 词频阈值 | 每篇挑几句长难句；比阈值更罕见的词即使不在考试范围也会收 | 默认 12 / 6000 |
| 教程输出目录 | 课程笔记存放的文件夹 | 默认 `50-Resources/Lexora` |

### 高亮与查词

| 配置项 | 作用 |
|---|---|
| 高亮范围 | 只在这些文件夹里高亮生词，每行一个；留空表示全库 |
| 高亮样式 | 下划线或背景色 |
| 高亮已掌握的词 | 开启后已掌握的词淡化显示，关闭则不再高亮 |
| 悬停卡片模糊释义 | 先自己回忆，鼠标移到释义上才显示 |

### 单词本与发音

| 配置项 | 作用 |
|---|---|
| 默认单词本 | 右键快速收词时收进哪个词本；这里也能新建词本 |
| 收词后自动发音 | 收词时自动读一遍 |
| 单词发音源 | 推荐「词典真人读音」，最清晰 |
| 句子朗读引擎 | 例句和课文的朗读。默认使用转写服务的语音（开通 Pro 或自建服务后可用，否则自动用系统语音）；想要更自然的朗读可选 OpenAI TTS，填你自己的 OpenAI API Key，按量计费约 $0.015/千字符 |

### B 站与 YouTube（可选）

- **B 站 SESSDATA**：部分 B 站字幕需要登录才能看到。在浏览器登录 bilibili.com，从 Cookie 里复制 `SESSDATA` 的值填进来即可。只保存在你的电脑上。
- **YouTube Cookie**：只在你的网络能直接访问 YouTube 时才有用，用于获取需要登录才可见的字幕。填好后可以点「检测直连」确认。在国内网络下插件会自动隐藏 YouTube 相关的推荐源，不影响其他功能。

### 欧路词典同步（可选）

已经在用欧路词典背单词的话，可以双向打通：

1. 在 [my.eudic.net](https://my.eudic.net) → 开放 API 获取 token，填进「欧路开放 API token」
2. 点 **拉取词本列表**，在「目标生词本」里选一个
3. 打开「收词时自动同步到欧路」，以后在 Obsidian 收的词会自动出现在手机欧路里
4. 想把欧路里已有的生词本搬进来，点「从欧路导入词本到 Lexora」

### 已经认识的词

有一份自己已经掌握的单词清单（一行一个词）？放进 vault，在 设置 → **导入** 填上路径，然后执行命令「导入已掌握词表」，这些词就不会再被当作生词挑出来。

## 没有字幕的视频和播客

有字幕的内容（大部分 B 站、YouTube 视频和带字幕的本地视频）可以直接生成课程。没有字幕的音视频需要先做语音转写，有两种方式：

- **用 Lexora Pro**：在主页「订阅」页签登录后自动可用，不需要任何额外设置
- **自己部署转写服务**：适合有 NAS 或闲置电脑的用户，部署方法见 [伴侣服务文档](https://clareyu-zzz.github.io/Obsidian-Lexora/guide/worker.html)。部署好后在 设置 → **伴侣服务** 点「配对…」，输入服务地址和 6 位配对码即可

## 免费版与 Pro

免费版可以一直用，不需要注册账号。Pro 面向重度用户：

| | 免费版 | Pro |
|---|---|---|
| 每月生成课程 | 10 篇 | 20 篇 |
| 无字幕音视频转写 | — | 每月 10 次 |
| 听音辨意 / 听写 / 例句拼写复习 | — | ✓ |
| 可用设备 | 1 台 | 3 台 |

价格：**月付 ¥25 / 季付 ¥68 / 年付 ¥198**。

**怎么开通**：主页 → **订阅** 页签 → 输入邮箱收验证码登录。新账号自动获得 **3 天 Pro 试用**（含 3 次转写）。选好套餐后扫码付款并备注订单号，确认到账后自动生效，邮箱会收到回执。

- **邀请好友**：订阅页有你的专属邀请码，好友注册你得 7 天 Pro，好友首次付费你再得 1 个月
- **兑换码**：活动发放的兑换码在订阅页输入即可到账
- **换设备**：在订阅页的设备列表里解绑旧设备

详细说明见 [Pro 与订阅](https://clareyu-zzz.github.io/Obsidian-Lexora/guide/pro.html)。

## 常见问题

**手机上能用吗？** 能。课程、单词本、复习进度随 vault 同步。B 站高清本地播放和读取本地音视频文件仅限电脑端。

**数据存在哪里？** 都在你的 vault 里：课程笔记在教程输出目录（默认 `50-Resources/Lexora`），单词本、复习记录和订阅列表在 `English/` 文件夹，都是普通文件，可以随 vault 一起同步和备份。

**会上传我的笔记吗？** 不会。见下方「隐私与网络」。

## 隐私与网络

- **只在你用到的功能上联网**：拉取你订阅的内容、获取单词读音和在线释义、你自己开启的欧路同步和 OpenAI 朗读、你配置的转写服务，以及每天最多一次的新版本检查（可在设置 → 更新 中关闭；插件不会自行下载更新）
- **不收集使用数据**：插件没有任何统计或埋点
- **账号仅用于 Pro**：只需要邮箱验证码，账号里只有订阅状态和设备列表，不包含你的笔记、vault 名称或单词本
- **密钥只存本地**：B 站 SESSDATA、YouTube Cookie、欧路 token、OpenAI Key 都只保存在本机，只发送给各自对应的服务
- **本地文件**：只读取你主动选中用来生成课程的媒体文件，生成结果以普通 Markdown / JSON 写入你的 vault

## 反馈与支持

- 使用文档：[clareyu-zzz.github.io/Obsidian-Lexora](https://clareyu-zzz.github.io/Obsidian-Lexora/)
- 问题反馈与建议：[GitHub Issues](https://github.com/ClareYu-ZZZ/Obsidian-Lexora/issues)
- 想参与开发或自建服务：[开发者指南](DEVELOPMENT.md)

## English summary

Lexora is an English-learning plugin for Obsidian, primarily for Chinese-speaking learners (the interface is in Chinese).

- Subscribe to Bilibili, YouTube, podcasts, RSS and articles, or use local media.
- Generate a lesson from any item: new words and long sentences are picked out, and every sentence can be replayed from the original audio or video.
- Practise with a sentence-by-sentence player (loop, speed, shadowing with recording), collect words with in-note highlighting and hover cards, and review them with FSRS.
- **Required setup:** download `ecdict.csv` from [ECDICT](https://github.com/skywind3000/ECDICT), put it in your vault, set its path under *Settings → Lexora → 词典*, then click *重建索引* (rebuild index).

**Disclosures.** *Network:* requests are made only for features you use (your subscribed feeds, word audio and online definitions, opt-in Eudic sync and OpenAI TTS with your own keys, the transcription service you configure, and a daily GitHub release check that can be turned off; the plugin never updates itself). *No telemetry.* *Payment:* the core plugin is free; an optional Pro subscription adds transcription, advanced review modes and higher quotas. *Account:* Pro requires an email-verified account that stores only subscription state and a device list, never notes or word books. *Local files:* the plugin reads only media you choose for a lesson and writes plain Markdown/JSON into your vault.

## License

MIT — see [LICENSE](LICENSE).
