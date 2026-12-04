#!/usr/bin/env python3
"""稳健批量买消耗品：每项前重新加载页面+开市场，避免面板状态漂移。

用法: python buy_batch.py --port 9223 --cid 450326 "物品1:数量,物品2:数量"
"""
import argparse
import json
import re
import sys
import time

import cdp
import market_buy2 as B


def reset_and_open_market(c, cid):
    """重新加载游戏页，关弹窗，开市场面板，等稳定。"""
    c.call("Page.navigate", {"url": "https://www.milkywayidle.com/game?characterId=%s" % cid})
    time.sleep(6)
    # 关「欢迎回来」弹窗
    B.ev(c, """(()=>{const x=[...document.querySelectorAll('button')].find(e=>e.offsetParent&&e.textContent.trim()==='关闭'&&e.closest('[class*=OfflineProgressModal]'));if(x)x.click();const y=[...document.querySelectorAll('button')].find(e=>e.offsetParent&&e.textContent.trim()==='关闭');if(y)y.click();return 1})()""")
    time.sleep(0.5)
    # 点市场导航两次
    for _ in range(2):
        p = B.pt(c, "[...document.querySelectorAll('span')].find(e=>e.textContent.trim()==='市场'&&String(e.className).includes('NavigationBar_label'))?.closest('div')")
        if p:
            B.click_real(c, p["x"], p["y"])
            time.sleep(1.5)
    # 等商品列表 tab 可见
    for _ in range(10):
        if B.ev(c, "(()=>{const t=[...document.querySelectorAll('[role=tab]')].find(e=>(e.innerText||'').trim()==='商品列表'&&getComputedStyle(e).visibility==='visible');return t?1:0})()"):
            return True
        time.sleep(1)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--cid", required=True)
    ap.add_argument("items", help="物品:数量,物品:数量")
    args = ap.parse_args()
    pairs = []
    for x in args.items.split(","):
        n, q = x.rsplit(":", 1)
        pairs.append((n.strip(), int(q)))
    page = cdp.pick_page(args.port)
    c = cdp.CDP(page["webSocketDebuggerUrl"], timeout=60)
    try:
        results = []
        for name, qty in pairs:
            if not reset_and_open_market(c, args.cid):
                results.append({"item": name, "error": "市场面板打不开"})
                continue
            try:
                before = B.inv_count(c, name)
                qty_set = B.buy(c, name, qty)
                after = B.inv_count(c, name)
                results.append({"item": name, "before": before, "qty_set": qty_set, "after": after})
            except Exception as e:
                results.append({"item": name, "error": str(e)[:120]})
            print(json.dumps(results[-1], ensure_ascii=False), flush=True)
    finally:
        c.close()


if __name__ == "__main__":
    main()
