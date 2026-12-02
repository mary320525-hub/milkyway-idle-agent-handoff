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

CONSUM_JS = r'''(()=>{
  const b=[...document.querySelectorAll('button')].find(x=>x.textContent.trim()==='关闭'&&x.closest('[class*=OfflineProgressModal]'));
  if(b)b.click();
  return Array.from(document.querySelectorAll('[class*=CombatConsumable_combatConsumable]')).map(e=>({
    n:e.querySelector('svg[aria-label]')?.getAttribute('aria-label')||'',
    c:e.querySelector('[class*=Item_count]')?.innerText||''
  }));
})()'''

# hstn 原料：高级咖啡豆、中级豆、蓝莓、李子、深紫奶
MAT_JS = r'''(()=>{
  const tab=[...document.querySelectorAll('[class*=MuiTab-root]')].find(e=>(e.innerText||'').trim()==='库存');
  if(tab&&tab.getAttribute('aria-selected')!=='true')tab.click();
  const names=['高级咖啡豆','中级咖啡豆','特级咖啡豆','火山咖啡豆','蓝莓','李子','深紫牛奶','经验咖啡','防御咖啡','效率茶','工匠茶','美食茶'];
  const items=[...document.querySelectorAll('[class*=Item_item__]')].map(e=>({
    n:e.querySelector('svg[aria-label]')?.getAttribute('aria-label')||'',
    c:e.querySelector('[class*=Item_count]')?.innerText||''
  })).filter(x=>x.n);
  const out={};
  for(const nm of names){const hit=items.find(x=>x.n===nm);if(hit)out[nm]=hit.c;}
  return out;
})()'''

# 标准号
for port,cid,label in [(9222,'195061','gsgsyr'),(9223,'450326','93mk')]:
    run(port,'navigate',url='https://www.milkywayidle.com/game?characterId='+cid)
    time.sleep(6)
    print(label, json.dumps(run(port,'eval',js=CONSUM_JS), ensure_ascii=False))

# hstn 原料
print('=== hstn 原料 ===')
run(9222,'navigate',url='https://www.milkywayidle.com/game?characterId=220326')
time.sleep(6)
run(9222,'eval',js=r'''(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.textContent.trim()==='关闭'&&x.closest('[class*=OfflineProgressModal]'));if(b)b.click();return 1})()''')
time.sleep(0.5)
print(json.dumps(run(9222,'eval',js=MAT_JS), ensure_ascii=False))
