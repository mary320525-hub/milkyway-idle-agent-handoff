#!/usr/bin/env python3
from envkit import ROOT, TMP, PY
"""Probe the market sell dialog structure for one item."""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp
import market_buy as mb
import restock_v2 as rv

PORT = 9222
CATEGORY = {"resource": "资源", "consumable": "消耗品", "ability": "技能书", "loot": "迷宫", "key": "地下城钥匙"}


def market_tab(c, label):
    return mb.ev(
        c,
        "(()=>{const t=[...document.querySelectorAll('[role=tab]')].find(e=>(e.innerText||'').trim()===%s&&e.offsetParent);if(!t)return 0;if(t.getAttribute('aria-selected')!=='true')t.click();return 1})()"
        % json.dumps(label),
    )


def icon_point(c, name):
    js = (
        "(()=>{const es=[...document.querySelectorAll('svg[role=img]')]"
        ".filter(e=>e.getAttribute('aria-label')===%s"
        "&&e.getBoundingClientRect().width>0"
        "&&e.getBoundingClientRect().x>150&&e.getBoundingClientRect().x<1180"
        "&&e.getBoundingClientRect().y>250&&e.getBoundingClientRect().y<520);"
        "es.sort((a,b)=>Math.abs(a.getBoundingClientRect().x-470)-Math.abs(b.getBoundingClientRect().x-470));"
        "return es[0]||null})()" % json.dumps(name)
    )
    return mb.ev(c, "(()=>{const e=" + js + ";if(!e)return null;const r=e.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2}})()")


def ensure_list(c):
    has = mb.ev(c, "[...document.querySelectorAll('[role=tab]')].some(e=>(e.innerText||'').trim()==='商品列表'&&e.offsetParent)?1:0")
    if not has:
        try:
            rv.click_sel(c, "[...document.querySelectorAll('span')].find(e=>(e.textContent||'').trim()==='市场'&&String(e.className).includes('NavigationBar_label'))?.closest('div')")
        except RuntimeError:
            pass
        time.sleep(1.5)
    market_tab(c, "商品列表")
    time.sleep(0.6)


def open_item(c, name, category):
    ensure_list(c)
    market_tab(c, category)
    time.sleep(1.0)
    pt = icon_point(c, name)
    if not pt:
        raise RuntimeError("icon not visible: " + name)
    rv.click_real(c, pt["x"], pt["y"])
    time.sleep(1.2)
    return mb.ev(c, "document.body.innerText.slice(-500)")


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "地狱精华"
    cat = sys.argv[2] if len(sys.argv) > 2 else "资源"
    page = cdp.pick_page(PORT)
    c = cdp.CDP(page["webSocketDebuggerUrl"])
    print("open:", open_item(c, name, cat)[:300])
    print("---- buttons ----")
    print(
        mb.ev(
            c,
            "JSON.stringify([...document.querySelectorAll('button,[role=tab],input')]"
            ".filter(e=>e.offsetParent&&((e.innerText||'').trim()||e.value))"
            ".map(e=>({t:(e.innerText||e.value||'').trim().slice(0,12),x:Math.round(e.getBoundingClientRect().x),y:Math.round(e.getBoundingClientRect().y)})))",
        )
    )
    print("---- modal text ----")
    print(mb.modal_text(c)[:600])
    c.close()
