#!/usr/bin/env python3
from envkit import ROOT, TMP, PY
"""Add 'battle ready' to the end of the production queue for an ironman character."""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from queue_prod import Browser  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=9222)
    args = ap.parse_args()

    b = Browser(args.port)
    try:
        b.eval("""(()=>{const x=[...document.querySelectorAll('button')].find(e=>e.textContent.trim()==='关闭'&&e.closest('[class*=OfflineProgressModal]'));if(x)x.click();return 1})()""")

        nav_js = """[...document.querySelectorAll('.NavigationBar_textContainer__7TdaI')].find(e=>e.querySelector('.NavigationBar_label__1uH-y')?.textContent.trim()==='战斗')?.parentElement"""
        b.click(nav_js)
        time.sleep(1.2)

        team_tab_js = """[...document.querySelectorAll('[class*=MuiTab-root]')].find(e=>e.offsetParent&&(e.innerText||'').trim()==='我的队伍')"""
        b.click(team_tab_js)
        time.sleep(1.2)

        ready_js = """[...document.querySelectorAll('button')].find(e=>e.offsetParent&&(e.innerText||'').trim()==='队列准备就绪')"""
        p = b.click(ready_js)
        time.sleep(1.0)
        print(json.dumps({"ok": True, "clicked": p}, ensure_ascii=False))
    finally:
        b.close()


if __name__ == "__main__":
    main()
