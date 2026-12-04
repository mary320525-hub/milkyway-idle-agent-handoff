#!/usr/bin/env python3
"""在市场买消耗品（搜索过滤 + 真实鼠标点击）。

用法: python market_buy2.py --port 9222 --name 幸运咖啡 --qty 4800
前提: 市场面板已打开、商品列表可见；脚本会自己搜索物品、点图标、点购买、设最低价+数量、提交。
"""
import argparse
import json
import re
import sys
import time

import cdp


def ev(c, js):
    r = c.call("Runtime.evaluate", {"expression": js, "returnByValue": True, "awaitPromise": True})
    if "exceptionDetails" in r:
        raise RuntimeError(str(r["exceptionDetails"])[:250])
    return r.get("result", {}).get("value")


def click_real(c, x, y):
    for t in ("mouseMoved", "mousePressed", "mouseReleased"):
        c.call("Input.dispatchMouseEvent", {"type": t, "x": x, "y": y,
               "button": "none" if t == "mouseMoved" else "left",
               "buttons": 0 if t in ("mouseMoved", "mouseReleased") else 1,
               "clickCount": 1})
        time.sleep(0.08)


def pt(c, finder):
    return ev(c, "(()=>{const e=" + finder + ";if(!e)return null;const r=e.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2}})()")


def ensure_market(c):
    """确保市场面板真正打开：左侧要有搜索框或「查看所有物品」按钮。

    注意「商品列表」tab 在 DOM 里常驻，即使面板没打开也能查到，不能作为判据。
    """
    check = """(()=>{const left=[...document.querySelectorAll('input')].find(e=>e.placeholder==='物品搜索'&&getComputedStyle(e).visibility==='visible'&&e.getBoundingClientRect().x<600&&e.getBoundingClientRect().width>0);const grid=[...document.querySelectorAll('button')].find(e=>(e.innerText||'').trim()==='查看所有物品'&&getComputedStyle(e).visibility==='visible');return (left||grid)?1:0})()"""
    if ev(c, check):
        return
    for _ in range(5):
        p = pt(c, "[...document.querySelectorAll('span')].find(e=>e.textContent.trim()==='市场'&&String(e.className).includes('NavigationBar_label'))?.closest('div')")
        if p:
            click_real(c, p["x"], p["y"])
            time.sleep(1.0)
        if ev(c, check):
            return
    raise RuntimeError("市场面板打不开（左侧无搜索框/查看所有物品）")


def search(c, name):
    """用搜索框过滤，让目标物品挂单进入视口。"""
    ensure_market(c)
    inp = "[...document.querySelectorAll('input')].find(e=>getComputedStyle(e).visibility==='visible'&&e.placeholder==='物品搜索'&&e.getBoundingClientRect().x<600&&e.getBoundingClientRect().width>0)"
    p = pt(c, inp)
    if not p:
        # 搜索框没显示：点「查看所有物品」把它调出来
        g = pt(c, "[...document.querySelectorAll('button')].find(e=>(e.innerText||'').trim()==='查看所有物品'&&getComputedStyle(e).visibility==='visible')")
        if g:
            click_real(c, g["x"], g["y"])
            time.sleep(0.8)
        # 切到「消耗品」分类（市场主视图默认不是消耗品）
        tab = pt(c, "[...document.querySelectorAll('[role=tab]')].find(e=>(e.innerText||'').trim()==='消耗品'&&getComputedStyle(e).visibility==='visible')")
        if tab:
            click_real(c, tab["x"], tab["y"])
            time.sleep(0.6)
        p = pt(c, inp)
    if not p:
        raise RuntimeError("搜索框不存在")
    click_real(c, p["x"], p["y"])
    time.sleep(0.2)
    ev(c, """(()=>{const i=%s;const s=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set;s.call(i,%s);i.dispatchEvent(new Event('input',{bubbles:true}));i.dispatchEvent(new Event('change',{bubbles:true}));return 1})()""" % (inp, json.dumps(name)))
    time.sleep(1.2)


def open_item(c, name):
    """搜索后若显示物品浏览器（单个图标），先点图标进入挂单列表；然后等「购买」按钮。"""
    has_buy = "(()=>{const b=[...document.querySelectorAll('button')].find(e=>(e.innerText||'').trim()==='购买'&&getComputedStyle(e).visibility==='visible'&&e.getBoundingClientRect().y>60&&e.getBoundingClientRect().y<760);return b?1:0})()"
    if not ev(c, has_buy):
        # 物品浏览器视图：点目标的可见图标进入挂单列表
        icon = """[...document.querySelectorAll('svg[role=img]')].find(e=>{const r=e.getBoundingClientRect();return e.getAttribute('aria-label')===%s&&getComputedStyle(e).visibility==='visible'&&r.width>0&&r.x>150&&r.x<600&&r.y>60&&r.y<760})""" % json.dumps(name)
        p = pt(c, icon)
        if p:
            click_real(c, p["x"], p["y"])
            time.sleep(0.8)
    for _ in range(20):
        if ev(c, has_buy):
            return True
        time.sleep(0.3)
    raise RuntimeError("商品列表无购买按钮: " + name)


def modal_text(c):
    # 买对话框可能不带 Modal class，用包含「发布购买订单」文本的元素兜底
    return ev(c, """(()=>{let t=[...document.querySelectorAll('[class*=Modal]')].map(e=>e.innerText).filter(x=>x&&x.indexOf('价格')>=0).slice(-1)[0];if(t)return t;const b=[...document.querySelectorAll('button')].find(e=>(e.innerText||'').includes('发布购买订单'));if(!b)return '';let p=b;for(let i=0;i<6;i++){p=p.parentElement;if(p&&p.innerText.includes('价格'))return p.innerText}return ''})()""") or ""


def buy(c, name, qty):
    search(c, name)
    open_item(c, name)
    # 点第一行「购买」开对话框（视口内）
    buy_finder = """[...document.querySelectorAll('button')].find(e=>(e.innerText||'').trim()==='购买'&&getComputedStyle(e).visibility==='visible'&&e.getBoundingClientRect().y>60&&e.getBoundingClientRect().y<760)"""
    p = pt(c, buy_finder)
    if not p:
        raise RuntimeError("购买按钮坐标未找到")
    click_real(c, p["x"], p["y"])
    time.sleep(0.6)
    # 默认价格就是卖家最低卖单价，通常可用量最大、立即成交。
    # 但如果此价格可用为 0，按「+」小幅提价到有货（不要点「最低」，那会设成收购价下限=无货）。
    for _ in range(60):
        m = modal_text(c)
        avail = re.search(r"此价格可用:\s*([\d,KM]+)", m)
        av = avail.group(1) if avail else "?"
        if av not in ("0", "?", "None"):
            break
        ev(c, """(()=>{const b=[...document.querySelectorAll('button')].find(e=>(e.innerText||'').trim()==='+'&&getComputedStyle(e).visibility==='visible');if(b)b.click();return 1})()""")
        time.sleep(0.05)
    # 找数量输入框（对话框里 value=1 的 text 输入）
    got = ev(c, """(()=>{const i=[...document.querySelectorAll('input[type=text]')].find(e=>e.offsetParent&&e.value==='1');if(!i)return 0;i.id='qtyInput2';i.focus();i.select();return 1})()""")
    if not got:
        raise RuntimeError("数量输入框未找到; modal=" + modal_text(c)[:200])
    c.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "a", "code": "KeyA", "modifiers": 2, "windowsVirtualKeyCode": 65})
    c.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "a", "code": "KeyA", "modifiers": 2, "windowsVirtualKeyCode": 65})
    c.call("Input.insertText", {"text": str(qty)})
    time.sleep(0.2)
    actual = ev(c, "document.getElementById('qtyInput2').value")
    # 提交
    p = pt(c, "[...document.querySelectorAll('button')].find(e=>(e.innerText||'').includes('发布购买订单')&&e.offsetParent)")
    if not p:
        raise RuntimeError("提交按钮未找到; modal=" + modal_text(c)[:200])
    click_real(c, p["x"], p["y"])
    time.sleep(0.8)
    # 关详情面板（Close）
    ev(c, """(()=>{const e=document.querySelector('svg[aria-label="Close"]');if(e)e.parentElement.click();return 1})()""")
    time.sleep(0.3)
    return actual


def inv_count(c, name):
    js = """(()=>{const panel=[...document.querySelectorAll('[class*=Inventory]')].find(e=>e.querySelector('[class*=totalMarketValue]'));if(!panel)return null;let found=null;panel.querySelectorAll('svg[role=img]').forEach(e=>{if(e.getAttribute('aria-label')===%s){const p=e.closest('[class*=Item_item__]');const c=p?p.querySelector('[class*=Item_count]'):null;if(c)found=Number(c.textContent.replace(/,/g,''))}});return found})()""" % json.dumps(name)
    return ev(c, js)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--qty", type=int, required=True)
    args = ap.parse_args()
    page = cdp.pick_page(args.port)
    c = cdp.CDP(page["webSocketDebuggerUrl"], timeout=45)
    try:
        before = inv_count(c, args.name)
        qty_set = buy(c, args.name, args.qty)
        after = inv_count(c, args.name)
        print(json.dumps({"name": args.name, "before": before, "qty_set": qty_set, "after": after}, ensure_ascii=False))
    finally:
        c.close()


if __name__ == "__main__":
    main()
