/**
 * 更新检查：请求 GitHub Releases 公开 API 比对版本，仅在有新版本时提示。
 * 不携带任何标识，可在设置中关闭。插件不会自行下载或安装更新。
 */
import { Notice, requestUrl } from 'obsidian';
import type ElpPlugin from './main';

const RELEASES_LATEST = 'https://api.github.com/repos/ClareYu-ZZZ/Obsidian-Lexora/releases/latest';
const DAY = 86400_000;

/** 简单 semver 比较：a > b 返回 1。预发布段（-beta.1）按字典序弱比较。 */
export function cmpVersion(a: string, b: string): number {
  const pa = a.split('-')[0].split('.').map(Number);
  const pb = b.split('-')[0].split('.').map(Number);
  for (let i = 0; i < 3; i++) {
    if ((pa[i] ?? 0) !== (pb[i] ?? 0)) return (pa[i] ?? 0) > (pb[i] ?? 0) ? 1 : -1;
  }
  const sa = a.split('-')[1] ?? '';
  const sb = b.split('-')[1] ?? '';
  if (sa === sb) return 0;
  if (!sa) return 1;          // 1.0.0 > 1.0.0-beta
  if (!sb) return -1;
  return sa > sb ? 1 : -1;
}

export async function checkForUpdate(plugin: ElpPlugin, manual = false): Promise<void> {
  const s = plugin.settings;
  if (!manual) {
    if (!s.updateCheckEnabled) return;
    if (s.lastUpdateCheckAt && Date.now() - s.lastUpdateCheckAt < DAY) return;
  }
  try {
    const res = await requestUrl({ url: RELEASES_LATEST, throw: false });
    const latest = (res.json as { tag_name?: string } | undefined)?.tag_name;
    s.lastUpdateCheckAt = Date.now();
    await plugin.saveSettings();
    if (!latest || res.status !== 200) {
      if (manual) new Notice('检查更新失败，稍后再试');
      return;
    }
    const current = plugin.manifest.version;
    if (cmpVersion(latest, current) > 0) {
      if (manual || s.lastNotifiedVersion !== latest) {
        s.lastNotifiedVersion = latest;
        await plugin.saveSettings();
        new Notice(`Lexora ${latest} 已发布（当前 ${current}）。\n通过 BRAT「Check for updates」即可升级。`, 10000);
      }
    } else if (manual) {
      new Notice(`已是最新版本（${current}）`);
    }
  } catch {
    if (manual) new Notice('检查更新失败，稍后再试');
  }
}

