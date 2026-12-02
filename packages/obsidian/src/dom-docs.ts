/**
 * 多窗口安全的 document 枚举。
 *
 * 不要在注册监听时读取 `activeDocument`：它只是「此刻获得焦点的窗口」，插件加载那一刻
 * 取到的值未必是笔记所在的 document，监听挂错地方就会整片静默失效（0.33.0–0.33.4 的 ▶ 跳转 bug）。
 */
import type { App, Plugin } from 'obsidian';

/** 当前所有窗口的 document：工作区主窗口 + 每个 leaf 所在窗口（弹出窗口），去重。 */
export function allDocuments(app: App): Document[] {
  const docs = new Set<Document>();
  docs.add(app.workspace.containerEl.ownerDocument);
  app.workspace.iterateAllLeaves((leaf) => {
    docs.add(leaf.view.containerEl.ownerDocument);
  });
  return [...docs];
}

/** 对现有的每个窗口 document 执行一次 fn，之后新开的弹出窗口也会自动执行。 */
export function onEveryDocument(plugin: Plugin, fn: (doc: Document) => void): void {
  const seen = new WeakSet<Document>();
  const run = (doc: Document) => {
    if (seen.has(doc)) return;
    seen.add(doc);
    fn(doc);
  };
  allDocuments(plugin.app).forEach(run);
  plugin.registerEvent(plugin.app.workspace.on('window-open', (win) => run(win.doc)));
}
