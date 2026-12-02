from envkit import ROOT, TMP, PY
"""Capture the 出警 (patrol) panel for one ironman character: ironbull_alert.py <cid>"""
import sys, base64, time, builtins
sys.path.insert(0, ROOT)
from ironbull_restock import open
cid = sys.argv[1]
b = open(cid)
try:
    js = """[...document.querySelectorAll('[class*=MuiTab-root]')].find(e=>e.offsetParent&&(e.innerText||'').trim()==='出警')"""
    print('tab', b.eval("!!(%s)" % js))
    if b.eval("!!(%s)" % js):
        b.click(js); time.sleep(1.5)
    print('popup', b.eval("""(()=>{const x=[...document.querySelectorAll('button')].find(e=>e.offsetParent&&e.textContent.trim()==='关闭'&&e.closest('[class*=OfflineProgressModal]'));if(x)x.click();return !!x})()"""))
    time.sleep(0.5)
    out = ROOT + "/alert_%s.png" % cid
    r = b.client.call("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False})
    builtins.open(out, "wb").write(base64.b64decode(r['data']))
    print('shot', out)
finally:
    b.close()
