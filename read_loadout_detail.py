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

TAB_JS = r'''(()=>{const tabs=Array.from(document.querySelectorAll('[class*=MuiTab-root]'));const b=tabs.find(e=>(e.textContent||'').trim().startsWith('配装'));if(!b)return 'none';if(b.getAttribute('aria-selected')!=='true')b.click();return 'ok'})()'''

DETAIL_JS = r'''(()=>{
  const box = document.querySelector('[class*=LoadoutsPanel_loadoutsPanel]');
  if (!box) return {err:'no panel'};
  const txt = box.innerText;
  const cbs = Array.from(box.querySelectorAll('input[type=checkbox]')).map(e=>({
    checked: e.checked,
    label: (e.closest('label')?.innerText || e.parentElement?.innerText || '').trim()
  }));
  return {txt: txt.slice(0,900), checkboxes: cbs};
})()'''

NAME_JS = r'''Array.from(document.querySelectorAll('[class*=LoadoutsPanel_loadoutName]')).find(e=>(e.textContent||'').trim()==='所有行动')'''

for cid in ['204048', '220326', '281016']:
    print('=== characterId=%s ===' % cid)
    cdp('navigate', url='https://www.milkywayidle.com/game?characterId=' + cid)
    time.sleep(7)
    cdp('eval', js=TAB_JS)
    time.sleep(1.5)
    # 点开「所有行动」名字进编辑页
    click = [PY,ROOT + '/click_js.py','--port',PORT,'--no-scroll','--js',NAME_JS]
    r = subprocess.run(click, env=ENV, capture_output=True, text=True)
    time.sleep(1.5)
    data = cdp('eval', js=DETAIL_JS)
    print(json.dumps(data, ensure_ascii=False, indent=1))
