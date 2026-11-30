/**
 * 账号（邮箱验证码登录）与服务端权益：worker 2.0 的 /v1/auth、/v1/me、/v1/redeem、/v1/orders。
 *
 * 与离线 license 的关系：登录后 /v1/me 会附带一枚 30 天内有效的短期 LEXORA1 key，
 * 写入 settings.licenseKey 复用既有 Ed25519 验签——断网也能用 Pro；
 * 服务端未挂签发密钥时，退而以 7 天内的 me 缓存判定 Pro。
 */
import { Notice, requestUrl } from 'obsidian';
import type ElpPlugin from './main';
import { deviceId } from './license';
import { OFFICIAL_BASE } from './official';

export interface PricingEntry { months: number; price: number; label: string }

export interface AccountMe {
  id: number;
  email: string;
  createdAt: number;
  tier: 'pro' | 'free';
  until: number | null;
  permanent: boolean;
  trialOnly: boolean;
  sources: string[];
  queue: Array<{ id: number; start: number; end: number | null; source: string; ref: string }>;
  inviteCode: string;
  invited: Array<{ email: string; at: number; rewarded?: boolean; paid?: boolean }>;
  inviteStats?: { count: number; signupRewards: number; paidRewards: number; cap: number };
  devices: Array<{ id: string; since: number }>;
  license: string | null;
  pricing: Record<string, PricingEntry>;
  quota?: { mode: 'free' | 'trial' | 'pro'; transcribeUsed: number; transcribeLimit: number; deviceLimit: number };
  siteUrl?: string;
}

export interface Order {
  id: string; plan: string; qty: number; months: number; amount_cents: number;
  status: 'pending' | 'claimed' | 'paid' | 'cancelled'; created_ms: number; paid_ms?: number | null;
}

export interface PayConfig { payee: string; note: string; methods: string[]; pricing: Record<string, PricingEntry> }

const ME_FRESH_MS = 60_000;
const ME_TRUST_MS = 7 * 86_400_000;

export class AccountManager {
  private lastRefresh = 0;

  constructor(private plugin: ElpPlugin) {}

  /** 账号服务地址：跟随 worker 地址（托管服务），未配置时用官方地址。 */
  get base(): string {
    return (this.plugin.settings.workerUrl || OFFICIAL_BASE).replace(/\/$/, '');
  }

  get loggedIn(): boolean { return !!this.plugin.settings.accountToken; }
  get me(): AccountMe | null { return this.plugin.settings.accountMe ?? null; }
  get email(): string { return this.plugin.settings.accountEmail ?? ''; }

  /** 服务端权益是否可信地为 Pro（me 缓存 7 天内）。 */
  accountProActive(): boolean {
    const me = this.me;
    const at = this.plugin.settings.accountMeAt ?? 0;
    if (!me || !this.loggedIn || Date.now() - at > ME_TRUST_MS) return false;
    if (me.tier !== 'pro') return false;
    return me.permanent || (me.until !== null && me.until > Date.now());
  }

  // ---------------------------------------------------------------- http
  private async api<T = unknown>(method: string, path: string, body?: unknown, auth = true): Promise<T> {
    const headers: Record<string, string> = { 'content-type': 'application/json', 'x-lexora-device': deviceId() };
    if (auth && this.plugin.settings.accountToken) headers.authorization = `Bearer ${this.plugin.settings.accountToken}`;
    const res = await requestUrl({ url: this.base + path, method, headers, body: body === undefined ? undefined : JSON.stringify(body), throw: false });
    if (res.status === 401 && auth && this.loggedIn) {
      await this.clearSession();
      throw new Error('登录已失效，请重新登录');
    }
    if (res.status >= 400) {
      let detail = `HTTP ${res.status}`;
      try { detail = (res.json as { detail?: string }).detail ?? detail; } catch { /* keep */ }
      throw new Error(detail);
    }
    return res.json as T;
  }

  // ---------------------------------------------------------------- auth
  async requestCode(email: string, inviteCode = ''): Promise<{ mail: boolean }> {
    return this.api('POST', '/v1/auth/request-code', { email, inviteCode }, false);
  }

  async verify(email: string, code: string, inviteCode = ''): Promise<AccountMe> {
    const out = await this.api<{ token: string; created: boolean; me: AccountMe }>('POST', '/v1/auth/verify', { email, code, inviteCode }, false);
    this.plugin.settings.accountToken = out.token;
    this.plugin.settings.accountEmail = out.me.email;
    // 登录即视为使用托管服务：worker 地址为空时自动指向官方
    if (!this.plugin.settings.workerUrl) this.plugin.settings.workerUrl = OFFICIAL_BASE;
    await this.applyMe(out.me);
    new Notice(out.created ? `欢迎加入 Lexora！已为 ${out.me.email} 开启 3 天 Pro 试用` : `已登录：${out.me.email}`);
    return out.me;
  }

  async logout(): Promise<void> {
    try { await this.api('POST', '/v1/auth/logout'); } catch { /* 本地照样清 */ }
    await this.clearSession();
  }

  private async clearSession(): Promise<void> {
    const s = this.plugin.settings;
    s.accountToken = undefined;
    s.accountEmail = undefined;
    s.accountMe = undefined;
    s.accountMeAt = undefined;
    // 服务端签发的短期 key 一并清掉（它本来就 ≤30 天）
    if (s.licenseKey && s.licenseKeyFromAccount) { s.licenseKey = ''; s.licenseKeyFromAccount = false; }
    await this.plugin.saveSettings();
    await this.plugin.license.refresh();
  }

  // ---------------------------------------------------------------- me
  async refresh(force = false): Promise<AccountMe | null> {
    if (!this.loggedIn) return null;
    if (!force && Date.now() - this.lastRefresh < ME_FRESH_MS) return this.me;
    try {
      const me = await this.api<AccountMe>('GET', '/v1/me');
      await this.applyMe(me);
      this.lastRefresh = Date.now();
      return me;
    } catch (e) {
      // 离线/服务不可达：沿用缓存
      console.debug('[lexora] me refresh failed', e);
      return this.me;
    }
  }

  private async applyMe(me: AccountMe): Promise<void> {
    const s = this.plugin.settings;
    s.accountMe = me;
    s.accountMeAt = Date.now();
    if (me.license) {
      if (me.license !== s.licenseKey) { s.licenseKey = me.license; s.licenseKeyFromAccount = true; }
    } else if (s.licenseKeyFromAccount && me.tier !== 'pro') {
      s.licenseKey = ''; s.licenseKeyFromAccount = false;
    }
    await this.plugin.saveSettings();
    await this.plugin.license.refresh();
  }

  // ---------------------------------------------------------------- redeem / orders / pay
  async redeem(code: string): Promise<{ grant: string; me: AccountMe }> {
    const out = await this.api<{ ok: boolean; grant: string; me: AccountMe }>('POST', '/v1/redeem', { code });
    await this.applyMe(out.me);
    return out;
  }

  payConfig(): Promise<PayConfig> { return this.api<PayConfig>('GET', '/v1/pay/config', undefined, false); }
  createOrder(plan: string, qty: number): Promise<Order> { return this.api<Order>('POST', '/v1/orders', { plan, qty }); }
  getOrder(id: string): Promise<Order> { return this.api<Order>('GET', `/v1/orders/${id}`); }
  claimOrder(id: string): Promise<Order> { return this.api<Order>('POST', `/v1/orders/${id}/claim`); }
  cancelOrder(id: string): Promise<Order> { return this.api<Order>('POST', `/v1/orders/${id}/cancel`); }
  async unbindDevice(id: string): Promise<void> { await this.api('DELETE', `/v1/me/devices/${encodeURIComponent(id)}`); await this.refresh(true); }
  qrUrl(method: string): string { return `${this.base}/v1/pay/qr/${method}?t=${Math.floor(Date.now() / 3600_000)}`; }
}
