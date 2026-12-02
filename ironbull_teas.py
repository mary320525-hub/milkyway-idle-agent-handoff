from envkit import ROOT, TMP, PY
"""Read tea stock for one ironman character. usage: ironbull_teas.py <cid>"""
import sys, json, time
sys.path.insert(0, ROOT)
from ironbull_restock import open
from ironbull_read import INV_JS
cid = sys.argv[1]
b = open(cid)
try:
    inv_js = """[...document.querySelectorAll('[class*=MuiTab-root]')].find(e=>e.offsetParent&&(e.innerText||'').trim()==='库存')"""
    if b.eval("!!(%s)" % inv_js):
        b.click(inv_js); time.sleep(1.5)
    inv = b.eval(INV_JS) or []
    print(time.strftime("%H:%M:%S"), cid, json.dumps({x["n"]: x["c"] for x in inv if x["n"].endswith("茶")}, ensure_ascii=False))
finally:
    b.close()
