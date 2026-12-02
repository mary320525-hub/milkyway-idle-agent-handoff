#!/usr/bin/env python3
from envkit import ROOT, TMP, PY
"""Restock A account consumables to target counts at lowest sell price."""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp
import market_buy as mb

PORT = 9222
TARGETS = [
    ("太空莓甜甜圈", 12000),
    ("太空莓蛋糕", 12000),
    ("软糖", 12000),
    ("杨桃酸奶", 12000),
    ("暴击咖啡", 10000),
    ("幸运咖啡", 10000),
    ("经验咖啡", 10000),
    ("究极远程咖啡", 12000),
    ("防御咖啡", 10000),
]


def notification(client):
    return mb.ev(client, """document.body.innerText.slice(-300)""") or ""


def main():
    page = cdp.pick_page(PORT)
    client = cdp.CDP(page["webSocketDebuggerUrl"])
    results = []
    try:
        for name, target in TARGETS:
            try:
                before = mb.inv_count(client, name)
                if before is None:
                    results.append({"name": name, "error": "no inventory count"})
                    continue
                qty = target - before
                if qty <= 50:
                    results.append({"name": name, "before": before, "target": target, "status": "skip (already enough)"})
                    continue
                mb.open_item(client, name)
                mb.open_buy_dialog(client)
                price = mb.set_best_price(client)
                mb.set_qty(client, qty)
                mb.submit(client)
                time.sleep(0.5)
                after = mb.inv_count(client, name)
                note = notification(client)
                ok = "购买了" in note
                results.append({"name": name, "before": before, "bought": qty, "price": price.get("price"), "after": after, "target": target, "ok": ok})
                mb.close_modal(client)
                time.sleep(0.3)
            except Exception as exc:
                results.append({"name": name, "error": str(exc)[:150]})
                try:
                    mb.close_modal(client)
                except Exception:
                    pass
        print(json.dumps(results, ensure_ascii=False, indent=2))
    finally:
        client.close()


if __name__ == "__main__":
    main()
