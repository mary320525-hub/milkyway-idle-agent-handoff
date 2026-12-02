from envkit import ROOT, TMP, PY
import sys, json, subprocess, os, re

CDP = ROOT + '/cdp.py'

def env(port):
    return dict(os.environ, TMPDIR=TMP, TEMP=TMP,
                TMP=TMP, PYTHONDONTWRITEBYTECODE='1')

def run(port, action, js=None, url=None):
    cmd = [PY,CDP,'--port',str(port),'--action',action]
    if js: cmd += ['--js', js]
    if url: cmd += ['--url', url]
    r = subprocess.run(cmd, env=env(port), capture_output=True, text=True)
    try: return json.loads(r.stdout)
    except Exception: return r.stdout.strip()

# 在页面内：itemNames 字典 + MWITools marketData(/items/xxx -> bid) + 库存可卖物品 -> 估值
VAL_JS = r'''(()=>{
  // 中文名 -> 英文 id
  const loc = JSON.parse(localStorage.getItem(Object.keys(localStorage).find(k=>k.includes('game_locale'))));
  const names = loc.resources.itemNames || {};
  const zh2en = {};
  for (const [en,zh] of Object.entries(names)) zh2en[zh] = en.replace('/items/','');

  // 市场 bid (收购价) by english id
  const md = JSON.parse(localStorage.getItem('MWITools_marketAPI_json')||'{}').marketData || {};
  const bidByEn = {};
  for (const [path, tiers] of Object.entries(md)) {
    const en = path.replace('/items/','');
    const t0 = tiers['0'] || tiers[Object.keys(tiers)[0]];
    if (t0 && typeof t0.b === 'number' && t0.b > 0) bidByEn[en] = t0.b;
  }

  // 库存按分类
  const grids = [...document.querySelectorAll('[data-mwitools-inventory-category="true"]')];
  const cats = {};
  for (const g of grids) {
    const label = g.querySelector('.mwi-inventory-category-heading span')?.textContent.trim();
    if (!label) continue;
    cats[label] = [...g.querySelectorAll('[class*=Item_item__]')].map(e=>({
      n: e.querySelector('svg[aria-label]')?.getAttribute('aria-label')||'',
      c: e.querySelector('[class*=Item_count]')?.innerText||''
    })).filter(x=>x.n && x.c);
  }

  const SELL_CATS = ['战利品','地下城钥匙','技能书','资源'];
  const out = [];
  for (const cat of SELL_CATS) {
    for (const it of (cats[cat]||[])) {
      if (it.n === '小紫牛的礼物') continue;  // 用户自己领，绝不碰
      const en = zh2en[it.n];
      const bid = en ? bidByEn[en] : null;
      const qty = parseInt((it.c||'').replace(/,/g,'')) || 0;
      const val = bid ? bid*qty : null;
      out.push({n:it.n, cat, qty, en:en||null, bid:bid, val:val});
    }
  }
  return {unknown: out.filter(x=>x.bid===null), valued: out.filter(x=>x.bid!==null).sort((a,b)=>b.val-a.val)};
})()'''

for port, label in [(9222,'gsgsyr'),(9223,'93mk')]:
    print('=== %s ===' % label)
    data = run(port,'eval',js=VAL_JS)
    if isinstance(data, dict):
        print('--- TOP by value (name | qty | bid | total) ---')
        for x in data['valued'][:30]:
            print('%-12s | %8d | %12s | %s' % (x['n'], x['qty'], format(x['bid'],','), format(x['val'],',')))
        print('--- unknown price (%d) ---' % len(data['unknown']))
        print(', '.join(x['n'] for x in data['unknown']))
    else:
        print('ERR', data)
