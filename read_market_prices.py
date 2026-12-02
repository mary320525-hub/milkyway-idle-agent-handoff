from envkit import ROOT, TMP, PY
import sys, json, subprocess, os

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

# 探测 localStorage 里 MWITools 市场缓存的结构
PROBE = r'''(()=>{
  const out = {};
  for (let i=0;i<localStorage.length;i++){
    const k = localStorage.key(i);
    if (/mwi|market|price/i.test(k)) {
      const v = localStorage.getItem(k)||'';
      out[k] = {len: v.length, head: v.slice(0,300)};
    }
  }
  return out;
})()'''

for port, label in [(9222,'gsgsyr'),(9223,'93mk')]:
    print('=== %s ===' % label)
    print(json.dumps(run(port,'eval',js=PROBE), ensure_ascii=False, indent=1)[:1500])
