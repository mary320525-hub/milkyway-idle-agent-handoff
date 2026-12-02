#!/usr/bin/env python3
from envkit import ROOT, TMP, PY
"""Top up all food and coffee on B account (CDP port 9223) at market best sell price."""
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

PORT = 9223

TARGETS = [
    # 只补战斗栏里实际装备的 6 个消耗品
    ("橙子软糖", 12000),
    ("杨桃酸奶", 12000),
    ("火星莓蛋糕", 12000),
    ("究极防御咖啡", 12000),
    ("超级攻击咖啡", 12000),
    ("幸运咖啡", 12000),
]


def parse_num(s):
    if not s:
        return 0
    s = s.replace(",", "").strip()
    m = re.match(r"^([\d.]+)([KM]?)$", s, re.I)
    if not m:
        return 0
    v = float(m.group(1))
    if m.group(2).upper() == "K":
        v *= 1000
    elif m.group(2).upper() == "M":
        v *= 1000000
    return int(v)


def filled_from_note(note):
    m = re.search(r"购买了\s*([\d,]+)\s*个", note or "")
    return parse_num(m.group(1)) if m else 0


def buy_one(c, name, need, bump):
    rv.ensure_grid(c)
    rv.open_detail(c, name)
    result = rv.buy_at_lowest(c, need, bump)
    result["filled"] = filled_from_note(result.get("note"))
    mb.close_modal(c)
    time.sleep(0.3)
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None, help="comma-separated item names to restrict")
    args = ap.parse_args()
    only = set(args.only.split(",")) if args.only else None
    page = cdp.pick_page(PORT)
    c = cdp.CDP(page["webSocketDebuggerUrl"])
    report = []
    try:
        for name, target in TARGETS:
            if only and name not in only:
                continue
            before = mb.inv_count(c, name)
            need = target - (before or 0)
            if need <= 0:
                report.append({"name": name, "before": before, "target": target, "skipped": "already enough"})
                print(json.dumps(report[-1], ensure_ascii=False), flush=True)
                continue
            attempts = []
            got = 0
            for bump in range(4):
                r = buy_one(c, name, need - got, bump)
                attempts.append({"bump": bump, "avail": r.get("avail"), "price": r.get("price"),
                                 "filled": r.get("filled"), "ok": r.get("ok"), "note": r.get("note")})
                got += r.get("filled", 0)
                print(json.dumps({"name": name, "attempt": attempts[-1], "got": got}, ensure_ascii=False), flush=True)
                if got >= need - 50:
                    break
                if r.get("avail") == "0" and bump == 0:
                    continue
            after = mb.inv_count(c, name)
            report.append({"name": name, "before": before, "target": target, "need": need,
                           "filled": got, "after": after, "attempts": attempts})
            print(json.dumps({"FINAL": report[-1]}, ensure_ascii=False), flush=True)
        print(json.dumps({"REPORT": report}, ensure_ascii=False, indent=2), flush=True)
    finally:
        c.close()


if __name__ == "__main__":
    main()
