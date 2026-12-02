from envkit import ROOT, TMP, PY
import sys, json, subprocess, os, time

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

# 按 mwitools 分类读取：每个 category grid 的标题 + 其下所有 Item
GROUPS_JS = r'''(()=>{
  const grids = [...document.querySelectorAll('[data-mwitools-inventory-category="true"]')];
  const out = {};
  for (const g of grids) {
    const label = g.querySelector('.mwi-inventory-category-heading span')?.textContent.trim();
    if (!label) continue;
    const items = [...g.querySelectorAll('[class*=Item_item__]')].map(e=>({
      n: e.querySelector('svg[aria-label]')?.getAttribute('aria-label')||'',
      c: e.querySelector('[class*=Item_count]')?.innerText||''
    })).filter(x=>x.n && x.c);
    out[label] = items;
  }
  return out;
})()'''

for port, cid, label in [(9222,'195061','gsgsyr'),(9223,'450326','93mk')]:
    print('=== %s ===' % label)
    g = run(port,'eval',js=GROUPS_JS)
    if isinstance(g, dict):
        for cat in ['战利品','地下城钥匙','技能书','资源']:
            items = g.get(cat, [])
            print('--- %s (%d) ---' % (cat, len(items)))
            print(json.dumps(items, ensure_ascii=False))
    else:
        print('ERR', g)
