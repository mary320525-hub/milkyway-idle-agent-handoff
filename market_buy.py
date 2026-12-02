#!/usr/bin/env python3
from envkit import ROOT, TMP, PY
"""Buy consumables at the lowest sell price (left-most listing) for A account."""
import argparse
import json
import re
import sys
import time
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp


def ev(client, js):
    r = client.call("Runtime.evaluate", {"expression": js, "returnByValue": True, "awaitPromise": True})
    if "exceptionDetails" in r:
        raise RuntimeError(str(r["exceptionDetails"])[:300])
    return r.get("result", {}).get("value")


def inv_count(client, name):
    js = """JSON.stringify((()=>{
      const panel=[...document.querySelectorAll('[class*=Inventory]')].find(e=>e.querySelector('[class*=totalMarketValue]'));
      if(!panel) return null;
      let found=null;
      panel.querySelectorAll('svg[role=img]').forEach(e=>{
        if(e.getAttribute('aria-label')===%s){
          const p=e.closest('[class*=Item_item__]');const c=p?p.querySelector('[class*=Item_count]'):null;
          if(c) found=Number(c.textContent.replace(/,/g,''));
        }
      });
      return found;
    })())""" % json.dumps(name)
    v = ev(client, js)
    return json.loads(v) if v else None


def open_item(client, name):
    ev(client, """(()=>{const t=[...document.querySelectorAll('[role=tab]')].find(e=>(e.innerText||'').trim()==='\\u5546\\u54c1\\u5217\\u8868');if(t&&t.getAttribute('aria-selected')!=='true')t.click();return 1})()""")
    time.sleep(0.3)
    has_grid = ev(client, """(()=>{const b=[...document.querySelectorAll('button')].find(e=>(e.innerText||'').trim()==='\\u67e5\\u770b\\u6240\\u6709\\u7269\\u54c1');return b?1:0})()""")
    if not has_grid:
        ev(client, """(()=>{const b=[...document.querySelectorAll('button')].find(e=>(e.innerText||'').trim()==='\\u5e02\\u573a');if(b)b.click();return 1})()""")
        time.sleep(0.5)
        ev(client, """(()=>{const b=[...document.querySelectorAll('button')].find(e=>(e.innerText||'').trim()==='\\u67e5\\u770b\\u6240\\u6709\\u7269\\u54c1');if(b)b.click();return 1})()""")
        time.sleep(0.3)
    ev(client, """(()=>{const t=[...document.querySelectorAll('[role=tab]')].find(e=>(e.innerText||'').trim()==='\\u6d88\\u8017\\u54c1');if(t&&t.getAttribute('aria-selected')!=='true')t.click();return 1})()""")
    time.sleep(0.4)
    js = """JSON.stringify((()=>{
      const es=[...document.querySelectorAll('svg[role=img]')].filter(e=>e.getAttribute('aria-label')===%s);
      for(const e of es){const r=e.getBoundingClientRect();if(r.width>0&&r.x>150&&r.x<1180&&r.y>60&&r.y<900){e.parentElement.id='targetItem';return {x:Math.round(r.x),y:Math.round(r.y)}}}
      return null;
    })())""" % json.dumps(name)
    pos = json.loads(ev(client, js))
    if not pos:
        b = ev(client, """(()=>{const b=[...document.querySelectorAll('button')].find(e=>(e.innerText||'').trim()==='\\u67e5\\u770b\\u6240\\u6709\\u7269\\u54c1');if(b){b.click();return 1}return 0})()""")
        if b:
            time.sleep(0.4)
            ev(client, """(()=>{const t=[...document.querySelectorAll('[role=tab]')].find(e=>(e.innerText||'').trim()==='\\u6d88\\u8017\\u54c1');if(t&&t.getAttribute('aria-selected')!=='true')t.click();return 1})()""")
            time.sleep(0.4)
            pos = json.loads(ev(client, js))
    if not pos:
        raise RuntimeError(f"item not visible: {name}")
    ev(client, """(()=>{document.getElementById('targetItem').click();return 1})()""")
    for _ in range(30):
        ready = ev(client, """(()=>{const b=[...document.querySelectorAll('button')].find(e=>(e.innerText||'').trim()==='\\u8d2d\\u4e70'&&e.offsetParent);return b?1:0})()""")
        if ready:
            break
        time.sleep(0.3)


def modal_text(client):
    return ev(client, """[...document.querySelectorAll('[class*=Modal]')].map(e=>e.innerText).filter(x=>x&&x.indexOf('\\u4ef7\\u683c')>=0).slice(-1)[0]""") or ""


def open_buy_dialog(client):
    ev(client, """(()=>{const b=[...document.querySelectorAll('button')].find(e=>(e.innerText||'').trim()==='\\u8d2d\\u4e70'&&e.offsetParent);if(!b)return 0;b.id='firstBuy';b.click();return 1})()""")
    time.sleep(0.4)


def set_best_price(client):
    ev(client, """(()=>{const b=[...document.querySelectorAll('button')].find(e=>(e.innerText||'').trim()==='\\u6700\\u4f4e');if(b)b.click();return 1})()""")
    time.sleep(0.2)
    for i in range(80):
        m = modal_text(client)
        avail = re.search(r"此价格可用:\s*([\d,KM]+)", m)
        av = avail.group(1) if avail else "?"
        if av not in ("0", "?", "None"):
            break
        ev(client, """(()=>{const b=[...document.querySelectorAll('button')].find(e=>(e.innerText||'').trim()==='+'&&e.offsetParent);if(b)b.click();return 1})()""")
        time.sleep(0.04)
    m = modal_text(client)
    price = re.search(r"最低\s*-\s*([\d,]+)", m)
    avail = re.search(r"此价格可用:\s*([\d,KM]+)", m)
    return {"price": price.group(1) if price else None, "available": avail.group(1) if avail else None}


def set_qty(client, qty):
    ev(client, """(()=>{const i=[...document.querySelectorAll('input[type=text]')].find(e=>e.offsetParent&&e.value==='1');if(!i)return 0;i.id='qtyInput';i.focus();i.select();return 1})()""")
    c = client
    c.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "a", "code": "KeyA", "modifiers": 2, "windowsVirtualKeyCode": 65})
    c.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "a", "code": "KeyA", "modifiers": 2, "windowsVirtualKeyCode": 65})
    c.call("Input.insertText", {"text": str(qty)})
    time.sleep(0.2)
    return ev(client, "document.getElementById('qtyInput').value")


def submit(client):
    pt = ev(client, """(()=>{const b=[...document.querySelectorAll('button')].find(e=>(e.innerText||'').includes('\\u53d1\\u5e03\\u8d2d\\u4e70\\u8ba2\\u5355'));if(!b)return null;const r=b.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2}})()""")
    if not pt:
        raise RuntimeError("submit button not found")
    for event in ("mousePressed", "mouseReleased"):
        client.call("Input.dispatchMouseEvent", {"type": event, "x": pt["x"], "y": pt["y"], "button": "left", "clickCount": 1})
        time.sleep(0.1)
    time.sleep(0.8)
    return pt


def close_modal(client):
    ev(client, """(()=>{const e=document.querySelector('svg[aria-label="Close"]');if(e)e.parentElement.click();return 1})()""")
    time.sleep(0.2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--qty", type=int, required=True)
    ap.add_argument("--port", type=int, default=9222)
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    page = cdp.pick_page(args.port)
    client = cdp.CDP(page["webSocketDebuggerUrl"])
    try:
        before = inv_count(client, args.name)
        open_item(client, args.name)
        if args.dry:
            print(json.dumps({"name": args.name, "inv_before": before, "detail": modal_text(client)[:200]}, ensure_ascii=False, indent=2))
            return
        open_buy_dialog(client)
        price = set_best_price(client)
        qty_set = set_qty(client, args.qty)
        submit(client)
        close_modal(client)
        after = inv_count(client, args.name)
        print(json.dumps({"name": args.name, "inv_before": before, "price": price, "qty_set": qty_set, "inv_after": after}, ensure_ascii=False, indent=2))
    finally:
        client.close()


if __name__ == "__main__":
    main()
