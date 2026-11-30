"""
members — Lexora 会员体系（worker 2.0）

账号（邮箱验证码登录）· 权益队列 · 兑换码 · 订单（路径 C：收款码 + 人工确认）· 邮件。
所有状态落在 metrics.db（同一 SQLite），由 app.py 注入连接与锁。

权益模型：
  entitlements(account, start_ms, end_ms|NULL=永久, source, ref)
  当前档位 = now 落在任一未撤销区间 → pro；否则 free。
  新权益追加到队列末尾（start = max(now, 队列最晚 end)），对应插件文案
  “付款后新订阅将从现有订阅队列末尾开始生效”。
"""

from __future__ import annotations

import base64
import hashlib
import json
import secrets
import smtplib
import sqlite3
import threading
import time
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Callable, Optional

from fastapi import HTTPException

MS_DAY = 86_400_000


def now_ms() -> int:
    return int(time.time() * 1000)


def add_months(ms: int, months: int) -> int:
    """按自然月加（与 licgen 的 JS setMonth 行为一致，日子封顶 28 避免月末歧义）。"""
    d = datetime.fromtimestamp(ms / 1000, tz=timezone.utc)
    m0 = d.month - 1 + months
    d2 = d.replace(year=d.year + m0 // 12, month=m0 % 12 + 1, day=min(d.day, 28))
    return int(d2.timestamp() * 1000)


def _sha(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def _norm_email(e: str) -> str:
    e = (e or "").strip().lower()
    if "@" not in e or len(e) > 120 or " " in e:
        raise HTTPException(status_code=400, detail="邮箱格式不对")
    return e


class Mailer:
    """标准 SMTP：465 SSL 优先，失败回退 587 STARTTLS。未配置时 configured=False。"""

    def __init__(self, host: str, port: int, user: str, password: str, sender: str, sender_name: str):
        self.host, self.port, self.user, self.password = host, port, user, password
        self.sender, self.sender_name = sender or user, sender_name or "Lexora"

    @property
    def configured(self) -> bool:
        return bool(self.host and self.user and self.password and self.sender)

    def send(self, to: str, subject: str, text: str, html: Optional[str] = None) -> None:
        if not self.configured:
            raise RuntimeError("SMTP 未配置（LEXORA_SMTP_*）")
        msg = EmailMessage()
        msg["From"] = f"{self.sender_name} <{self.sender}>"
        msg["To"] = to
        msg["Subject"] = subject
        msg.set_content(text)
        if html:
            msg.add_alternative(html, subtype="html")
        errors: list[str] = []
        for mode in (("ssl", self.port or 465), ("starttls", 587)):
            try:
                if mode[0] == "ssl":
                    with smtplib.SMTP_SSL(self.host, mode[1], timeout=20) as s:
                        s.login(self.user, self.password)
                        s.send_message(msg)
                else:
                    with smtplib.SMTP(self.host, mode[1], timeout=20) as s:
                        s.starttls()
                        s.login(self.user, self.password)
                        s.send_message(msg)
                return
            except Exception as e:  # noqa: BLE001
                errors.append(f"{mode[0]}:{mode[1]} {e}")
        raise RuntimeError("; ".join(errors))

    def send_async(self, *a, **kw) -> None:
        threading.Thread(target=self._safe_send, args=a, kwargs=kw, daemon=True).start()

    def _safe_send(self, *a, **kw) -> None:
        try:
            self.send(*a, **kw)
        except Exception as e:  # noqa: BLE001
            print(f"[mail] 发送失败: {e}")


def _wrap_html(title: str, body_html: str) -> str:
    return f"""<!doctype html><html><body style="margin:0;padding:24px;background:#f6f7f6;font-family:-apple-system,'PingFang SC',Helvetica,Arial,sans-serif;color:#1f2a24">
<div style="max-width:520px;margin:0 auto;background:#fff;border-radius:12px;padding:28px 28px 22px;border:1px solid #e5e9e6">
<div style="font-size:18px;font-weight:700;margin-bottom:14px">{title}</div>
{body_html}
<div style="margin-top:22px;font-size:11px;color:#8a948e">Lexora · 把英语学习搬进 Obsidian · 此邮件由系统自动发送</div>
</div></body></html>"""


class Members:
    def __init__(
        self,
        conn: sqlite3.Connection,
        lock: threading.Lock,
        *,
        mailer: Mailer,
        verify_license_key: Callable[[str], Optional[str]],
        sign_license: Optional[Callable[[str, int], str]],
        pricing: dict,
        pay_dir: Path,
        trial_days: int = 3,
        site_url: str = "",
    ):
        self.c, self.lock = conn, lock
        self.mailer = mailer
        self.verify_license_key = verify_license_key
        self.sign_license = sign_license
        self.pricing = pricing
        self.pay_dir = pay_dir
        self.trial_days = trial_days
        self.site_url = site_url
        self.pay_dir.mkdir(parents=True, exist_ok=True)
        self._init_tables()

    # ------------------------------------------------------------------ schema
    def _init_tables(self) -> None:
        with self.lock:
            c = self.c
            c.execute("""CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT UNIQUE NOT NULL,
                created_ms INTEGER, last_login_ms INTEGER, invite_code TEXT UNIQUE,
                invited_by INTEGER, note TEXT DEFAULT '')""")
            c.execute("""CREATE TABLE IF NOT EXISTS login_codes (
                email TEXT PRIMARY KEY, code_hash TEXT, expires_ms INTEGER, attempts INTEGER DEFAULT 0,
                created_ms INTEGER, ip TEXT)""")
            c.execute("""CREATE TABLE IF NOT EXISTS tokens (
                token_hash TEXT PRIMARY KEY, account_id INTEGER, device TEXT,
                created_ms INTEGER, last_seen_ms INTEGER)""")
            c.execute("""CREATE TABLE IF NOT EXISTS entitlements (
                id INTEGER PRIMARY KEY AUTOINCREMENT, account_id INTEGER, start_ms INTEGER,
                end_ms INTEGER, source TEXT, ref TEXT DEFAULT '', created_ms INTEGER,
                revoked INTEGER DEFAULT 0)""")
            c.execute("CREATE INDEX IF NOT EXISTS idx_ent_acc ON entitlements(account_id)")
            c.execute("""CREATE TABLE IF NOT EXISTS redeem_codes (
                code TEXT PRIMARY KEY, grant_kind TEXT, grant_value INTEGER,
                valid_from_ms INTEGER, valid_until_ms INTEGER, max_uses INTEGER, uses INTEGER DEFAULT 0,
                campaign TEXT DEFAULT '', note TEXT DEFAULT '', enabled INTEGER DEFAULT 1, created_ms INTEGER)""")
            c.execute("""CREATE TABLE IF NOT EXISTS redemptions (
                code TEXT, account_id INTEGER, at_ms INTEGER, entitlement_id INTEGER,
                PRIMARY KEY (code, account_id))""")
            c.execute("""CREATE TABLE IF NOT EXISTS orders (
                id TEXT PRIMARY KEY, account_id INTEGER, plan TEXT, qty INTEGER, months INTEGER,
                amount_cents INTEGER, status TEXT, created_ms INTEGER, claimed_ms INTEGER,
                paid_ms INTEGER, note TEXT DEFAULT '', entitlement_id INTEGER)""")
            c.execute("CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status)")
            c.execute("""CREATE TABLE IF NOT EXISTS ip_limits (
                key TEXT PRIMARY KEY, n INTEGER, window_start_ms INTEGER)""")
            c.commit()

    # ------------------------------------------------------------------ helpers
    def _one(self, sql: str, args: tuple = ()):
        with self.lock:
            cur = self.c.execute(sql, args)
            row = cur.fetchone()
            cols = [d[0] for d in cur.description] if cur.description else []
        return dict(zip(cols, row)) if row else None

    def _all(self, sql: str, args: tuple = ()):
        with self.lock:
            cur = self.c.execute(sql, args)
            rows = cur.fetchall()
            cols = [d[0] for d in cur.description] if cur.description else []
        return [dict(zip(cols, r)) for r in rows]

    def _exec(self, sql: str, args: tuple = ()) -> int:
        with self.lock:
            cur = self.c.execute(sql, args)
            self.c.commit()
            return cur.lastrowid

    def _rate(self, key: str, limit: int, window_ms: int) -> None:
        """固定窗口限流：超限抛 429。"""
        now = now_ms()
        with self.lock:
            row = self.c.execute("SELECT n, window_start_ms FROM ip_limits WHERE key=?", (key,)).fetchone()
            if not row or now - row[1] > window_ms:
                self.c.execute("INSERT OR REPLACE INTO ip_limits VALUES (?,?,?)", (key, 1, now))
            elif row[0] >= limit:
                self.c.commit()
                raise HTTPException(status_code=429, detail="操作过于频繁，请稍后再试")
            else:
                self.c.execute("UPDATE ip_limits SET n=n+1 WHERE key=?", (key,))
            self.c.commit()

    def _new_invite_code(self) -> str:
        for _ in range(20):
            code = f"{secrets.randbelow(900000) + 100000}"
            if not self._one("SELECT 1 FROM accounts WHERE invite_code=?", (code,)):
                return code
        return secrets.token_hex(3)

    # ------------------------------------------------------------------ auth
    def request_code(self, email: str, ip: str) -> None:
        email = _norm_email(email)
        self._rate(f"code:ip:{ip}", 12, 3600_000)
        self._rate(f"code:email:{email}", 1, 60_000)
        code = f"{secrets.randbelow(900000) + 100000}"
        self._exec(
            "INSERT OR REPLACE INTO login_codes VALUES (?,?,?,?,?,?)",
            (email, _sha(code), now_ms() + 10 * 60_000, 0, now_ms(), ip),
        )
        text = f"你的 Lexora 登录验证码：{code}\n10 分钟内有效。如非本人操作请忽略。"
        html = _wrap_html("登录验证码", f"""<p style="margin:0 0 10px;color:#4a564f">在 Obsidian 的 Lexora 插件中输入以下验证码完成登录：</p>
<div style="font-size:30px;letter-spacing:8px;font-weight:700;padding:14px 0;color:#1f6b43">{code}</div>
<p style="margin:0;color:#8a948e;font-size:12px">10 分钟内有效。如非本人操作请忽略此邮件。</p>""")
        if self.mailer.configured:
            self.mailer.send(email, "Lexora 登录验证码", text, html)
        else:
            # 开发环境：无 SMTP 时打印到日志
            print(f"[members] 登录验证码 {email}: {code}")

    def verify_code(self, email: str, code: str, device: str, invite_code: str = "") -> dict:
        email = _norm_email(email)
        row = self._one("SELECT * FROM login_codes WHERE email=?", (email,))
        if not row or now_ms() > row["expires_ms"]:
            raise HTTPException(status_code=400, detail="验证码已过期，请重新获取")
        if row["attempts"] >= 5:
            raise HTTPException(status_code=429, detail="尝试次数过多，请重新获取验证码")
        if _sha(code.strip()) != row["code_hash"]:
            self._exec("UPDATE login_codes SET attempts=attempts+1 WHERE email=?", (email,))
            raise HTTPException(status_code=400, detail="验证码不正确")
        self._exec("DELETE FROM login_codes WHERE email=?", (email,))
        acct = self._one("SELECT * FROM accounts WHERE email=?", (email,))
        created = False
        if not acct:
            inviter = None
            if invite_code:
                inv = self._one("SELECT id FROM accounts WHERE invite_code=?", (invite_code.strip(),))
                inviter = inv["id"] if inv else None
            aid = self._exec(
                "INSERT INTO accounts (email, created_ms, last_login_ms, invite_code, invited_by) VALUES (?,?,?,?,?)",
                (email, now_ms(), now_ms(), self._new_invite_code(), inviter),
            )
            acct = self._one("SELECT * FROM accounts WHERE id=?", (aid,))
            created = True
            # 新账号：3 天全功能试用（worker 转录另按试用配额计）
            self.grant(aid, "trial", days=self.trial_days, ref="signup")
            if inviter:
                self._invite_signup_reward(inviter, aid, device)
        else:
            self._exec("UPDATE accounts SET last_login_ms=? WHERE id=?", (now_ms(), acct["id"]))
        token = "lxa_" + secrets.token_urlsafe(32)
        self._exec(
            "INSERT INTO tokens VALUES (?,?,?,?,?)",
            (_sha(token), acct["id"], (device or "")[:64], now_ms(), now_ms()),
        )
        return {"token": token, "created": created, "me": self.me(acct["id"])}

    def resolve_token(self, token: str) -> Optional[dict]:
        if not token.startswith("lxa_"):
            return None
        row = self._one("SELECT t.account_id, a.email FROM tokens t JOIN accounts a ON a.id=t.account_id WHERE t.token_hash=?", (_sha(token),))
        if not row:
            return None
        if secrets.randbelow(20) == 0:  # 偶尔刷新 last_seen，避免每请求写盘
            self._exec("UPDATE tokens SET last_seen_ms=? WHERE token_hash=?", (now_ms(), _sha(token)))
        return {"id": row["account_id"], "email": row["email"]}

    def logout(self, token: str) -> None:
        self._exec("DELETE FROM tokens WHERE token_hash=?", (_sha(token),))

    # ------------------------------------------------------------------ entitlements
    def _queue_end(self, account_id: int) -> tuple[int, bool]:
        """返回 (队列最晚结束时间, 是否已有永久)。"""
        rows = self._all("SELECT end_ms FROM entitlements WHERE account_id=? AND revoked=0", (account_id,))
        if any(r["end_ms"] is None for r in rows):
            return now_ms(), True
        ends = [r["end_ms"] for r in rows if r["end_ms"]]
        return (max(ends) if ends else now_ms()), False

    def grant(self, account_id: int, source: str, *, months: int = 0, days: int = 0,
              forever: bool = False, ref: str = "") -> dict:
        latest, _ = self._queue_end(account_id)
        start = max(now_ms(), latest)
        end: Optional[int]
        if forever:
            end = None
        else:
            end = start
            if months:
                end = add_months(end, months)
            if days:
                end = end + days * MS_DAY
            if end <= start:
                raise HTTPException(status_code=400, detail="时长无效")
        eid = self._exec(
            "INSERT INTO entitlements (account_id, start_ms, end_ms, source, ref, created_ms) VALUES (?,?,?,?,?,?)",
            (account_id, start, end, source, ref[:120], now_ms()),
        )
        return self._one("SELECT * FROM entitlements WHERE id=?", (eid,))

    # ------------------------------------------------------------------ invites
    INVITE_SIGNUP_CAP = 20  # 每个账号最多因「好友注册」得奖 20 次

    def _invite_signup_reward(self, inviter: int, friend: int, device: str) -> None:
        """好友完成邮箱验证注册：邀请人 +7 天。防刷：同设备注册不计，封顶 20 次。"""
        try:
            if device and self._one(
                "SELECT 1 FROM tokens WHERE account_id=? AND device=? LIMIT 1", (inviter, (device or "")[:64])
            ):
                return  # 邀请人自己的设备上注册，疑似自邀
            n = self._one(
                "SELECT COUNT(*) AS n FROM entitlements WHERE account_id=? AND source='invite' AND ref LIKE 'signup:%'",
                (inviter,),
            )["n"]
            if n >= self.INVITE_SIGNUP_CAP:
                return
            self.grant(inviter, "invite", days=7, ref=f"signup:{friend}")
            row = self._one("SELECT email FROM accounts WHERE id=?", (inviter,))
            if row and self.mailer.configured:
                st = self.status(inviter)
                until = "永久" if st["permanent"] else (_fmt_date(st["until"]) if st["until"] else "—")
                text = f"你邀请的好友已完成注册，Pro +7 天，当前到期：{until}。好友首次付费后你还将再得 1 个月。"
                html = _wrap_html("邀请奖励 +7 天", f"""<p style="margin:0 0 8px;color:#4a564f">你邀请的好友已完成注册，<b>Pro +7 天</b>。</p>
<p style="margin:0;color:#8a948e;font-size:12px">当前到期：{until} · 好友首次付费后再得 1 个月 · 注册奖励 {n + 1}/{self.INVITE_SIGNUP_CAP}</p>""")
                self.mailer.send_async(row["email"], "Lexora · 邀请奖励 +7 天", text, html)
        except Exception as e:  # noqa: BLE001  奖励失败不影响注册
            print(f"[members] 邀请注册奖励失败: {e}")

    def _invite_paid_reward(self, buyer: int, oid: str) -> None:
        """好友首次付费：邀请人 +1 个月（每个好友只触发一次）。"""
        try:
            acct = self._one("SELECT invited_by FROM accounts WHERE id=?", (buyer,))
            inviter = acct["invited_by"] if acct else None
            if not inviter:
                return
            paid = self._one("SELECT COUNT(*) AS n FROM orders WHERE account_id=? AND status='paid'", (buyer,))["n"]
            if paid != 1:
                return  # 不是首单
            if self._one("SELECT 1 FROM entitlements WHERE account_id=? AND source='invite' AND ref LIKE ? LIMIT 1",
                         (inviter, f"paid:{buyer}:%")):
                return
            self.grant(inviter, "invite", months=1, ref=f"paid:{buyer}:{oid}")
            row = self._one("SELECT email FROM accounts WHERE id=?", (inviter,))
            if row and self.mailer.configured:
                st = self.status(inviter)
                until = "永久" if st["permanent"] else (_fmt_date(st["until"]) if st["until"] else "—")
                text = f"你邀请的好友完成了首次付费，Pro +1 个月，当前到期：{until}。感谢推荐 Lexora！"
                html = _wrap_html("邀请奖励 +1 个月", f"""<p style="margin:0 0 8px;color:#4a564f">你邀请的好友完成了首次付费，<b>Pro +1 个月</b>。</p>
<p style="margin:0;color:#8a948e;font-size:12px">当前到期：{until} · 感谢推荐 Lexora！</p>""")
                self.mailer.send_async(row["email"], "Lexora · 邀请奖励 +1 个月", text, html)
        except Exception as e:  # noqa: BLE001
            print(f"[members] 邀请付费奖励失败: {e}")

    def admin_invites(self) -> dict:
        """管理台：邀请榜 + 最近被邀请注册的账号。"""
        inviters = self._all("""SELECT a.id, a.email, a.invite_code,
                 (SELECT COUNT(*) FROM accounts f WHERE f.invited_by=a.id) AS invited,
                 (SELECT COUNT(*) FROM entitlements e WHERE e.account_id=a.id AND e.source='invite' AND e.ref LIKE 'signup:%' AND e.revoked=0) AS signup_rewards,
                 (SELECT COUNT(*) FROM entitlements e WHERE e.account_id=a.id AND e.source='invite' AND e.ref LIKE 'paid:%' AND e.revoked=0) AS paid_rewards
               FROM accounts a
               WHERE EXISTS (SELECT 1 FROM accounts f WHERE f.invited_by=a.id)
               ORDER BY invited DESC, a.id LIMIT 200""")
        recent = self._all("""SELECT f.email, f.created_ms, i.email AS inviter_email,
                 EXISTS(SELECT 1 FROM entitlements e WHERE e.account_id=i.id AND e.source='invite' AND e.ref='signup:'||f.id AND e.revoked=0) AS rewarded,
                 EXISTS(SELECT 1 FROM entitlements e WHERE e.account_id=i.id AND e.source='invite' AND e.ref LIKE 'paid:'||f.id||':%' AND e.revoked=0) AS paid
               FROM accounts f JOIN accounts i ON i.id=f.invited_by
               ORDER BY f.created_ms DESC LIMIT 100""")
        return {
            "inviters": [dict(r) for r in inviters],
            "recent": [dict(r) for r in recent],
            "cap": self.INVITE_SIGNUP_CAP,
        }

    def revoke(self, entitlement_id: int) -> None:
        self._exec("UPDATE entitlements SET revoked=1 WHERE id=?", (entitlement_id,))

    def status(self, account_id: int) -> dict:
        """档位、到期、权益来源；trial_only 表示当前仅靠试用权益（worker 配额按试用计）。"""
        now = now_ms()
        rows = self._all(
            "SELECT * FROM entitlements WHERE account_id=? AND revoked=0 AND (end_ms IS NULL OR end_ms > ?) ORDER BY start_ms",
            (account_id, now),
        )
        active = [r for r in rows if r["start_ms"] <= now]
        permanent = any(r["end_ms"] is None for r in rows)
        until = None if permanent else (max(r["end_ms"] for r in rows) if rows else None)
        tier = "pro" if active else "free"
        trial_only = bool(active) and all(r["source"] == "trial" for r in rows)
        return {
            "tier": tier, "until": until, "permanent": permanent, "trialOnly": trial_only,
            "sources": sorted({r["source"] for r in rows}),
            "queue": [{"id": r["id"], "start": r["start_ms"], "end": r["end_ms"], "source": r["source"], "ref": r["ref"]} for r in rows],
        }

    def quota_mode(self, account_id: int) -> str:
        st = self.status(account_id)
        if st["tier"] != "pro":
            return "free"
        return "trial" if st["trialOnly"] else "pro"

    # ------------------------------------------------------------------ me
    def me(self, account_id: int) -> dict:
        acct = self._one("SELECT * FROM accounts WHERE id=?", (account_id,))
        if not acct:
            raise HTTPException(status_code=401, detail="账号不存在")
        st = self.status(account_id)
        devices = self._all("SELECT device, first_ts FROM devices WHERE identity=?", (f"acct:{account_id}",))
        invited = self._all("""SELECT f.email, f.created_ms, f.id,
             EXISTS(SELECT 1 FROM entitlements e WHERE e.account_id=? AND e.source='invite' AND e.ref='signup:'||f.id AND e.revoked=0) AS rewarded,
             EXISTS(SELECT 1 FROM entitlements e WHERE e.account_id=? AND e.source='invite' AND e.ref LIKE 'paid:'||f.id||':%' AND e.revoked=0) AS paid
           FROM accounts f WHERE f.invited_by=? ORDER BY f.created_ms DESC""", (account_id, account_id, account_id))
        lic = None
        if st["tier"] == "pro" and self.sign_license:
            # 离线凭证：有效期 = min(权益结束, 30 天)，插件复用既有 Ed25519 验签
            exp = now_ms() + 30 * MS_DAY
            if st["until"]:
                exp = min(exp, st["until"])
            try:
                lic = self.sign_license(acct["email"], exp)
            except Exception as e:  # noqa: BLE001
                print(f"[members] 签发离线凭证失败: {e}")
        return {
            "id": acct["id"], "email": acct["email"], "createdAt": acct["created_ms"],
            "tier": st["tier"], "until": st["until"], "permanent": st["permanent"],
            "trialOnly": st["trialOnly"], "sources": st["sources"], "queue": st["queue"],
            "inviteCode": acct["invite_code"],
            "invited": [{"email": _mask(e["email"]), "at": e["created_ms"],
                         "rewarded": bool(e["rewarded"]), "paid": bool(e["paid"])} for e in invited],
            "inviteStats": {
                "count": len(invited),
                "signupRewards": sum(1 for e in invited if e["rewarded"]),
                "paidRewards": sum(1 for e in invited if e["paid"]),
                "cap": self.INVITE_SIGNUP_CAP,
            },
            "devices": [{"id": d["device"], "since": int(d["first_ts"] * 1000)} for d in devices],
            "license": lic,
            "pricing": self.pricing,
        }

    # ------------------------------------------------------------------ redeem
    def create_codes(self, *, count: int, grant_kind: str, grant_value: int, valid_from_ms: Optional[int],
                     valid_until_ms: Optional[int], max_uses: Optional[int], campaign: str, note: str) -> list[str]:
        if grant_kind not in ("days", "months", "forever"):
            raise HTTPException(status_code=400, detail="grant_kind 须为 days/months/forever")
        if grant_kind != "forever" and grant_value <= 0:
            raise HTTPException(status_code=400, detail="时长须大于 0")
        count = max(1, min(count, 500))
        codes: list[str] = []
        alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        for _ in range(count):
            while True:
                body = "".join(secrets.choice(alphabet) for _ in range(12))
                code = f"LX-{body[:4]}-{body[4:8]}-{body[8:]}"
                if not self._one("SELECT 1 FROM redeem_codes WHERE code=?", (code,)):
                    break
            self._exec(
                "INSERT INTO redeem_codes (code, grant_kind, grant_value, valid_from_ms, valid_until_ms, max_uses, campaign, note, created_ms) VALUES (?,?,?,?,?,?,?,?,?)",
                (code, grant_kind, grant_value, valid_from_ms, valid_until_ms, max_uses, campaign[:60], note[:200], now_ms()),
            )
            codes.append(code)
        return codes

    def redeem(self, account_id: int, raw: str) -> dict:
        raw = (raw or "").strip()
        if raw.startswith("LEXORA1."):
            return self._redeem_legacy(account_id, raw)
        code = raw.upper().replace(" ", "")
        if not code.startswith("LX-"):
            code = "LX-" + code
        row = self._one("SELECT * FROM redeem_codes WHERE code=?", (code,))
        now = now_ms()
        if not row or not row["enabled"]:
            raise HTTPException(status_code=404, detail="兑换码无效")
        if row["valid_from_ms"] and now < row["valid_from_ms"]:
            raise HTTPException(status_code=400, detail="兑换码尚未开始生效")
        if row["valid_until_ms"] and now > row["valid_until_ms"]:
            raise HTTPException(status_code=400, detail="兑换码已过期")
        if row["max_uses"] is not None and row["uses"] >= row["max_uses"]:
            raise HTTPException(status_code=400, detail="兑换码使用次数已满")
        if self._one("SELECT 1 FROM redemptions WHERE code=? AND account_id=?", (code, account_id)):
            raise HTTPException(status_code=400, detail="你已经使用过这个兑换码")
        ent = self.grant(
            account_id, "redeem",
            months=row["grant_value"] if row["grant_kind"] == "months" else 0,
            days=row["grant_value"] if row["grant_kind"] == "days" else 0,
            forever=row["grant_kind"] == "forever", ref=code,
        )
        self._exec("INSERT INTO redemptions VALUES (?,?,?,?)", (code, account_id, now, ent["id"]))
        self._exec("UPDATE redeem_codes SET uses=uses+1 WHERE code=?", (code,))
        return {"ok": True, "grant": _grant_label(row["grant_kind"], row["grant_value"]), "me": self.me(account_id)}

    def _redeem_legacy(self, account_id: int, key: str) -> dict:
        """旧版离线 key → 导入剩余时长；key 哈希记入 redemptions 防重复导入。"""
        email = self.verify_license_key(key)
        if not email:
            raise HTTPException(status_code=400, detail="license key 无效或已过期")
        try:
            p64 = key.split(".")[1]
            payload = json.loads(base64.urlsafe_b64decode(p64 + "=" * (-len(p64) % 4)))
            exp = int(payload["exp"])
        except Exception:  # noqa: BLE001
            raise HTTPException(status_code=400, detail="license key 解析失败")
        h = "LEGACY-" + _sha(key)[:24]
        if self._one("SELECT 1 FROM redemptions WHERE code=?", (h,)):
            raise HTTPException(status_code=400, detail="这个 key 已经导入过账号")
        remain_days = max(1, (exp - now_ms()) // MS_DAY)
        ent = self.grant(account_id, "legacy", days=int(remain_days), ref=f"key:{email}")
        self._exec("INSERT INTO redemptions VALUES (?,?,?,?)", (h, account_id, now_ms(), ent["id"]))
        return {"ok": True, "grant": f"{remain_days} 天（旧 key 剩余时长）", "me": self.me(account_id)}

    # ------------------------------------------------------------------ orders（路径 C）
    def _free_cents(self) -> int:
        used = {r["amount_cents"] % 100 for r in self._all("SELECT amount_cents FROM orders WHERE status IN ('pending','claimed')")}
        for _ in range(60):
            c = secrets.randbelow(99) + 1
            if c not in used:
                return c
        return secrets.randbelow(99) + 1

    def create_order(self, account_id: int, plan: str, qty: int) -> dict:
        if plan not in self.pricing:
            raise HTTPException(status_code=400, detail="未知套餐")
        qty = max(1, min(int(qty or 1), 100))
        open_n = self._one("SELECT COUNT(*) AS n FROM orders WHERE account_id=? AND status IN ('pending','claimed')", (account_id,))["n"]
        if open_n >= 3:
            raise HTTPException(status_code=429, detail="你有多笔未完成订单，请先处理或等待确认")
        p = self.pricing[plan]
        base = int(round(float(p["price"]) * 100)) * qty
        amount = base - (base % 100) + self._free_cents() if base % 100 == 0 else base
        alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        while True:
            oid = "LX" + "".join(secrets.choice(alphabet) for _ in range(5))
            if not self._one("SELECT 1 FROM orders WHERE id=?", (oid,)):
                break
        self._exec(
            "INSERT INTO orders (id, account_id, plan, qty, months, amount_cents, status, created_ms) VALUES (?,?,?,?,?,?,?,?)",
            (oid, account_id, plan, qty, int(p["months"]) * qty, amount, "pending", now_ms()),
        )
        return self.order(oid)

    def order(self, oid: str) -> dict:
        row = self._one("SELECT o.*, a.email FROM orders o JOIN accounts a ON a.id=o.account_id WHERE o.id=?", (oid,))
        if not row:
            raise HTTPException(status_code=404, detail="订单不存在")
        return row

    def claim_order(self, account_id: int, oid: str) -> dict:
        row = self.order(oid)
        if row["account_id"] != account_id:
            raise HTTPException(status_code=403, detail="不是你的订单")
        if row["status"] == "pending":
            self._exec("UPDATE orders SET status='claimed', claimed_ms=? WHERE id=?", (now_ms(), oid))
        return self.order(oid)

    def cancel_order(self, oid: str, by_account: Optional[int] = None) -> dict:
        row = self.order(oid)
        if by_account is not None and row["account_id"] != by_account:
            raise HTTPException(status_code=403, detail="不是你的订单")
        if row["status"] in ("pending", "claimed"):
            self._exec("UPDATE orders SET status='cancelled' WHERE id=?", (oid,))
        return self.order(oid)

    def confirm_order(self, oid: str, note: str = "") -> dict:
        row = self.order(oid)
        if row["status"] == "paid":
            return row
        if row["status"] == "cancelled":
            raise HTTPException(status_code=400, detail="订单已取消")
        ent = self.grant(row["account_id"], "paid", months=row["months"], ref=oid)
        self._exec("UPDATE orders SET status='paid', paid_ms=?, note=?, entitlement_id=? WHERE id=?",
                   (now_ms(), note[:200], ent["id"], oid))
        st = self.status(row["account_id"])
        until = _fmt_date(st["until"]) if st["until"] else "永久"
        amount = row["amount_cents"] / 100
        text = f"订单 {oid} 已确认收款 ¥{amount:.2f}（{self.pricing[row['plan']]['label']} × {row['qty']}）。\nLexora Pro 已到账，当前到期：{until}。\n打开 Obsidian 即自动生效，感谢支持！"
        html = _wrap_html("收款已确认，Pro 已到账", f"""<p style="margin:0 0 8px;color:#4a564f">订单 <b>{oid}</b> · ¥{amount:.2f} · {self.pricing[row['plan']]['label']} × {row['qty']}</p>
<p style="margin:0 0 8px;color:#4a564f">Lexora Pro 已加入你的权益队列，当前到期：<b>{until}</b></p>
<p style="margin:0;color:#8a948e;font-size:12px">回到 Obsidian，插件会在一分钟内自动刷新；也可在「订阅」页点刷新。</p>""")
        if self.mailer.configured:
            self.mailer.send_async(row["email"], f"Lexora · 订单 {oid} 已到账", text, html)
        self._invite_paid_reward(row["account_id"], oid)
        return self.order(oid)

    def reconcile(self, text: str) -> list[dict]:
        """粘贴账单文本：按「金额分位尾数 + 订单号」匹配待确认订单。只给候选，不自动确认。"""
        import re as _re
        open_orders = self._all("SELECT o.*, a.email FROM orders o JOIN accounts a ON a.id=o.account_id WHERE status IN ('pending','claimed')")
        found: list[dict] = []
        amounts = {int(round(float(m) * 100)) for m in _re.findall(r"(\d+\.\d{2})", text)}
        ids = set(_re.findall(r"LX[A-Z2-9]{5}", text.upper()))
        for o in open_orders:
            hit_amt = o["amount_cents"] in amounts
            hit_id = o["id"] in ids
            if hit_amt or hit_id:
                found.append({**o, "match": "金额+订单号" if hit_amt and hit_id else ("金额" if hit_amt else "订单号")})
        return found

    # ------------------------------------------------------------------ pay config
    def pay_config(self) -> dict:
        cfg_path = self.pay_dir / "config.json"
        cfg = {"payee": "", "note": "付款时请备注订单号"}
        if cfg_path.exists():
            try:
                cfg.update(json.loads(cfg_path.read_text("utf-8")))
            except Exception:  # noqa: BLE001
                pass
        methods = [m for m in ("wechat", "alipay") if (self.pay_dir / f"{m}.png").exists()]
        return {"payee": cfg.get("payee", ""), "note": cfg.get("note", ""), "methods": methods, "pricing": self.pricing}

    def save_pay_config(self, payee: str, note: str) -> dict:
        (self.pay_dir / "config.json").write_text(json.dumps({"payee": payee[:40], "note": note[:120]}, ensure_ascii=False), "utf-8")
        return self.pay_config()

    # ------------------------------------------------------------------ admin lists
    def admin_accounts(self, q: str = "", limit: int = 200) -> list[dict]:
        rows = self._all(
            "SELECT id, email, created_ms, last_login_ms, invite_code, invited_by FROM accounts WHERE email LIKE ? ORDER BY created_ms DESC LIMIT ?",
            (f"%{q.strip().lower()}%", limit),
        )
        out = []
        for r in rows:
            st = self.status(r["id"])
            dev = self._one("SELECT COUNT(*) AS n FROM devices WHERE identity=?", (f"acct:{r['id']}",))["n"]
            out.append({**r, "tier": st["tier"], "until": st["until"], "permanent": st["permanent"], "sources": st["sources"], "devices": dev})
        return out

    def admin_account(self, account_id: int) -> dict:
        me = self.me(account_id)
        ents = self._all("SELECT * FROM entitlements WHERE account_id=? ORDER BY start_ms DESC", (account_id,))
        orders = self._all("SELECT * FROM orders WHERE account_id=? ORDER BY created_ms DESC", (account_id,))
        reds = self._all("SELECT * FROM redemptions WHERE account_id=? ORDER BY at_ms DESC", (account_id,))
        me.pop("license", None)
        return {**me, "entitlements": ents, "orders": orders, "redemptions": reds}

    def unbind_device(self, account_id: int, device: str) -> None:
        self._exec("DELETE FROM devices WHERE identity=? AND device=?", (f"acct:{account_id}", device))

    def admin_codes(self, limit: int = 300) -> list[dict]:
        return self._all("SELECT * FROM redeem_codes ORDER BY created_ms DESC LIMIT ?", (limit,))

    def code_uses(self, code: str) -> list[dict]:
        return self._all(
            "SELECT r.at_ms, a.email FROM redemptions r JOIN accounts a ON a.id=r.account_id WHERE r.code=? ORDER BY r.at_ms DESC",
            (code,),
        )

    def set_code_enabled(self, code: str, enabled: bool) -> None:
        self._exec("UPDATE redeem_codes SET enabled=? WHERE code=?", (1 if enabled else 0, code))

    def admin_orders(self, status: str = "", limit: int = 300) -> list[dict]:
        if status:
            return self._all("SELECT o.*, a.email FROM orders o JOIN accounts a ON a.id=o.account_id WHERE status=? ORDER BY created_ms DESC LIMIT ?", (status, limit))
        return self._all("SELECT o.*, a.email FROM orders o JOIN accounts a ON a.id=o.account_id ORDER BY created_ms DESC LIMIT ?", (limit,))

    def overview(self) -> dict:
        now = now_ms()
        # 在期订阅 = 持有任一未到期的非试用权益（含排队中尚未开始的，已付费就算在期）
        active = self._one(
            "SELECT COUNT(DISTINCT account_id) AS n FROM entitlements WHERE revoked=0 AND (end_ms IS NULL OR end_ms>?) AND source!='trial'",
            (now,),
        )["n"]
        trial = self._one(
            "SELECT COUNT(DISTINCT account_id) AS n FROM entitlements WHERE revoked=0 AND source='trial' AND start_ms<=? AND end_ms>?",
            (now, now),
        )["n"]
        rev = self._one("SELECT COALESCE(SUM(amount_cents),0) AS c FROM orders WHERE status='paid'")["c"]
        rev30 = self._one("SELECT COALESCE(SUM(amount_cents),0) AS c FROM orders WHERE status='paid' AND paid_ms>?", (now - 30 * MS_DAY,))["c"]
        pending = self._one("SELECT COUNT(*) AS n FROM orders WHERE status IN ('pending','claimed')")["n"]
        claimed = self._one("SELECT COUNT(*) AS n FROM orders WHERE status='claimed'")["n"]
        accounts = self._one("SELECT COUNT(*) AS n FROM accounts")["n"]
        invited = self._one("SELECT COUNT(*) AS n FROM accounts WHERE invited_by IS NOT NULL")["n"]
        return {"activePro": active, "activeTrial": trial, "revenueCents": rev, "revenue30dCents": rev30,
                "pendingOrders": pending, "claimedOrders": claimed, "accounts": accounts, "invited": invited,
                "mailConfigured": self.mailer.configured}

    # ------------------------------------------------------------------ admin-issued code mail
    def email_code(self, to: str, code: str, label: str) -> None:
        to = _norm_email(to)
        text = f"你的 Lexora 兑换码：{code}\n权益：{label}\n在 Obsidian → Lexora → 订阅 → 兑换码 中输入即可到账。"
        html = _wrap_html("你的 Lexora 兑换码", f"""<p style="margin:0 0 10px;color:#4a564f">权益：<b>{label}</b></p>
<div style="font-size:22px;letter-spacing:2px;font-weight:700;padding:12px 14px;background:#eaf7ef;border-radius:8px;color:#1f6b43;font-family:Menlo,monospace">{code}</div>
<p style="margin:12px 0 0;color:#8a948e;font-size:12px">在 Obsidian → Lexora → 订阅 → 兑换码 中输入即可到账。每个账号同一兑换码仅可使用一次。</p>""")
        self.mailer.send(to, "你的 Lexora 兑换码", text, html)


def _mask(email: str) -> str:
    name, _, dom = email.partition("@")
    if len(name) <= 2:
        return name[0] + "*@" + dom
    return name[0] + "*" * (len(name) - 2) + name[-1] + "@" + dom


def _fmt_date(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d")


def _grant_label(kind: str, value: int) -> str:
    if kind == "forever":
        return "永久 Pro"
    if kind == "months":
        return f"{value} 个月 Pro"
    return f"{value} 天 Pro"
