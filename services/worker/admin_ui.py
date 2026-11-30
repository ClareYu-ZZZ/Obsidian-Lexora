"""运营控制台前端（单文件内嵌，视觉规范来自设计稿「Lexora 运营控制台」画板）。"""

LOGIN_HTML = """<!DOCTYPE html>
<html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>登录 · Lexora 运营控制台</title><style>
:root{color-scheme:dark}*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:26px;
background:#0E1319;color:#E7EDF4;font:14px/1.6 -apple-system,"PingFang SC","Microsoft YaHei",system-ui,sans-serif;padding:32px 16px}
.card{width:100%;max-width:400px;background:#141B25;border:1px solid #1E2836;border-radius:16px;padding:36px 34px;display:flex;flex-direction:column;gap:22px}
.mark{width:52px;height:52px;border-radius:14px;background:#123024;display:flex;align-items:center;justify-content:center;margin:0 auto}
h1{margin:10px 0 0;font-size:19px;text-align:center}
.sub{font-size:12.5px;color:#6E8197;text-align:center;margin-top:5px}
label{font-size:12.5px;color:#8CA0B5}
input[type=password]{width:100%;background:#0E1319;border:1px solid #273243;border-radius:10px;padding:12px 14px;font-size:14px;color:#E7EDF4;letter-spacing:2px}
input[type=password]:focus{outline:none;border-color:#2E9E68}
.hint{font-size:11.5px;color:#56677C;margin-top:6px}
button{width:100%;font-size:14.5px;padding:12px 0;border-radius:10px;border:none;background:#2E9E68;color:#07130C;font-weight:700;cursor:pointer}
button:hover{background:#35B377}
.rem{display:flex;align-items:center;gap:8px;font-size:12.5px;color:#8CA0B5;cursor:pointer}
.rem input{width:15px;height:15px;accent-color:#2E9E68}
.err{display:none;font-size:12.5px;color:#FF8585;background:#2B1515;border:1px solid #4A2222;border-radius:8px;padding:9px 12px}
.status{display:inline-flex;align-items:center;gap:7px;font-size:12px;color:#5EE6A8;background:#12271C;border:1px solid #1E4631;border-radius:999px;padding:5px 14px}
.dot{width:6px;height:6px;border-radius:50%;background:#3FD68F}
footer{display:flex;flex-wrap:wrap;gap:26px;justify-content:center;align-items:center}
footer a{display:inline-flex;align-items:center;gap:7px;font-size:13px;color:#9FB2C6;text-decoration:none}
footer a:hover{color:#E7EDF4}
.c{font-size:12px;color:#56677C}
</style></head><body>
<form class="card" id="f">
  <div><div class="mark"><svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#3FD68F" stroke-width="2.2" stroke-linecap="round"><path d="M4 19V5M4 19h16M9 15l3-6 3 4 3-7"/></svg></div>
  <h1>Lexora 运营控制台</h1><div class="sub" id="host"></div></div>
  <div class="err" id="err"></div>
  <div><label for="t">管理 token</label>
    <input id="t" type="password" autocomplete="current-password" placeholder="••••••••••••••••">
    <div class="hint">即 LEXORA_TOKEN · 仅站长持有 · 连续失败 5 次将锁定 10 分钟</div></div>
  <button type="submit">登 录</button>
  <label class="rem"><input type="checkbox" id="rem" checked>7 天内免登录（仅本浏览器）</label>
</form>
<div class="status"><span class="dot"></span><span id="st">服务正常</span></div>
<footer>
  <a href="https://github.com/ClareYu-ZZZ/Obsidian-Lexora"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 19c-4.3 1.4-4.3-2.5-6-3m12 5v-3.5c0-1 .1-1.4-.5-2 2.8-.3 5.5-1.4 5.5-6a4.6 4.6 0 0 0-1.3-3.2 4.2 4.2 0 0 0-.1-3.2s-1.1-.3-3.5 1.3a12.3 12.3 0 0 0-6.2 0C6.5 2.8 5.4 3.1 5.4 3.1a4.2 4.2 0 0 0-.1 3.2A4.6 4.6 0 0 0 4 9.5c0 4.6 2.7 5.7 5.5 6-.6.6-.6 1.2-.5 2V21"/></svg>GitHub</a>
  <a href="https://clareyu-zzz.github.io/Obsidian-Lexora/"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5zM4 18V5.5M8 7h8M8 10.5h5"/></svg>使用文档</a>
  <a href="https://github.com/ClareYu-ZZZ/Obsidian-Lexora/releases"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M12 3v12M7.5 10.5L12 15l4.5-4.5M4 19h16"/></svg>版本下载</a>
  <span class="c">© 2026 Lexora · MIT</span>
</footer>
<script>
document.getElementById('host').textContent=location.host;
fetch('/healthz').then(r=>r.json()).then(d=>{document.getElementById('st').textContent='服务正常 · v'+(d.version||d.apiVersion)+' · whisper '+d.model}).catch(()=>{});
document.getElementById('f').addEventListener('submit',async(e)=>{
  e.preventDefault();
  const err=document.getElementById('err');err.style.display='none';
  const r=await fetch('/admin/login',{method:'POST',headers:{'content-type':'application/json'},
    body:JSON.stringify({token:document.getElementById('t').value,remember:document.getElementById('rem').checked})});
  if(r.ok){location.href='/admin';return}
  const d=await r.json().catch(()=>({}));
  err.textContent=d.detail||('登录失败 HTTP '+r.status);err.style.display='block';
});
</script></body></html>"""

ADMIN_HTML = """<!DOCTYPE html>
<html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lexora 运营控制台</title><style>
:root{color-scheme:dark}*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:flex;flex-wrap:wrap;background:#0E1319;color:#E7EDF4;
font:14px/1.6 -apple-system,"PingFang SC","Microsoft YaHei",system-ui,sans-serif}
a{color:#9FB2C6;text-decoration:none}a:hover{color:#E7EDF4}
nav{flex:1 1 216px;max-width:240px;padding:28px 16px;border-right:1px solid #1A2330;display:flex;flex-direction:column;gap:28px}
.logo{display:flex;align-items:center;gap:10px;padding:0 10px}
.mark{width:30px;height:30px;border-radius:9px;background:#123024;display:flex;align-items:center;justify-content:center}
.lt{font-size:15px;font-weight:700}.ls{font-size:11px;color:#6E8197}
.nav{display:flex;flex-direction:column;gap:4px}
.nav button{display:flex;align-items:center;gap:11px;padding:10px 12px;border-radius:9px;font-size:13.5px;background:none;border:none;color:#9FB2C6;cursor:pointer;text-align:left;width:100%}
.nav button:hover{color:#E7EDF4}
.nav button.on{background:#15331F;color:#5EE6A8;font-weight:600}
.me{margin-top:auto;padding:12px;border-radius:10px;background:#141B25;border:1px solid #1E2836;font-size:12.5px;color:#C3D0DE}
.me small{display:block;font-size:11px;color:#6E8197}
.me a{font-size:11.5px;color:#FF8585}
main{flex:999 1 560px;min-width:0;padding:26px 30px;display:flex;flex-direction:column;gap:16px}
h1{margin:0;font-size:19px}
h2{margin:0;font-size:13.5px;font-weight:600;color:#C3D0DE}
.hdr{display:flex;flex-wrap:wrap;align-items:center;gap:12px}
.pill{display:inline-flex;align-items:center;gap:6px;font-size:12px;color:#5EE6A8;background:#12271C;border:1px solid #1E4631;border-radius:999px;padding:4px 11px}
.dot{width:6px;height:6px;border-radius:50%;background:#3FD68F}
.muted{font-size:12px;color:#6E8197}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}
.card{background:#141B25;border:1px solid #1E2836;border-radius:12px;padding:15px 16px}
.card .k{font-size:12px;color:#8CA0B5}
.card .v{font-size:26px;font-weight:600;margin-top:5px;font-variant-numeric:tabular-nums}
.card .s{font-size:11px;color:#8CA0B5;margin-top:3px}
.panel{background:#141B25;border:1px solid #1E2836;border-radius:12px;overflow:hidden}
.panel .ph{display:flex;align-items:center;gap:12px;padding:14px 16px 4px}
table{border-collapse:collapse;width:100%}
th{font-size:12px;font-weight:500;color:#8CA0B5;text-align:left;padding:10px 14px;border-bottom:1px solid #212B38}
td{font-size:13px;padding:11px 14px;border-bottom:1px solid #1A2330;font-variant-numeric:tabular-nums}
tr:last-child td{border-bottom:none}
.ok{color:#3FD68F}.bad{color:#FF8585}.warn{color:#E8B44C}
.tag{font-size:11px;border-radius:999px;padding:3px 10px;white-space:nowrap}
.tag.g{color:#5EE6A8;background:#12271C}.tag.y{color:#E8B44C;background:#2B2312}.tag.b{color:#51B7F0;background:#0F2231}.tag.p{color:#C9A6F0;background:#20152E}
.btn{font-size:12.5px;padding:7px 14px;border-radius:8px;border:1px solid #273243;background:#141B25;color:#C3D0DE;cursor:pointer}
.btn:hover{border-color:#3A4A5F}
.btn.pri{border:none;background:#2E9E68;color:#07130C;font-weight:600}.btn.pri:hover{background:#35B377}
.btn.danger{border:none;background:none;color:#FF8585}
.tg{width:36px;height:20px;border-radius:999px;border:1px solid #273243;background:#0E1319;position:relative;cursor:pointer;flex:none}
.tg i{position:absolute;top:2px;left:2px;width:14px;height:14px;border-radius:50%;background:#56677C;transition:all .15s}
.tg.on{background:#2E9E68;border-color:#2E9E68}
.tg.on i{left:18px;background:#EAF6EE;width:16px;height:16px;top:1px}
input[type=text],select{background:#0E1319;border:1px solid #273243;border-radius:8px;padding:9px 12px;font-size:13px;color:#E7EDF4}
input[type=text]:focus{outline:none;border-color:#2E9E68}
svg.chart{display:block;width:100%;height:150px}
.sect{display:none;flex-direction:column;gap:16px}.sect.on{display:flex}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(380px,1fr));gap:14px}
.lib{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:14px}
.lcard{background:#141B25;border:1px solid #1E2836;border-radius:13px;padding:16px 18px;display:flex;flex-direction:column;gap:12px}
.lrow{display:flex;align-items:center;gap:12px}
.lfoot{display:flex;flex-wrap:wrap;gap:16px;align-items:center;border-top:1px solid #1A2330;padding-top:12px}
.sw{display:inline-flex;align-items:center;gap:8px;font-size:12.5px;color:#C3D0DE}
.drop{border:1.5px dashed #2C3B4E;border-radius:14px;background:#11161E;padding:22px;display:flex;flex-wrap:wrap;align-items:center;gap:18px}
.note{font-size:12px;color:#56677C;line-height:1.7}
textarea{background:#0E1319;border:1px solid #273243;border-radius:8px;padding:9px 12px;font-size:12.5px;color:#E7EDF4;font-family:inherit;width:100%;box-sizing:border-box}
input[type=number],input[type=datetime-local],input[type=email]{background:#0E1319;border:1px solid #273243;border-radius:8px;padding:9px 12px;font-size:13px;color:#E7EDF4}
.ftabs{display:flex;gap:6px;flex-wrap:wrap}.ftabs button{background:none;border:1px solid #273243;color:#8CA0B5;border-radius:999px;padding:5px 12px;font-size:12px;cursor:pointer}.ftabs button.on{color:#3FD68F;border-color:#2E9E68;background:#13201A}
.rowclick{cursor:pointer}.rowclick:hover td{background:#141B25}
.detail{background:#141B25;border:1px solid #1E2836;border-radius:13px;padding:16px 18px;display:none;flex-direction:column;gap:12px}.detail.on{display:flex}
.kv{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:8px 18px;font-size:12.5px}.kv b{color:#8CA0B5;font-weight:500;margin-right:6px}
.qr{width:120px;height:120px;object-fit:contain;background:#fff;border-radius:8px;padding:4px}
.addrow{background:#141B25;border:1px solid #1E2836;border-radius:12px;padding:14px 16px;display:flex;flex-wrap:wrap;gap:10px;align-items:end}
.fld{display:flex;flex-direction:column;gap:5px}.fld label{font-size:11.5px;color:#8CA0B5}
progress{width:180px;height:8px;accent-color:#2E9E68}
</style></head><body>
<nav>
  <div class="logo"><div class="mark"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#3FD68F" stroke-width="2.2" stroke-linecap="round"><path d="M4 19V5M4 19h16M9 15l3-6 3 4 3-7"/></svg></div>
    <div><div class="lt">Lexora</div><div class="ls">运营控制台</div></div></div>
  <div class="nav" id="nav">
    <button data-s="overview" class="on">概览</button>
    <button data-s="jobs">任务监控</button>
    <button data-s="members">会员用户</button>
    <button data-s="orders">订单</button>
    <button data-s="invites">邀请</button>
    <button data-s="redeem">兑换码</button>
    <button data-s="pay">收款与邮件</button>
    <button data-s="feeds">推荐源</button>
    <button data-s="library">公版内容库</button>
  </div>
  <div class="me"><small>站长身份</small><span id="who">ops</span><small style="margin-top:4px"><a href="#" id="logout">退出登录</a></small></div>
</nav>
<main>
  <header class="hdr">
    <h1 id="title">概览</h1>
    <span class="pill"><span class="dot"></span><span id="hostline">在线</span></span>
    <span class="muted" id="metaline"></span>
    <button class="btn pri" style="margin-left:auto" onclick="loadAll()">刷新</button>
  </header>

  <section class="sect on" id="s-overview">
    <div class="cards" id="ov-cards"></div>
    <div class="panel"><div class="ph"><h2>系统负载 · 24 小时</h2>
      <span class="muted" style="display:inline-flex;align-items:center;gap:5px"><span style="width:10px;height:2.5px;background:#3FD68F;border-radius:2px"></span>CPU</span>
      <span class="muted" style="display:inline-flex;align-items:center;gap:5px"><span style="width:10px;height:2.5px;background:#5DA9FF;border-radius:2px"></span>内存</span>
      <span class="muted" style="margin-left:auto">30s 采样 · metrics.db</span></div>
      <div style="padding:6px 16px 14px"><svg class="chart" id="chart" viewBox="0 0 960 150" preserveAspectRatio="none" role="img" aria-label="CPU 与内存曲线"></svg></div></div>
    <div class="grid2">
      <div class="panel"><div class="ph"><h2>任务统计 · 7 天</h2></div><table><thead><tr><th>类型</th><th>今日</th><th>7天</th><th>失败</th><th>均耗时</th><th>P95</th></tr></thead><tbody id="ov-kinds"></tbody></table></div>
      <div class="panel"><div class="ph"><h2>近期任务</h2></div><table><thead><tr><th>时间</th><th>类型</th><th>调用方</th><th>耗时</th><th>结果</th></tr></thead><tbody id="ov-recent"></tbody></table></div>
    </div>
  </section>

  <section class="sect" id="s-jobs">
    <div class="panel"><div class="ph"><h2>任务统计 · 7 天</h2></div><table><thead><tr><th>类型</th><th>今日</th><th>7天</th><th>失败</th><th>均耗时</th><th>P50</th><th>P95</th></tr></thead><tbody id="jb-kinds"></tbody></table></div>
    <div class="panel"><div class="ph"><h2>近期任务 · 20 条</h2></div><table><thead><tr><th>时间</th><th>类型</th><th>调用方</th><th>耗时</th><th>结果</th><th>详情</th></tr></thead><tbody id="jb-recent"></tbody></table></div>
  </section>

  <section class="sect" id="s-members">
    <div class="addrow">
      <div class="fld" style="flex:2 1 260px"><label>搜索邮箱</label><input type="text" id="mb-q" placeholder="输入邮箱片段，回车搜索" onkeydown="if(event.key==='Enter')loadMembers()"></div>
      <button class="btn" onclick="loadMembers()">搜索</button>
      <span class="muted" id="mb-count"></span>
    </div>
    <div class="panel"><table><thead><tr><th>邮箱</th><th>档位</th><th>到期</th><th>来源</th><th>设备</th><th>注册</th><th>最近登录</th></tr></thead><tbody id="mb-rows"></tbody></table></div>
    <div class="detail" id="mb-detail">
      <div class="ph" style="padding:0"><h2 id="md-title">用户</h2><button class="btn" style="margin-left:auto" onclick="$('mb-detail').classList.remove('on')">收起</button></div>
      <div class="kv" id="md-kv"></div>
      <div class="addrow" style="padding:10px 12px">
        <div class="fld"><label>赠送时长</label><div style="display:flex;gap:6px"><input type="number" id="md-days" placeholder="天" style="width:80px"><input type="number" id="md-months" placeholder="月" style="width:80px"></div></div>
        <div class="fld"><label>或</label><label class="sw"><input type="checkbox" id="md-forever"> 永久</label></div>
        <div class="fld" style="flex:1 1 160px"><label>备注</label><input type="text" id="md-note" placeholder="如：公众号活动补偿"></div>
        <button class="btn pri" onclick="grantUser()">赠送</button>
      </div>
      <div><div class="muted" style="margin-bottom:6px">权益队列</div><table><thead><tr><th>来源</th><th>开始</th><th>结束</th><th>关联</th><th>状态</th><th></th></tr></thead><tbody id="md-ents"></tbody></table></div>
      <div class="grid2">
        <div><div class="muted" style="margin-bottom:6px">设备</div><table><thead><tr><th>指纹</th><th>首次</th><th></th></tr></thead><tbody id="md-devs"></tbody></table></div>
        <div><div class="muted" style="margin-bottom:6px">订单</div><table><thead><tr><th>订单</th><th>金额</th><th>状态</th><th>时间</th></tr></thead><tbody id="md-orders"></tbody></table></div>
      </div>
    </div>
    <div class="panel"><div class="ph"><h2>签发离线 Key（旧流程）</h2><span class="muted" id="iss-hint"></span></div>
      <div class="addrow">
        <div class="fld" style="flex:2 1 220px"><label>会员邮箱</label><input type="text" id="iss-email" placeholder="user@example.com"></div>
        <div class="fld" style="flex:1 1 150px"><label>套餐</label><select id="iss-plan"></select></div>
        <div class="fld" style="flex:0 1 110px"><label>价格 ¥</label><input type="number" id="iss-price" step="0.01"></div>
        <button class="btn" id="iss-btn" onclick="issueKey()">生成 Key</button>
      </div>
      <div id="iss-out" style="display:none;margin-top:10px">
        <div class="muted" style="margin-bottom:6px">离线 key（用户可在订阅页「兑换码」栏导入账号，或直接填入设置页）：</div>
        <div style="display:flex;gap:8px;align-items:stretch">
          <textarea id="iss-key" readonly style="flex:1;height:72px;font-family:monospace;font-size:11px;resize:none"></textarea>
          <button class="btn" onclick="copyKey()">复制</button>
        </div>
      </div>
    </div>
    <div class="panel"><div class="ph"><h2>付费用户活跃 · 7 天（worker 侧）</h2></div><table><thead><tr><th>身份</th><th>今日调用</th><th>7 天调用</th><th>最近活跃</th></tr></thead><tbody id="mb-users"></tbody></table></div>
    <div class="panel" style="display:none"><table><tbody id="mb-issued"></tbody></table></div>
  </section>

  <section class="sect" id="s-orders">
    <div class="ftabs" id="od-tabs">
      <button data-st="claimed" class="on">待确认</button><button data-st="pending">未付款</button><button data-st="paid">已支付</button><button data-st="cancelled">已取消</button><button data-st="">全部</button>
    </div>
    <div class="panel"><table><thead><tr><th>订单号</th><th>邮箱</th><th>套餐</th><th>金额</th><th>状态</th><th>创建</th><th>提交付款</th><th></th></tr></thead><tbody id="od-rows"></tbody></table></div>
    <div class="panel"><div class="ph"><h2>账单对账</h2><span class="muted">把微信/支付宝账单导出文本粘贴进来，按「金额分位 + 订单号备注」匹配待确认订单</span></div>
      <div style="padding:0 16px 14px;display:flex;flex-direction:column;gap:10px">
        <textarea id="rc-text" rows="5" placeholder="粘贴账单文本（CSV / 复制的流水均可）"></textarea>
        <div style="display:flex;gap:8px;align-items:center"><button class="btn pri" onclick="reconcile()">匹配</button><span class="muted" id="rc-hint"></span></div>
        <table><thead><tr><th>订单号</th><th>邮箱</th><th>金额</th><th>匹配依据</th><th></th></tr></thead><tbody id="rc-rows"></tbody></table>
      </div>
    </div>
  </section>

  <section class="sect" id="s-invites">
    <div class="panel"><div class="ph"><h2>邀请榜</h2><span class="muted" id="iv-hint"></span></div>
      <table><thead><tr><th>邀请人</th><th>邀请码</th><th>邀请注册</th><th>注册奖励（+7 天/次）</th><th>首付奖励（+1 月/人）</th></tr></thead><tbody id="iv-rows"></tbody></table>
    </div>
    <div class="panel"><div class="ph"><h2>最近被邀请注册</h2></div>
      <table><thead><tr><th>新用户</th><th>注册时间</th><th>邀请人</th><th>注册奖励</th><th>首付奖励</th></tr></thead><tbody id="iv-recent"></tbody></table>
    </div>
  </section>

  <section class="sect" id="s-redeem">
    <div class="panel"><div class="ph"><h2>生成兑换码</h2><span class="muted">同一账号每码只能用一次；多人可用通过「最大次数」控制；时长从各自兑换那刻起算</span></div>
      <div class="addrow" style="border:none;border-radius:0 0 12px 12px">
        <div class="fld"><label>数量</label><input type="number" id="rd-count" value="1" min="1" max="500" style="width:80px"></div>
        <div class="fld"><label>权益</label><select id="rd-kind"><option value="days">按天</option><option value="months" selected>按月</option><option value="forever">永久</option></select></div>
        <div class="fld"><label>时长值</label><input type="number" id="rd-value" value="1" min="1" style="width:90px"></div>
        <div class="fld"><label>最大使用次数（空=不限）</label><input type="number" id="rd-max" placeholder="不限" style="width:120px"></div>
        <div class="fld"><label>可兑换开始</label><input type="datetime-local" id="rd-from"></div>
        <div class="fld"><label>可兑换截止</label><input type="datetime-local" id="rd-until"></div>
        <div class="fld" style="flex:1 1 140px"><label>活动</label><input type="text" id="rd-camp" placeholder="如：B站评论区"></div>
        <div class="fld" style="flex:1 1 160px"><label>备注</label><input type="text" id="rd-note"></div>
        <div class="fld" style="flex:1 1 200px"><label>邮件发送给（选填，仅发第 1 个码）</label><input type="email" id="rd-email" placeholder="user@example.com"></div>
        <button class="btn pri" onclick="createCodes()">生成</button>
      </div>
      <div id="rd-out" style="display:none;padding:0 16px 14px"><div class="muted" style="margin:8px 0 6px">已生成（每行一个，可直接复制）：</div><textarea id="rd-codes" readonly rows="4" style="font-family:monospace"></textarea></div>
    </div>
    <div class="panel"><div class="ph"><h2>兑换码列表</h2><button class="btn" style="margin-left:auto" onclick="loadCodes()">刷新</button></div>
      <table><thead><tr><th>兑换码</th><th>权益</th><th>可兑换窗口</th><th>使用</th><th>活动 / 备注</th><th>状态</th><th></th></tr></thead><tbody id="rd-rows"></tbody></table>
      <div id="rd-uses" style="padding:0 16px 12px"></div>
    </div>
  </section>

  <section class="sect" id="s-pay">
    <div class="panel"><div class="ph"><h2>收款配置（路径 C：个人收款码 + 人工确认）</h2></div>
      <div class="addrow" style="border:none">
        <div class="fld" style="flex:1 1 200px"><label>收款方显示名</label><input type="text" id="py-payee" placeholder="如：Lexora · 于保华"></div>
        <div class="fld" style="flex:2 1 300px"><label>付款提示</label><input type="text" id="py-note" placeholder="付款时请备注订单号，确认后自动到账"></div>
        <button class="btn pri" onclick="savePay()">保存</button>
      </div>
      <div style="padding:0 16px 16px;display:flex;gap:28px;flex-wrap:wrap">
        <div class="fld"><label>微信收款码（PNG ≤2MB）</label><img class="qr" id="py-wechat" alt="微信收款码"><input type="file" accept="image/png" onchange="uploadQr('wechat',this)"></div>
        <div class="fld"><label>支付宝收款码（PNG ≤2MB）</label><img class="qr" id="py-alipay" alt="支付宝收款码"><input type="file" accept="image/png" onchange="uploadQr('alipay',this)"></div>
      </div>
    </div>
    <div class="panel"><div class="ph"><h2>邮件通道</h2><span class="muted" id="ml-status"></span></div>
      <div class="addrow" style="border:none">
        <div class="fld" style="flex:1 1 240px"><label>发送测试邮件到</label><input type="email" id="ml-to" placeholder="你的邮箱"></div>
        <button class="btn pri" onclick="mailTest()">发送</button>
        <span class="muted">验证码 / 收据 / 兑换码邮件都走这条通道；SMTP 参数在 compose 的 LEXORA_SMTP_* 里</span>
      </div>
    </div>
  </section>

  <section class="sect" id="s-feeds">
    <div class="hdr"><span class="muted">插件启动时拉取 /v1/recommended-feeds · 保存后全体用户即时生效，无需发版</span>
      <span style="margin-left:auto;display:flex;gap:8px"><a class="btn" href="/v1/recommended-feeds" target="_blank">预览 JSON</a><button class="btn pri" onclick="saveFeeds()">保存并发布</button></span></div>
    <div class="addrow">
      <div class="fld" style="flex:2 1 240px"><label>地址（RSS / B 站 UP 主主页）</label><input type="text" id="nf-url" placeholder="https://space.bilibili.com/…"></div>
      <div class="fld" style="flex:1 1 130px"><label>显示名称</label><input type="text" id="nf-name" placeholder="英语兔"></div>
      <div class="fld" style="flex:1 1 110px"><label>类型</label><select id="nf-type"><option value="bilibili">B站 UP 主</option><option value="rss">播客/RSS</option><option value="article">文章</option><option value="youtube">YouTube 频道</option></select></div>
      <div class="fld" style="flex:1 1 120px"><label>可达性</label><select id="nf-region"><option value="cn">国内直连</option><option value="global">境外（仅直连用户可见）</option></select></div>
      <div class="fld" style="flex:1 1 110px"><label>分组标签</label><input type="text" id="nf-group" placeholder="B站 · 口语"></div>
      <button class="btn pri" onclick="addFeed()">+ 添加</button>
    </div>
    <div class="panel"><table><thead><tr><th style="width:30%">名称</th><th>类型</th><th>地址</th><th>排序</th><th>启用</th><th></th></tr></thead><tbody id="fd-rows"></tbody></table></div>
    <div class="note">说明：标为「境外」的源（YouTube 等）只对能直连 YouTube 的用户展示，插件在用户本机探测，抓取也发生在用户本机网络，服务器不代理任何境外请求；改动先「保存并发布」才会生效。</div>
  </section>

  <section class="sect" id="s-library">
    <div class="hdr"><span class="muted">LibriVox / Gutenberg 等公有领域内容 · 用户在订阅中心「精选课」浏览</span>
      <span style="margin-left:auto" class="muted" id="lib-usage"></span></div>
    <div class="drop">
      <div class="mark" style="width:46px;height:46px;border-radius:12px"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#3FD68F" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 16V5M7.5 9.5L12 5l4.5 4.5M4 16.5V18a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-1.5"/></svg></div>
      <div style="flex:1 1 300px;min-width:0">
        <div style="font-size:14.5px;font-weight:600">新建合集并上传音频 / 字幕文本</div>
        <div class="muted" style="margin-top:4px">mp3 · m4a · mp4 · vtt/srt ｜ 单文件 ≤ 2GB ｜ 仅限公有领域（Public Domain / CC0），须填写来源</div></div>
      <span style="display:flex;gap:10px;flex-wrap:wrap">
        <input type="text" id="nc-title" placeholder="合集名称，如：伊索寓言精选">
        <input type="text" id="nc-source" placeholder="来源，如：LibriVox + Gutenberg" style="width:190px">
        <select id="nc-level"><option>A2</option><option>B1</option><option>B2</option><option>C1</option></select>
        <button class="btn pri" onclick="createCollection()">新建合集</button></span>
    </div>
    <div class="lib" id="lib-cards"></div>
    <div class="note">「试听」对全部用户开放；「免费可生成教程」逐合集控制——建议保留 1-2 门样例课开放免费生成作转化入口，其余 Pro 解锁。</div>
  </section>
</main>
<script>
const $=(id)=>document.getElementById(id);
const esc=(s)=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const fmt=(ts)=>new Date(ts*1000).toLocaleString('zh-CN',{hour12:false,month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit'});
const dur=(ms)=>ms>=60000?(ms/60000).toFixed(1)+' 分':ms>=1000?(ms/1000).toFixed(1)+' 秒':ms+' ms';
const mb=(b)=>b>=1024**3?(b/1024**3).toFixed(1)+' GB':(b/1048576).toFixed(0)+' MB';
const TITLES={overview:'概览',jobs:'任务监控',members:'会员用户',orders:'订单',invites:'邀请',redeem:'兑换码',pay:'收款与邮件',feeds:'推荐源配置',library:'公版内容库'};
let PRICING={};
function renderIssue(d){
  PRICING=d.pricing||{};
  const sel=$('iss-plan');
  if(sel && !sel.options.length){
    sel.innerHTML=Object.entries(PRICING).map(([k,v])=>`<option value="${k}">${v.label} ¥${v.price}（${v.months} 个月）</option>`).join('');
    sel.onchange=()=>{$('iss-price').value=PRICING[sel.value].price;};
    if(sel.value)$('iss-price').value=PRICING[sel.value].price;
  }
  const ok=!!d.signing;
  $('iss-btn').disabled=!ok;
  $('iss-hint').textContent=ok?`Pro 配额：worker 转录 ${d.quota?.proMonthlyJobs}/月 · 设备上限 ${d.quota?.proDevices} 台`:'签发密钥未挂载：compose 挂载私钥到 /keys/private.pem 后可用';
}
async function issueKey(){
  const email=$('iss-email').value.trim(), plan=$('iss-plan').value, price=$('iss-price').value;
  if(!email.includes('@')){alert('先填会员邮箱');return;}
  $('iss-btn').disabled=true;
  try{
    const r=await fetch('/admin/api/issue',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({email,plan,price})});
    const j=await r.json();
    if(!r.ok)throw new Error(j.detail||r.status);
    $('iss-out').style.display='block';
    $('iss-key').value=j.key;
    loadStats();
  }catch(e){alert('签发失败：'+e.message);}
  finally{$('iss-btn').disabled=false;}
}
function copyKey(){
  const ta=$('iss-key');ta.select();navigator.clipboard?.writeText(ta.value);
}
document.querySelectorAll('#nav button').forEach(b=>b.onclick=()=>{
  document.querySelectorAll('#nav button').forEach(x=>x.classList.toggle('on',x===b));
  document.querySelectorAll('.sect').forEach(s=>s.classList.toggle('on',s.id==='s-'+b.dataset.s));
  $('title').textContent=TITLES[b.dataset.s];
});
$('logout').onclick=async(e)=>{e.preventDefault();await fetch('/admin/logout',{method:'POST'});location.href='/admin';};

async function j(url,opt){const r=await fetch(url,opt);if(r.status===401){location.href='/admin';throw new Error('401')}if(!r.ok)throw new Error((await r.json().catch(()=>({}))).detail||'HTTP '+r.status);return r.json()}

/* ---------- 概览 / 任务 / 会员 ---------- */
async function loadStats(){
  const d=await j('/admin/api/stats');
  const up=Math.floor(d.uptime_s/3600)+'h'+Math.floor(d.uptime_s%3600/60)+'m';
  $('hostline').textContent=location.host+' · 在线';
  $('metaline').textContent=`v${d.version||d.apiVersion} · whisper ${d.whisper.model}×${d.whisper.threads}线程 · 运行 ${up}`;
  const s=d.system.now||{};
  renderIssue(d);
  const todayJobs=Object.values(d.jobs.kinds).reduce((n,k)=>n+k.today,0);
  $('ov-cards').innerHTML=[['CPU',(s.cpu??'—')+'%','负载 '+(s.load??'—')],['内存',(s.mem??'—')+'%',''],
    ['今日任务',todayJobs,'失败 '+Object.values(d.jobs.kinds).reduce((n,k)=>n+k.fail,0)],
    ['在期订阅',(d.members||{}).activePro??0,'试用中 '+((d.members||{}).activeTrial??0)+' · 账号 '+((d.members||{}).accounts??0)],
    ['累计收入','¥'+(((d.members||{}).revenueCents||0)/100).toFixed(0),'近 30 天 ¥'+(((d.members||{}).revenue30dCents||0)/100).toFixed(0)],
    ['待确认订单',(d.members||{}).claimedOrders??0,'未付款 '+(((d.members||{}).pendingOrders??0)-((d.members||{}).claimedOrders??0))],
    ['磁盘',(s.disk??'—')+'%','']]
    .map(([k,v,x])=>`<div class="card"><div class="k">${k}</div><div class="v">${v}</div><div class="s">${x}</div></div>`).join('');
  const h=d.system.history;
  if(h.length>1){const xs=h.map((p,i)=>i/(h.length-1)*960);
    const grid=[37,75,112].map(y=>`<line x1="0" y1="${y}" x2="960" y2="${y}" stroke="#1C2634"/>`).join('');
    const line=(key,c)=>`<polyline fill="none" stroke="${c}" stroke-width="2" points="${h.map((p,i)=>xs[i].toFixed(1)+','+(146-p[key]*1.42).toFixed(1)).join(' ')}"/>`;
    $('chart').innerHTML=grid+line('mem','#5DA9FF')+line('cpu','#3FD68F');}
  const kindRow=(k,v,full)=>`<tr><td>${esc(k)}</td><td>${v.today}</td><td>${v.week}</td><td class="${v.fail?'bad':''}">${v.fail}</td><td>${dur(v.avg_ms)}</td>${full?`<td>${dur(v.p50_ms)}</td>`:''}<td>${dur(v.p95_ms)}</td></tr>`;
  const kindsHtml=(full)=>Object.entries(d.jobs.kinds).map(([k,v])=>kindRow(k,v,full)).join('')||'<tr><td colspan="7" class="muted">暂无任务</td></tr>';
  $('ov-kinds').innerHTML=kindsHtml(false);$('jb-kinds').innerHTML=kindsHtml(true);
  const recRow=(e,detail)=>`<tr><td class="muted">${fmt(e.ts)}</td><td>${esc(e.kind)}</td><td>${esc(e.caller.replace('pro:',''))}</td><td>${dur(e.ms)}</td><td class="${e.ok?'ok':'bad'}">${e.ok?'成功':'失败'}</td>${detail?`<td class="muted">${esc(e.detail||'')}</td>`:''}</tr>`;
  $('ov-recent').innerHTML=d.jobs.recent.slice(0,6).map(e=>recRow(e,false)).join('')||'<tr><td colspan="5" class="muted">暂无记录</td></tr>';
  $('jb-recent').innerHTML=d.jobs.recent.map(e=>recRow(e,true)).join('')||'<tr><td colspan="6" class="muted">暂无记录</td></tr>';
  $('mb-users').innerHTML=d.licensedUsers.map(u=>`<tr><td>${esc(u.email)}</td><td>${u.today}</td><td>${u.week}</td><td class="muted">${fmt(u.last)}</td></tr>`).join('')||'<tr><td colspan="4" class="muted">尚无付费用户调用</td></tr>';
  $('ml-status').textContent=(d.members||{}).mailConfigured?'SMTP 已配置':'SMTP 未配置（验证码会打印到容器日志）';
}

/* ---------- 推荐源 ---------- */
let FEEDS=[];
const TYPE_TAG={bilibili:['b','B站 UP 主'],rss:['p','播客/RSS'],article:['p','文章']};
function renderFeeds(){
  $('fd-rows').innerHTML=FEEDS.map((f,i)=>{const[c,label]=TYPE_TAG[f.type]||['p',f.type];
    return `<tr><td>${esc(f.name)}${f.group?` <span class="muted">· ${esc(f.group)}</span>`:''}</td>
    <td><span class="tag ${c}">${label}</span></td>
    <td class="muted" style="max-width:260px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${f.region==='global'?'🌐 ':''}${esc(f.url)}</td>
    <td><button class="btn" style="padding:3px 9px" onclick="moveFeed(${i},-1)">↑</button> <button class="btn" style="padding:3px 9px" onclick="moveFeed(${i},1)">↓</button></td>
    <td><button class="tg ${f.enabled?'on':''}" aria-label="启用开关" onclick="FEEDS[${i}].enabled=!FEEDS[${i}].enabled;renderFeeds()"><i></i></button></td>
    <td><button class="btn danger" onclick="FEEDS.splice(${i},1);renderFeeds()">移除</button></td></tr>`;}).join('')
    ||'<tr><td colspan="6" class="muted">暂无推荐源，从上方添加</td></tr>';
}
function addFeed(){const url=$('nf-url').value.trim(),name=$('nf-name').value.trim();
  if(!url||!name){alert('地址和名称必填');return}
  FEEDS.push({id:'f'+Date.now().toString(36),name,url,type:$('nf-type').value,group:$('nf-group').value.trim(),region:$('nf-region').value,enabled:true});
  $('nf-url').value='';$('nf-name').value='';$('nf-group').value='';renderFeeds();}
function moveFeed(i,d){const t=i+d;if(t<0||t>=FEEDS.length)return;[FEEDS[i],FEEDS[t]]=[FEEDS[t],FEEDS[i]];renderFeeds();}
async function saveFeeds(){await j('/admin/api/feeds',{method:'PUT',headers:{'content-type':'application/json'},body:JSON.stringify({feeds:FEEDS})});alert('已发布，全体用户下次启动即生效');}
async function loadFeeds(){FEEDS=(await j('/admin/api/feeds')).feeds;renderFeeds();}

/* ---------- 公版内容库 ---------- */
async function loadLibrary(){
  const d=await j('/admin/api/library');
  $('lib-usage').textContent=`库存储 ${mb(d.usedBytes)}`;
  $('lib-cards').innerHTML=d.collections.map(c=>{
    const files=c.files.map(f=>esc(f.name)).join('、')||'尚未上传文件';
    const total=c.files.reduce((n,f)=>n+f.size,0);
    return `<div class="lcard"><div class="lrow">
      <div style="min-width:0;flex:1"><h2 style="font-size:14.5px">${esc(c.title)}</h2>
        <div class="muted" style="margin-top:3px">${esc(c.source)} · ${esc(c.level)} · ${c.files.length} 个文件 · ${mb(total)}</div></div>
      <span class="tag ${c.published?'g':'y'}">${c.published?'已发布':'草稿'}</span></div>
      <div class="muted" style="font-size:12px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${files}</div>
      <div class="lfoot">
        <span class="sw">试听<button class="tg ${c.preview?'on':''}" onclick="patchCol('${c.id}',{preview:${!c.preview}})"><i></i></button></span>
        <span class="sw">免费可生成<button class="tg ${c.freeGen?'on':''}" onclick="patchCol('${c.id}',{freeGen:${!c.freeGen}})"><i></i></button></span>
        ${c.freeGen?'<span class="tag y">样例课 · 转化入口</span>':'<span class="tag p">Pro 解锁生成</span>'}
        <span style="margin-left:auto;display:flex;gap:8px;align-items:center">
          <label class="btn" style="cursor:pointer">上传文件<input type="file" hidden multiple onchange="uploadFiles('${c.id}',this)"></label>
          <button class="btn" onclick="patchCol('${c.id}',{published:${!c.published}})">${c.published?'下架':'发布'}</button>
          <button class="btn danger" onclick="if(confirm('删除合集与全部文件？'))delCol('${c.id}')">删除</button></span></div>
      <progress id="pg-${c.id}" max="100" value="0" style="display:none"></progress></div>`;}).join('')
    ||'<div class="muted">还没有合集，先在上方新建</div>';
}
async function createCollection(){const title=$('nc-title').value.trim();if(!title){alert('合集名称必填');return}
  await j('/admin/api/library',{method:'POST',headers:{'content-type':'application/json'},
    body:JSON.stringify({title,source:$('nc-source').value.trim(),level:$('nc-level').value})});
  $('nc-title').value='';loadLibrary();}
async function patchCol(id,patch){await j('/admin/api/library/'+id,{method:'PATCH',headers:{'content-type':'application/json'},body:JSON.stringify(patch)});loadLibrary();}
async function delCol(id){await j('/admin/api/library/'+id,{method:'DELETE'});loadLibrary();}
function uploadFiles(id,input){
  const files=[...input.files];if(!files.length)return;
  const pg=$('pg-'+id);pg.style.display='block';
  const fd=new FormData();files.forEach(f=>fd.append('files',f));
  const xhr=new XMLHttpRequest();
  xhr.open('POST','/admin/api/library/'+id+'/files');
  xhr.upload.onprogress=(e)=>{if(e.lengthComputable)pg.value=e.loaded/e.total*100};
  xhr.onload=()=>{pg.style.display='none';if(xhr.status>=300)alert('上传失败：'+xhr.responseText);loadLibrary();};
  xhr.onerror=()=>{pg.style.display='none';alert('上传失败：网络错误');};
  xhr.send(fd);
}

/* ---------- 会员用户 ---------- */
const SRC={trial:'试用',paid:'付费',redeem:'兑换码',legacy:'旧 key',admin:'赠送',invite:'邀请'};
const dmy=(ms)=>ms?new Date(ms).toLocaleDateString():'—';
let CUR_ACC=null;
async function loadMembers(){
  const q=$('mb-q').value.trim();
  const d=await j('/admin/api/accounts?q='+encodeURIComponent(q));
  $('mb-count').textContent=d.accounts.length+' 个账号';
  $('mb-rows').innerHTML=d.accounts.map(a=>`<tr class="rowclick" onclick="openAccount(${a.id})"><td>${esc(a.email)}</td>
    <td><span class="tag ${a.tier==='pro'?'g':'p'}">${a.tier==='pro'?'Pro':'Free'}</span></td>
    <td>${a.permanent?'永久':dmy(a.until)}</td><td class="muted">${(a.sources||[]).map(x=>SRC[x]||x).join(' / ')||'—'}</td>
    <td>${a.devices}</td><td class="muted">${dmy(a.created_ms)}</td><td class="muted">${dmy(a.last_login_ms)}</td></tr>`).join('')||'<tr><td colspan="7" class="muted">暂无账号</td></tr>';
}
async function openAccount(id){
  const d=await j('/admin/api/accounts/'+id);CUR_ACC=id;
  $('mb-detail').classList.add('on');
  $('md-title').textContent=d.email+' · #'+d.id;
  $('md-kv').innerHTML=`<div><b>档位</b>${d.tier==='pro'?'Pro':'Free'}${d.trialOnly?'（仅试用）':''}</div><div><b>到期</b>${d.permanent?'永久':dmy(d.until)}</div><div><b>邀请码</b>${esc(d.inviteCode||'')}</div><div><b>邀请人数</b>${(d.invited||[]).length}</div><div><b>注册</b>${dmy(d.createdAt)}</div>`;
  $('md-ents').innerHTML=d.entitlements.map(e=>`<tr><td>${SRC[e.source]||e.source}</td><td>${dmy(e.start_ms)}</td><td>${e.end_ms?dmy(e.end_ms):'永久'}</td><td class="muted">${esc(e.ref||'')}</td><td>${e.revoked?'<span class="tag y">已撤销</span>':(e.end_ms&&e.end_ms<Date.now()?'<span class="tag p">已过期</span>':'<span class="tag g">有效</span>')}</td><td>${e.revoked?'':`<button class="btn danger" onclick="revokeEnt(${e.id})">撤销</button>`}</td></tr>`).join('')||'<tr><td colspan="6" class="muted">无</td></tr>';
  $('md-devs').innerHTML=d.devices.map(x=>`<tr><td class="muted">${esc(x.id)}</td><td class="muted">${dmy(x.since)}</td><td><button class="btn danger" onclick="unbind('${esc(x.id)}')">解绑</button></td></tr>`).join('')||'<tr><td colspan="3" class="muted">无</td></tr>';
  $('md-orders').innerHTML=d.orders.map(o=>`<tr><td>${o.id}</td><td>¥${(o.amount_cents/100).toFixed(2)}</td><td>${OST[o.status]||o.status}</td><td class="muted">${dmy(o.created_ms)}</td></tr>`).join('')||'<tr><td colspan="4" class="muted">无</td></tr>';
  $('mb-detail').scrollIntoView({behavior:'smooth',block:'start'});
}
async function grantUser(){
  if(!CUR_ACC)return;
  const body={days:+$('md-days').value||0,months:+$('md-months').value||0,forever:$('md-forever').checked,note:$('md-note').value.trim()};
  if(!body.forever&&!body.days&&!body.months){alert('填写天数/月数或勾选永久');return;}
  try{await j('/admin/api/accounts/'+CUR_ACC+'/grant',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(body)});openAccount(CUR_ACC);loadMembers();loadStats();}catch(e){alert(e.message)}
}
async function revokeEnt(id){if(!confirm('撤销这条权益？'))return;await j('/admin/api/accounts/'+CUR_ACC+'/revoke',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({entitlementId:id})});openAccount(CUR_ACC);}
async function unbind(dev){await j('/admin/api/accounts/'+CUR_ACC+'/devices/'+encodeURIComponent(dev),{method:'DELETE'});openAccount(CUR_ACC);}

/* ---------- 订单 ---------- */
const OST={pending:'未付款',claimed:'<span class="tag y">待确认</span>',paid:'<span class="tag g">已支付</span>',cancelled:'<span class="tag p">已取消</span>'};
let OD_STATUS='claimed';
document.querySelectorAll('#od-tabs button').forEach(b=>b.onclick=()=>{document.querySelectorAll('#od-tabs button').forEach(x=>x.classList.toggle('on',x===b));OD_STATUS=b.dataset.st;loadOrders();});
async function loadOrders(){
  const d=await j('/admin/api/orders?status='+OD_STATUS);
  $('od-rows').innerHTML=d.orders.map(o=>`<tr><td><b>${o.id}</b></td><td>${esc(o.email)}</td><td>${(PRICING[o.plan]||{}).label||o.plan} × ${o.qty}（${o.months} 月）</td><td>¥${(o.amount_cents/100).toFixed(2)}</td><td>${OST[o.status]||o.status}</td><td class="muted">${fmt(o.created_ms/1000)}</td><td class="muted">${o.claimed_ms?fmt(o.claimed_ms/1000):'—'}</td>
    <td>${o.status==='pending'||o.status==='claimed'?`<button class="btn pri" style="padding:4px 10px" onclick="confirmOrder('${o.id}')">确认收款</button> <button class="btn danger" onclick="cancelOrder('${o.id}')">取消</button>`:''}</td></tr>`).join('')||'<tr><td colspan="8" class="muted">没有订单</td></tr>';
}
async function confirmOrder(id){if(!confirm('确认已收到订单 '+id+' 的款项？权益将立即到账并发邮件。'))return;try{await j('/admin/api/orders/'+id+'/confirm',{method:'POST',headers:{'content-type':'application/json'},body:'{}'});loadOrders();loadStats();}catch(e){alert(e.message)}}
async function cancelOrder(id){if(!confirm('取消订单 '+id+'？'))return;await j('/admin/api/orders/'+id+'/cancel',{method:'POST'});loadOrders();loadStats();}
async function reconcile(){
  const d=await j('/admin/api/orders/reconcile',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({text:$('rc-text').value})});
  $('rc-hint').textContent=d.matches.length?`匹配到 ${d.matches.length} 笔`:'没有匹配的待确认订单';
  $('rc-rows').innerHTML=d.matches.map(o=>`<tr><td><b>${o.id}</b></td><td>${esc(o.email)}</td><td>¥${(o.amount_cents/100).toFixed(2)}</td><td><span class="tag ${o.match.includes('+')?'g':'y'}">${o.match}</span></td><td><button class="btn pri" style="padding:4px 10px" onclick="confirmOrder('${o.id}');setTimeout(reconcile,500)">确认收款</button></td></tr>`).join('');
}

/* ---------- 邀请 ---------- */
async function loadInvites(){
  const d=await j('/admin/api/invites');
  $('iv-hint').textContent='注册奖励每人封顶 '+d.cap+' 次 · 同设备注册不计';
  $('iv-rows').innerHTML=d.inviters.map(x=>`<tr><td>${esc(x.email)}</td><td><code>${esc(x.invite_code)}</code></td><td>${x.invited}</td><td>${x.signup_rewards} / ${d.cap}</td><td>${x.paid_rewards}</td></tr>`).join('')||'<tr><td colspan="5" class="muted">还没有邀请记录</td></tr>';
  $('iv-recent').innerHTML=d.recent.map(x=>`<tr><td>${esc(x.email)}</td><td class="muted">${fmt(x.created_ms/1000)}</td><td>${esc(x.inviter_email)}</td><td>${x.rewarded?'<span class="tag g">已发</span>':'<span class="tag p">未发</span>'}</td><td>${x.paid?'<span class="tag g">已发</span>':'<span class="tag y">待好友首付</span>'}</td></tr>`).join('')||'<tr><td colspan="5" class="muted">暂无</td></tr>';
}

/* ---------- 兑换码 ---------- */
const GRANT=(c)=>c.grant_kind==='forever'?'永久':c.grant_kind==='months'?c.grant_value+' 个月':c.grant_value+' 天';
async function createCodes(){
  const dt=(id)=>{const v=$(id).value;return v?new Date(v).getTime():null;};
  const body={count:+$('rd-count').value||1,grantKind:$('rd-kind').value,grantValue:+$('rd-value').value||0,maxUses:$('rd-max').value?+$('rd-max').value:null,validFrom:dt('rd-from'),validUntil:dt('rd-until'),campaign:$('rd-camp').value.trim(),note:$('rd-note').value.trim(),emailTo:$('rd-email').value.trim()};
  try{const d=await j('/admin/api/redeem',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(body)});
    $('rd-out').style.display='block';$('rd-codes').value=d.codes.join('\\n');if(d.emailed)alert('已生成并邮件发送给 '+body.emailTo);else if(d.mailError)alert('兑换码已生成，但邮件发送失败：'+d.mailError);loadCodes();}catch(e){alert(e.message)}
}
async function loadCodes(){
  const d=await j('/admin/api/redeem');
  $('rd-rows').innerHTML=d.codes.map(c=>{const now=Date.now();const expired=c.valid_until_ms&&c.valid_until_ms<now;const full=c.max_uses!=null&&c.uses>=c.max_uses;
    const st=!c.enabled?'<span class="tag p">已停用</span>':expired?'<span class="tag y">已过期</span>':full?'<span class="tag y">已用完</span>':'<span class="tag g">可用</span>';
    return `<tr><td><code>${c.code}</code></td><td>${GRANT(c)}</td><td class="muted">${c.valid_from_ms?dmy(c.valid_from_ms):'即时'} → ${c.valid_until_ms?dmy(c.valid_until_ms):'不限'}</td><td>${c.uses} / ${c.max_uses??'∞'}</td><td class="muted">${esc(c.campaign||'')}${c.note?' · '+esc(c.note):''}</td><td>${st}</td>
    <td><button class="btn" style="padding:3px 9px" onclick="codeUses('${c.code}')">使用记录</button> <button class="btn ${c.enabled?'danger':''}" style="padding:3px 9px" onclick="toggleCode('${c.code}',${c.enabled?0:1})">${c.enabled?'停用':'启用'}</button></td></tr>`;}).join('')||'<tr><td colspan="7" class="muted">还没有兑换码</td></tr>';
}
async function toggleCode(code,en){await j('/admin/api/redeem/'+code+'/enabled',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({enabled:!!en})});loadCodes();}
async function codeUses(code){const d=await j('/admin/api/redeem/'+code+'/uses');$('rd-uses').innerHTML=`<div class="muted" style="margin:8px 0 4px">${code} 使用记录（${d.uses.length}）</div>`+(d.uses.map(u=>`<div class="muted">${fmt(u.at_ms/1000)} · ${esc(u.email)}</div>`).join('')||'<div class="muted">尚未使用</div>');}

/* ---------- 收款与邮件 ---------- */
async function loadPay(){
  const d=await j('/admin/api/pay/config');
  $('py-payee').value=d.payee||'';$('py-note').value=d.note||'';
  for(const m of ['wechat','alipay']){const img=$('py-'+m);img.style.display=d.methods.includes(m)?'block':'none';if(d.methods.includes(m))img.src='/v1/pay/qr/'+m+'?t='+Date.now();}
}
async function savePay(){await j('/admin/api/pay/config',{method:'PUT',headers:{'content-type':'application/json'},body:JSON.stringify({payee:$('py-payee').value.trim(),note:$('py-note').value.trim()})});alert('已保存');}
async function uploadQr(m,input){const f=input.files[0];if(!f)return;const fd=new FormData();fd.append('file',f);try{await j('/admin/api/pay/qr/'+m,{method:'POST',body:fd});loadPay();}catch(e){alert(e.message)}}
async function mailTest(){const to=$('ml-to').value.trim();if(!to.includes('@')){alert('填收件邮箱');return;}try{await j('/admin/api/mail/test',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({to})});alert('已发送，请查收（含垃圾箱）');}catch(e){alert(e.message)}}

const LOADERS={members:loadMembers,orders:loadOrders,invites:loadInvites,redeem:loadCodes,pay:loadPay};
document.querySelectorAll('#nav button').forEach(b=>b.addEventListener('click',()=>{const f=LOADERS[b.dataset.s];if(f)f().catch(e=>console.error(e));}));
async function loadAll(){try{await loadStats();await loadFeeds();await loadLibrary();const on=document.querySelector('#nav button.on');const f=on&&LOADERS[on.dataset.s];if(f)await f();}catch(e){console.error(e)}}
loadAll();setInterval(()=>loadStats().catch(()=>{}),15000);
</script></body></html>"""
