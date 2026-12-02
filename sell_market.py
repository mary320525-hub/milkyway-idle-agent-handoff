#!/usr/bin/env python3
from envkit import ROOT, TMP, PY
"""Sell inventory items on the market: hit the top buy order, then list the rest."""
import argparse
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp
import market_buy as mb
import restock_v2 as rv

PORT = 9222

SEARCH_INPUT = "(()=>[...document.querySelectorAll('input')].find(e=>e.offsetParent&&e.placeholder==='物品搜索'&&e.getBoundingClientRect().x<600))()"


def click_real(c, x, y):
    for t in ("mousePressed", "mouseReleased"):
        c.call("Input.dispatchMouseEvent", {"type": t, "x": x, "y": y, "button": "left", "clickCount": 1})
        time.sleep(0.06)


def pt_of(c, finder):
    return mb.ev(c, "(()=>{const e=" + finder + ";if(!e)return null;const r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()")


def find_btn(text, exact=True):
    if exact:
        return "[...document.querySelectorAll('button')].find(e=>(e.innerText||'').trim()===%s&&e.offsetParent)" % json.dumps(text)
    return "[...document.querySelectorAll('button')].find(e=>(e.innerText||'').includes(%s)&&e.offsetParent)" % json.dumps(text)


def click_btn(c, text, exact=True):
    p = pt_of(c, find_btn(text, exact))
    if not p:
        return False
    click_real(c, p["x"], p["y"])
    return True


def set_search(c, text):
    p = pt_of(c, SEARCH_INPUT)
    if not p:
        raise RuntimeError("search input missing")
    click_real(c, p["x"], p["y"])
    time.sleep(0.2)
    ok = mb.ev(
        c,
        """(()=>{const i=[...document.querySelectorAll('input')].find(e=>e.offsetParent&&e.placeholder==='物品搜索'&&e.getBoundingClientRect().x<600);if(!i)return 0;
const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
s.call(i,%s);
i.dispatchEvent(new Event('input',{bubbles:true}));
i.dispatchEvent(new Event('change',{bubbles:true}));
return i.value})()""" % json.dumps(text),
    )
    time.sleep(1.0)
    if ok != text:
        # fallback: real keyboard
        c.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "a", "code": "KeyA", "modifiers": 2, "windowsVirtualKeyCode": 65})
        c.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "a", "code": "KeyA", "modifiers": 2, "windowsVirtualKeyCode": 65})
        c.call("Input.insertText", {"text": text})
        time.sleep(1.0)
    return ok


def icon_pt(c, name):
    js = (
        "(()=>{const es=[...document.querySelectorAll('svg[role=img]')]"
        ".filter(e=>e.getAttribute('aria-label')===%s&&e.getBoundingClientRect().width>0"
        "&&e.getBoundingClientRect().x<620&&e.getBoundingClientRect().y>200);"
        "return es[0]||null})()" % json.dumps(name)
    )
    return mb.ev(c, "(()=>{const e=" + js + ";if(!e)return null;const r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()")


def close_dialog(c):
    p = pt_of(c, "[...document.querySelectorAll('button')].find(e=>(e.innerText||'').trim()==='取消'&&e.offsetParent)")
    if p:
        click_real(c, p["x"], p["y"])
        time.sleep(0.4)


def sell_one(c, name, mode="list"):
    """mode=list: create a sell order (wait for buyer). mode=hit: take top buy order now."""
    set_search(c, name)
    ip = icon_pt(c, name)
    if not ip:
        return {"item": name, "skip": "no icon"}
    click_real(c, ip["x"], ip["y"])
    time.sleep(1.2)

    if mode == "hit":
        sp = pt_of(c, "[...document.querySelectorAll('button')].find(e=>(e.innerText||'').trim()==='出售'&&e.offsetParent&&!e.disabled)")
        if not sp:
            return {"item": name, "skip": "no buy order"}
        click_real(c, sp["x"], sp["y"])
        time.sleep(1.1)
        click_btn(c, "最多")
        time.sleep(0.5)
        qty = mb.ev(c, "(()=>{const i=[...document.querySelectorAll('input')].filter(e=>e.offsetParent&&e.getBoundingClientRect().x>600&&e.getBoundingClientRect().x<900);return i.length?i[0].value:null})()")
        click_btn(c, "发布出售挂牌", exact=False)
        time.sleep(1.5)
        note = mb.ev(c, "document.body.innerText.slice(-160)") or ""
        close_dialog(c)
        return {"item": name, "mode": "hit", "qty": qty, "ok": "出售了" in note}

    np_ = pt_of(c, "[...document.querySelectorAll('button')].find(e=>(e.innerText||'').includes('新出售挂牌')&&e.offsetParent&&!e.disabled)")
    if not np_:
        return {"item": name, "skip": "listing disabled"}
    click_real(c, np_["x"], np_["y"])
    time.sleep(1.2)
    txt = mb.modal_text(c)
    if "发布出售挂牌" not in (txt or ""):
        return {"item": name, "skip": "no listing dialog"}
    click_btn(c, "最多")
    time.sleep(0.6)
    txt = mb.modal_text(c)
    price = re.search(r"最低\s*-?\s*\n?\s*([\d,]+)", txt or "")
    qty = mb.ev(c, "(()=>{const i=[...document.querySelectorAll('input')].filter(e=>e.offsetParent&&e.getBoundingClientRect().x>600&&e.getBoundingClientRect().x<900);return i.length?i[0].value:null})()")
    if not qty or qty == "0":
        close_dialog(c)
        return {"item": name, "skip": "qty 0"}
    click_btn(c, "发布出售挂牌", exact=False)
    time.sleep(1.6)
    note = mb.ev(c, "document.body.innerText.slice(-200)") or ""
    ok = "出售挂牌" in note or "已挂牌" in note
    close_dialog(c)
    return {"item": name, "mode": "list", "qty": qty, "price": price.group(1) if price else None, "ok": ok}


def ensure_market(c):
    has = mb.ev(c, "[...document.querySelectorAll('[role=tab]')].some(e=>(e.innerText||'').trim()==='商品列表'&&e.offsetParent)?1:0")
    if not has:
        try:
            rv.click_sel(c, "[...document.querySelectorAll('span')].find(e=>(e.textContent||'').trim()==='市场'&&String(e.className).includes('NavigationBar_label'))?.closest('div')")
        except RuntimeError:
            pass
        time.sleep(1.8)
    mb.ev(c, "(()=>{const t=[...document.querySelectorAll('[role=tab]')].find(e=>(e.innerText||'').trim()==='商品列表'&&e.offsetParent);if(t&&t.getAttribute('aria-selected')!=='true')t.click();return 1})()")
    time.sleep(0.6)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", required=True)
    ap.add_argument("--mode", default="list", choices=["list", "hit"])
    args = ap.parse_args()
    names = [x.strip() for x in args.items.split(",") if x.strip()]
    page = cdp.pick_page(PORT)
    c = cdp.CDP(page["webSocketDebuggerUrl"], timeout=45)
    ensure_market(c)
    results = []
    for n in names:
        try:
            r = sell_one(c, n, args.mode)
        except Exception as exc:
            r = {"item": n, "error": str(exc)[:80]}
        print(json.dumps(r, ensure_ascii=False), flush=True)
        results.append(r)
        time.sleep(0.4)
    c.close()
    ok = [r for r in results if r.get("ok")]
    print("DONE", len(ok), "/", len(results))


if __name__ == "__main__":
    main()
