from envkit import ROOT, TMP, PY
import sys, json, subprocess, os, time

CDP = ROOT + '/cdp.py'
ENV = dict(os.environ, TMPDIR=TMP, TEMP=TMP,
           TMP=TMP, PYTHONDONTWRITEBYTECODE='1')
PORT = '9222'

def cdp(action, js=None, url=None):
    cmd = [PY, CDP, '--port', PORT, '--action', action]
    if js: cmd += ['--js', js]
    if url: cmd += ['--url', url]
    r = subprocess.run(cmd, env=ENV, capture_output=True, text=True)
    try: return json.loads(r.stdout)
    except Exception: return r.stdout.strip()

# 打开配装 tab + 读取面板文本（含每个配装里的装备）
OPEN_JS = r'''(()=>{const tabs=Array.from(document.querySelectorAll('[class*=MuiTab-root]'));const b=tabs.find(e=>(e.textContent||'').trim().startsWith('配装'));if(!b)return 'none';if(b.getAttribute('aria-selected')!=='true')b.click();return 'ok'})()'''

READ_JS = r'''(()=>{
  const box = document.querySelector('[class*=LoadoutsPanel_loadoutsPanel]');
  if (!box) return {err:'no panel'};
  const txt = box.innerText;
  const slots = Array.from(box.querySelectorAll('[class*=characterLoadout]')).map(e => ({
    id: e.getAttribute('data-loadout-id'),
    txt: (e.innerText||'').replace(/\n/g,'|').slice(0,200)
  }));
  const selects = Array.from(box.querySelectorAll('[role=combobox]')).map(e=>(e.innerText||'').trim());
  const t = document.body.innerText;
  const active = (t.match(/配装: ([^\n]+)/)||[])[1] || null;
  const combatScore = (t.match(/战斗着装评分:\s*([\d.]+)/)||[])[1];
  const lifeScore = (t.match(/生活着装评分:\s*([\d.]+)/)||[])[1];
  return {txt: txt.slice(0,1200), slots, selects, active, combatScore, lifeScore};
})()'''

for cid in ['204048', '220326', '281016']:
    print('=== characterId=%s ===' % cid)
    cdp('navigate', url='https://www.milkywayidle.com/game?characterId=' + cid)
    time.sleep(7)
    cdp('eval', js=OPEN_JS)
    time.sleep(2)
    data = cdp('eval', js=READ_JS)
    print(json.dumps(data, ensure_ascii=False, indent=1))
