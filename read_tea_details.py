from envkit import ROOT, TMP, PY
import sys, json, subprocess, os, time

CDP = ROOT + '/cdp.py'
CLICK = ROOT + '/click_js.py'
ENV = dict(os.environ, TMPDIR=TMP, TEMP=TMP,
           TMP=TMP, PYTHONDONTWRITEBYTECODE='1')
PORT = '9222'

def cdp(action, js=None):
    cmd = [PY, CDP, '--port', PORT, '--action', action]
    if js: cmd += ['--js', js]
    r = subprocess.run(cmd, env=ENV, capture_output=True, text=True)
    try: return json.loads(r.stdout)
    except Exception: return r.stdout.strip()

def click_js(js):
    cmd = [PY,CLICK,'--port',PORT,'--no-scroll','--js',js]
    r = subprocess.run(cmd, env=ENV, capture_output=True, text=True)
    return r.stdout.strip()

TEAS = ['效率茶','工匠茶','美食茶','采集茶','经验茶','加工茶','催化茶','福气茶',
        '烹饪茶','挤奶茶','强化茶','制作茶','伐木茶','超级冲泡茶','超级制作茶']

for name in TEAS:
    js = f'''Array.from(document.querySelectorAll('[class*=Item_item__]')).find(x=>(x.querySelector('svg[aria-label]')?.getAttribute('aria-label')||'')==='{name}')'''
    click_js(js)
    time.sleep(0.6)
    tail_js = '''(()=>{const t=document.body.innerText;const i=t.lastIndexOf('数量:');return i>=0?t.slice(i-30,i+260).replace(/\\n/g,' | '):t.slice(-260)})()'''
    detail = cdp('eval', js=tail_js)
    print(name, '=>', detail if isinstance(detail,str) else json.dumps(detail,ensure_ascii=False))
