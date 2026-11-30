/**
 * 主页「订阅」页签：当前订阅 / 订阅方案（路径 C：收款码 + 订单号 + 我已付款）/ 邀请 / 兑换码 / 诊断。
 * 行布局用 Obsidian 的 Setting 组件，和设置页手感一致。
 */
import { App, Modal, Notice, Setting, setIcon } from 'obsidian';
import type ElpPlugin from './main';
import type { AccountMe, Order, PayConfig } from './account';
import { deviceId } from './license';
import { probeOverseas } from './yt-net';

const fmtDate = (ms: number | null | undefined): string => (ms ? new Date(ms).toLocaleDateString() : '—');
const yuan = (cents: number): string => `¥${(cents / 100).toFixed(2)}`;
const SOURCE_LABEL: Record<string, string> = { trial: '试用', paid: '付费', redeem: '兑换码', legacy: '旧 key 导入', admin: '站长赠送', invite: '邀请奖励' };

export class SubscriptionPanel {
  private root: HTMLElement | null = null;

  constructor(private plugin: ElpPlugin, private app: App) {}

  mount(root: HTMLElement): void {
    this.root = root;
    void this.show();
  }

  async show(): Promise<void> {
    if (!this.root) return;
    await this.plugin.account.refresh();
    this.render();
  }

  private render(): void {
    const root = this.root;
    if (!root) return;
    root.empty();
    root.addClass('elp-sub');
    const acct = this.plugin.account;
    if (!acct.loggedIn) { this.renderLogin(root); return; }
    const me = acct.me;
    if (!me) { root.createDiv({ cls: 'elp-sidebar-empty', text: '正在加载账号信息…' }); return; }
    this.renderCurrent(root, me);
    this.renderPlans(root, me);
    this.renderInvite(root, me);
    this.renderRedeem(root);
    this.renderDiag(root, me);
  }

  // ---------------------------------------------------------------- 登录
  private renderLogin(root: HTMLElement): void {
    const card = root.createDiv({ cls: 'elp-sub-card elp-sub-login' });
    card.createEl('h3', { text: '登录 / 注册 Lexora 账号' });
    card.createDiv({ cls: 'elp-sub-muted', text: '邮箱验证码登录，无需密码。新账号自动获得 3 天 Pro 试用（含 3 次 worker 原声转写）。' });
    let email = '';
    let code = '';
    let invite = '';
    let sent = false;
    const emailRow = new Setting(card).setName('邮箱').addText((t) => {
      t.setPlaceholder('you@example.com').onChange((v) => { email = v.trim(); });
      t.inputEl.type = 'email';
      t.inputEl.style.width = '240px';
    });
    const codeRow = new Setting(card).setName('验证码').setDesc('先点「获取验证码」，没收到请查看垃圾邮件').addText((t) => {
      t.setPlaceholder('6 位数字').onChange((v) => { code = v.trim(); });
      t.inputEl.style.width = '120px';
      t.inputEl.addEventListener('keydown', (e) => { if (e.key === 'Enter') void doLogin(); });
    });
    new Setting(card).setName('邀请码（选填）').setDesc('好友的 6 位邀请码').addText((t) => {
      t.setPlaceholder('814317').onChange((v) => { invite = v.trim(); });
      t.inputEl.style.width = '120px';
    });
    const actions = new Setting(card);
    actions.addButton((b) => b.setButtonText('获取验证码').onClick(async () => {
      if (!email.includes('@')) { new Notice('请先填写邮箱'); return; }
      b.setDisabled(true); b.setButtonText('发送中…');
      try {
        const r = await this.plugin.account.requestCode(email, invite);
        sent = true;
        new Notice(r.mail ? `验证码已发送到 ${email}` : '服务端未配置邮件，请联系站长获取验证码');
        let left = 60;
        const timer = window.setInterval(() => {
          left -= 1;
          b.setButtonText(left > 0 ? `重新发送 (${left})` : '重新发送');
          if (left <= 0) { window.clearInterval(timer); b.setDisabled(false); }
        }, 1000);
      } catch (e) {
        b.setDisabled(false); b.setButtonText('获取验证码');
        new Notice(`发送失败：${(e as Error).message}`, 6000);
      }
    }));
    const doLogin = async (): Promise<void> => {
      if (!sent) { new Notice('请先获取验证码'); return; }
      if (!/^\d{6}$/.test(code)) { new Notice('验证码是 6 位数字'); return; }
      try {
        await this.plugin.account.verify(email, code, invite);
        this.render();
      } catch (e) {
        new Notice(`登录失败：${(e as Error).message}`, 6000);
      }
    };
    actions.addButton((b) => b.setButtonText('登录').setCta().onClick(doLogin));
    void emailRow; void codeRow;

    const legacy = root.createDiv({ cls: 'elp-sub-card' });
    legacy.createEl('h3', { text: '已有旧版 license key？' });
    legacy.createDiv({ cls: 'elp-sub-muted', text: '登录后在「兑换码」栏粘贴 LEXORA1.… key，剩余时长会导入账号；旧 key 也仍可在设置页直接使用。' });
  }

  // ---------------------------------------------------------------- 当前订阅
  private renderCurrent(root: HTMLElement, me: AccountMe): void {
    const card = root.createDiv({ cls: 'elp-sub-card' });
    const head = card.createDiv({ cls: 'elp-sub-head' });
    const tierName = me.tier === 'pro' ? (me.trialOnly ? 'Pro 试用' : 'Pro') : 'Free';
    head.createDiv({ cls: 'elp-sub-title', text: `当前：${tierName}` });
    const sub = me.tier === 'pro'
      ? (me.permanent ? '永久有效' : `有效期至 ${fmtDate(me.until)}`) + (me.sources.length ? ` · 来源：${me.sources.map((s) => SOURCE_LABEL[s] ?? s).join(' / ')}` : '')
      : '暂无生效中的付费订阅';
    head.createDiv({ cls: 'elp-sub-muted', text: sub });
    const tools = head.createDiv({ cls: 'elp-sub-tools' });
    const rf = tools.createEl('button', { cls: 'elp-sub-ghost', attr: { 'aria-label': '刷新' } });
    setIcon(rf.createSpan(), 'refresh-cw');
    rf.onclick = async () => { await this.plugin.account.refresh(true); this.render(); };
    const lo = tools.createEl('button', { cls: 'elp-sub-ghost', text: '退出登录' });
    lo.onclick = async () => { await this.plugin.account.logout(); this.render(); };

    const grid = card.createDiv({ cls: 'elp-sub-grid' });
    const cell = (k: string, v: string) => {
      const c = grid.createDiv({ cls: 'elp-sub-cell' });
      c.createSpan({ cls: 'elp-sub-k', text: k });
      c.createSpan({ cls: 'elp-sub-v', text: v });
    };
    cell('账号', me.email);
    const q = me.quota;
    cell('worker 转录', q && q.transcribeLimit ? `${q.transcribeUsed} / ${q.transcribeLimit}${q.mode === 'trial' ? '（试用累计）' : '（本月）'}` : '需 Pro');
    cell('本地生成', this.plugin.license.quotaText().replace(/^.*?：/, ''));
    cell('设备', `${me.devices.length} / ${q?.deviceLimit ?? 1} 台`);

    if (me.queue.length > 1 || me.devices.length > 1) {
      const det = card.createEl('details', { cls: 'elp-sub-details' });
      det.createEl('summary', { text: '权益队列与设备' });
      const ql = det.createDiv({ cls: 'elp-sub-list' });
      for (const e of me.queue) {
        ql.createDiv({ cls: 'elp-sub-row', text: `${SOURCE_LABEL[e.source] ?? e.source} · ${fmtDate(e.start)} → ${e.end ? fmtDate(e.end) : '永久'}` });
      }
      const dl = det.createDiv({ cls: 'elp-sub-list' });
      const mine = deviceId();
      for (const d of me.devices) {
        const r = dl.createDiv({ cls: 'elp-sub-row' });
        r.createSpan({ text: `设备 ${d.id.slice(0, 6)}… · 首次 ${fmtDate(d.since)}${d.id === mine ? '（本机）' : ''}` });
        if (d.id !== mine) {
          const b = r.createEl('button', { cls: 'elp-sub-ghost', text: '解绑' });
          b.onclick = async () => { await this.plugin.account.unbindDevice(d.id); this.render(); };
        }
      }
    }
  }

  // ---------------------------------------------------------------- 订阅方案
  private renderPlans(root: HTMLElement, me: AccountMe): void {
    root.createEl('h3', { cls: 'elp-sub-h', text: '订阅方案' });
    const card = root.createDiv({ cls: 'elp-sub-card' });
    new Setting(card).setName('订阅价格说明').setDesc('查看各订阅档位的价格与权益')
      .addButton((b) => b.setButtonText('前往官网').onClick(() => window.open(me.siteUrl || 'https://kb-blog.us/posts/lexora-english-in-obsidian/')));

    const pricing = me.pricing ?? {};
    const plans = Object.keys(pricing);
    let plan = plans.includes('monthly') ? 'monthly' : plans[0];
    let qty = 1;
    let method = 'wechat';
    const total = card.createDiv({ cls: 'elp-sub-total' });
    const paint = () => {
      const p = pricing[plan];
      if (!p) { total.setText(''); return; }
      total.setText(`Pro · ¥${p.price}/${p.label.replace('按', '')} × ${qty} · 合计 ¥${(p.price * qty).toFixed(2)}（${p.months * qty} 个月）`);
    };
    new Setting(card).setName('订阅档位').addDropdown((d) => { d.addOption('pro', 'Pro'); d.setValue('pro'); });
    new Setting(card).setName('计费周期').addDropdown((d) => {
      for (const k of plans) d.addOption(k, `${pricing[k].label}付 · ¥${pricing[k].price}`);
      d.setValue(plan).onChange((v) => { plan = v; paint(); });
    });
    const paySetting = new Setting(card).setName('支付方式');
    const payDrop = paySetting.addDropdown((d) => { d.addOption('wechat', '微信支付'); d.addOption('alipay', '支付宝'); d.setValue(method).onChange((v) => { method = v; }); });
    const qtyRow = new Setting(card).setName('购买数量').setDesc('服务端允许范围：1–100 个周期');
    qtyRow.addExtraButton((b) => b.setIcon('minus').setTooltip('减少').onClick(() => { qty = Math.max(1, qty - 1); qtyEl.setText(String(qty)); paint(); }));
    const qtyEl = qtyRow.controlEl.createSpan({ cls: 'elp-sub-qty', text: '1' });
    qtyRow.addExtraButton((b) => b.setIcon('plus').setTooltip('增加').onClick(() => { qty = Math.min(100, qty + 1); qtyEl.setText(String(qty)); paint(); }));
    paint();

    const buy = new Setting(card).setName('扫码支付').setDesc('付款后新订阅将从现有订阅队列末尾开始生效');
    buy.addButton((b) => b.setButtonText('购买').setCta().onClick(async () => {
      b.setDisabled(true);
      try {
        const cfg = await this.plugin.account.payConfig();
        if (!cfg.methods.length) { new Notice('站长尚未配置收款码，请前往官网联系获取兑换码', 6000); return; }
        if (!cfg.methods.includes(method)) method = cfg.methods[0];
        const order = await this.plugin.account.createOrder(plan, qty);
        this.plugin.settings.lastOrderId = order.id;
        await this.plugin.saveSettings();
        new PayModal(this.app, this.plugin, order, cfg, method, () => this.render()).open();
      } catch (e) {
        new Notice(`下单失败：${(e as Error).message}`, 6000);
      } finally { b.setDisabled(false); }
    }));
    void payDrop;

    // 待确认订单续接
    const last = this.plugin.settings.lastOrderId;
    if (last) {
      void this.plugin.account.getOrder(last).then(async (o) => {
        if (o.status === 'pending' || o.status === 'claimed') {
          const s = new Setting(card).setName(`待确认订单 ${o.id}`).setDesc(`${yuan(o.amount_cents)} · ${o.status === 'claimed' ? '已提交付款，等待站长确认' : '尚未付款'}`);
          s.addButton((b) => b.setButtonText('查看').onClick(async () => {
            const cfg = await this.plugin.account.payConfig();
            new PayModal(this.app, this.plugin, o, cfg, cfg.methods[0] ?? 'wechat', () => this.render()).open();
          }));
        } else {
          this.plugin.settings.lastOrderId = undefined;
          await this.plugin.saveSettings();
        }
      }).catch(() => undefined);
    }
  }

  // ---------------------------------------------------------------- 邀请
  private renderInvite(root: HTMLElement, me: AccountMe): void {
    root.createEl('h3', { cls: 'elp-sub-h', text: '邀请' });
    const card = root.createDiv({ cls: 'elp-sub-card' });
    const st = me.inviteStats ?? { count: me.invited.length, signupRewards: 0, paidRewards: 0, cap: 20 };
    const row = new Setting(card).setName('邀请码').setDesc(`好友注册时填入你的邀请码：对方到账 3 天试用，你得 7 天 Pro（上限 ${st.cap} 次）；好友首次付费你再得 1 个月`);
    row.addText((t) => { t.setValue(me.inviteCode); t.inputEl.readOnly = true; t.inputEl.style.width = '110px'; t.inputEl.style.letterSpacing = '2px'; });
    row.addButton((b) => b.setButtonText('复制').onClick(() => { void navigator.clipboard.writeText(me.inviteCode); new Notice('邀请码已复制'); }));
    const stats = card.createDiv({ cls: 'elp-sub-grid' });
    const cell = (k: string, v: string) => { const c = stats.createDiv({ cls: 'elp-sub-cell' }); c.createSpan({ cls: 'elp-sub-k', text: k }); c.createSpan({ cls: 'elp-sub-v', text: v }); };
    cell('邀请注册', `${st.count} 人`);
    cell('注册奖励', `${st.signupRewards} / ${st.cap}`);
    cell('首付奖励', `${st.paidRewards} 人 × 1 月`);
    new Setting(card).addButton((b) => b.setButtonText('查看邀请用户').onClick(() => {
      const m = new Modal(this.app);
      m.titleEl.setText('邀请用户');
      if (!me.invited.length) m.contentEl.createDiv({ cls: 'elp-sub-muted', text: '还没有人通过你的邀请码注册' });
      for (const u of me.invited) {
        const tags = [u.rewarded ? '+7 天已发' : '', u.paid ? '+1 月已发' : ''].filter(Boolean).join(' · ');
        m.contentEl.createDiv({ cls: 'elp-sub-row', text: `${u.email} · ${fmtDate(u.at)} 注册${tags ? ' · ' + tags : ''}` });
      }
      m.open();
    }));
  }

  // ---------------------------------------------------------------- 兑换码
  private renderRedeem(root: HTMLElement): void {
    root.createEl('h3', { cls: 'elp-sub-h', text: '兑换码' });
    const card = root.createDiv({ cls: 'elp-sub-card' });
    let code = '';
    const row = new Setting(card).setName('兑换码').setDesc('输入兑换码兑换会员时长；每个兑换码每个账号仅可使用一次。也可粘贴旧版 LEXORA1.… key 导入剩余时长');
    row.addText((t) => { t.setPlaceholder('LX-XXXX-XXXX-XXXX').onChange((v) => { code = v.trim(); }); t.inputEl.style.width = '220px'; });
    row.addButton((b) => b.setButtonText('兑换').setCta().onClick(async () => {
      if (!code) return;
      b.setDisabled(true);
      try {
        const r = await this.plugin.account.redeem(code);
        new Notice(`兑换成功：${r.grant} 已到账`, 6000);
        this.render();
      } catch (e) {
        new Notice(`兑换失败：${(e as Error).message}`, 6000);
      } finally { b.setDisabled(false); }
    }));
  }

  // ---------------------------------------------------------------- 诊断
  private renderDiag(root: HTMLElement, me: AccountMe): void {
    root.createEl('h3', { cls: 'elp-sub-h', text: '诊断' });
    const card = root.createDiv({ cls: 'elp-sub-card' });
    const lines = [
      `服务地址：${this.plugin.account.base}`,
      `账号：${me.email}（#${me.id}）`,
      `离线凭证：${me.license ? '已签发（≤30 天滚动续签）' : '未签发（依赖在线状态）'}`,
      `本机设备指纹：${deviceId()}`,
      `本地授权状态：${this.plugin.license.statusText()}`,
    ];
    for (const l of lines) card.createDiv({ cls: 'elp-sub-row elp-sub-mono', text: l });
    new Setting(card).setName('境外直连').setDesc('重新探测 YouTube 直连并刷新境外源显示')
      .addButton((b) => b.setButtonText('重新检测').onClick(async () => {
        b.setButtonText('检测中…');
        const ok = await probeOverseas(this.plugin, true);
        b.setButtonText('重新检测');
        new Notice(ok ? '可直连 YouTube ✓' : '无法直连 YouTube');
      }));
  }
}

/** 扫码支付弹窗：订单号 + 专属金额 + 收款码 + 我已付款；提交后轮询到账自动关闭。 */
class PayModal extends Modal {
  private timer: number | null = null;

  constructor(app: App, private plugin: ElpPlugin, private order: Order, private cfg: PayConfig, private method: string, private onDone: () => void) {
    super(app);
  }

  onOpen(): void {
    this.modalEl.addClass('elp-pay');
    this.renderBody();
    this.timer = window.setInterval(() => void this.poll(), 8000);
  }

  onClose(): void {
    if (this.timer) window.clearInterval(this.timer);
    this.contentEl.empty();
  }

  private renderBody(): void {
    const { contentEl } = this;
    contentEl.empty();
    const o = this.order;
    contentEl.createEl('h3', { text: o.status === 'claimed' ? '等待确认收款' : '扫码付款' });
    const amt = contentEl.createDiv({ cls: 'elp-pay-amount' });
    amt.createSpan({ cls: 'elp-pay-yuan', text: yuan(o.amount_cents) });
    amt.createSpan({ cls: 'elp-sub-muted', text: `  · 订单号 ${o.id} · ${o.months} 个月 Pro` });
    contentEl.createDiv({ cls: 'elp-pay-warn', text: `请按「精确金额」付款（含分位），并在付款备注填写订单号 ${o.id}` });

    const tabs = contentEl.createDiv({ cls: 'elp-pay-tabs' });
    const img = contentEl.createEl('img', { cls: 'elp-pay-qr', attr: { alt: '收款码' } });
    const setMethod = (m: string) => {
      this.method = m;
      img.src = this.plugin.account.qrUrl(m);
      tabs.querySelectorAll('button').forEach((b) => b.toggleClass('is-active', b.dataset.m === m));
    };
    for (const m of this.cfg.methods) {
      const b = tabs.createEl('button', { cls: 'elp-pay-tab', text: m === 'wechat' ? '微信支付' : '支付宝', attr: { 'data-m': m } });
      b.onclick = () => setMethod(m);
    }
    setMethod(this.cfg.methods.includes(this.method) ? this.method : this.cfg.methods[0]);
    if (this.cfg.payee) contentEl.createDiv({ cls: 'elp-sub-muted', text: `收款方：${this.cfg.payee}` });
    if (this.cfg.note) contentEl.createDiv({ cls: 'elp-sub-muted', text: this.cfg.note });

    const actions = contentEl.createDiv({ cls: 'elp-pay-actions' });
    if (o.status === 'pending') {
      const done = actions.createEl('button', { cls: 'mod-cta', text: '我已付款' });
      done.onclick = async () => {
        try {
          this.order = await this.plugin.account.claimOrder(o.id);
          new Notice('已提交，站长确认收款后自动到账（通常几小时内）');
          this.renderBody();
        } catch (e) { new Notice(`提交失败：${(e as Error).message}`); }
      };
    } else {
      actions.createDiv({ cls: 'elp-pay-wait', text: '已提交付款信息，确认后 Pro 自动到账；可以关闭此窗口，到账会有邮件和插件提示。' });
    }
    const cancel = actions.createEl('button', { text: o.status === 'pending' ? '取消订单' : '关闭' });
    cancel.onclick = async () => {
      if (o.status === 'pending') {
        try { await this.plugin.account.cancelOrder(o.id); } catch { /* ignore */ }
        this.plugin.settings.lastOrderId = undefined;
        await this.plugin.saveSettings();
        this.onDone();
      }
      this.close();
    };
  }

  private async poll(): Promise<void> {
    try {
      const o = await this.plugin.account.getOrder(this.order.id);
      if (o.status === 'paid') {
        if (this.timer) window.clearInterval(this.timer);
        this.plugin.settings.lastOrderId = undefined;
        await this.plugin.saveSettings();
        await this.plugin.account.refresh(true);
        new Notice('收款已确认，Pro 已到账 🎉', 8000);
        this.onDone();
        this.close();
      } else if (o.status !== this.order.status) {
        this.order = o;
        this.renderBody();
      }
    } catch { /* 网络抖动忽略 */ }
  }
}
