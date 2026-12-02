from envkit import ROOT, TMP, PY
import sys, json, subprocess, os, time, re
PY = 'py'
CDP = ROOT + '/cdp.py'
ENV = dict(os.environ, TMPDIR=TMP, TEMP=TMP, TMP=TMP, PYTHONDONTWRITEBYTECODE='1')
JS = '''(()=>{const n=Array.from(document.querySelectorAll("*")).find(e=>e.children.length===0&&(e.textContent||"").trim().startsWith("剩余时间:"));if(!n)return "none";let p=n;for(let i=0;i<3;i++)p=p.parentElement;return Array.from(p.parentElement.children).map(c=>c.innerText.replace(/\\n/g,"|").slice(0,400));})()'''
def read():
    r = subprocess.run([PY,'-3.12',CDP,'--port','9222','--action','eval','--js',JS], env=ENV, capture_output=True, text=True)
    try: return json.loads(r.stdout)
    except: return None
def parse(blobs):
    txt = ' '.join(blobs)
    out = {}
    for who in ['wstn','hstn','ystn']:
        i = txt.find(who+'|')
        seg = txt[i:i+180]
        toks = seg.split('|')
        items = []
        for j in range(1,len(toks)-1,2):
            num = toks[j]; nm = toks[j+1]
            if re.match(r'^[\d.]+K?$', num): items.append((nm, num))
            else: break
        out[who] = dict(items)
    return out
a = read(); print('T0 raw:', json.dumps(a,ensure_ascii=False)); pa=parse(a); print('T0 parsed:', json.dumps(pa,ensure_ascii=False))
t0=time.time(); time.sleep(180); dt=(time.time()-t0)/60
b = read(); print('T1 raw:', json.dumps(b,ensure_ascii=False)); pb=parse(b); print('T1 parsed:', json.dumps(pb,ensure_ascii=False)); print('DT_MIN', round(dt,2))
print('\n=== 消耗速率（按名字配对）===')
for who in ['wstn','hstn','ystn']:
    print('--',who)
    for nm, v0 in pa.get(who,{}).items():
        if nm in pb.get(who,{}):
            def num(s): return float(s[:-1])*1000 if s.endswith('K') else float(s)
            d=(num(v0)-num(pb[who][nm]))/dt
            print(f'{nm}: {v0} -> {pb[who][nm]}  {d:.2f}/分  {d*1440:.0f}/天')
