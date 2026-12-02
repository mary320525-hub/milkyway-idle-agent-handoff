from envkit import ROOT, TMP, PY
import sys, json, subprocess, os, time

CDP = ROOT + '/cdp.py'
ENV = dict(os.environ, TMPDIR=TMP, TEMP=TMP,
           TMP=TMP, PYTHONDONTWRITEBYTECODE='1')
PORT = '9222'

def cdp(action, js=None):
    cmd = [PY, CDP, '--port', PORT, '--action', action]
    if js: cmd += ['--js', js]
    r = subprocess.run(cmd, env=ENV, capture_output=True, text=True)
    try: return json.loads(r.stdout)
    except Exception: return r.stdout.strip()

# 打开库存 tab
cdp('eval', js=r'''(()=>{const b=Array.from(document.querySelectorAll('[class*=MuiTab-root]')).find(e=>(e.textContent||'').trim()==='库存');if(b)b.click();return 'ok'})()''')
time.sleep(2)

READ = r'''(()=>{
  const items = Array.from(document.querySelectorAll('[class*=Item_item__]')).map(e=>({
    name: e.querySelector('svg[aria-label]')?.getAttribute('aria-label') || '',
    cnt: e.querySelector('[class*=Item_count]')?.innerText || ''
  })).filter(x=>x.name);
  const keys = ['豆','李子','蓝莓','奶','咖啡','桃','火龙果','莓'];
  const hit = items.filter(x=>keys.some(k=>x.name.includes(k)));
  return {total: items.length, hit: hit};
})()'''
print(json.dumps(cdp('eval', js=READ), ensure_ascii=False, indent=1))
