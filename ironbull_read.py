#!/usr/bin/env python3
from envkit import ROOT, TMP, PY
"""Read-only: inventory + recipe modal for an ironman character.
usage: ironbull_read.py <characterId> [--recipes 冲泡:咖啡:经验咖啡,防御咖啡 --recipes 烹饪::火龙果酸奶]
  spec = skill[:subtab]:action,action   (empty subtab allowed)
"""
import argparse
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from queue_prod import Browser  # noqa: E402

INV_JS = r'''(()=>{
  const items = Array.from(document.querySelectorAll('[class*=Item_item__]')).filter(e=>e.offsetParent).map(e=>({
    n: e.querySelector('svg[aria-label]')?.getAttribute('aria-label') || '',
    c: e.querySelector('[class*=Item_count]')?.innerText || ''
  })).filter(x=>x.n && x.c);
  const seen = {}; const out = [];
  for (const it of items) { if (!(it.n in seen)) { seen[it.n] = 1; out.push(it); } }
  return out;
})()'''

# structural read of the visible action modal
MODAL_JS = r'''(()=>{
  const box = [...document.querySelectorAll('[class*=SkillActionDetail_regularComponent]')].find(e=>e.offsetParent);
  if (!box) return null;
  const req = [...box.querySelectorAll('[class*=SkillActionDetail_inventoryCount]')].filter(e=>e.offsetParent);
  const mats = [];
  for (const invEl of req) {
    const needEl = invEl.nextElementSibling, itemEl = needEl?.nextElementSibling;
    mats.push({name: itemEl?.querySelector('svg[aria-label]')?.getAttribute('aria-label')||'?', need:(needEl?.textContent||'').replace(/[^\d.]/g,''), inv:(invEl.textContent||'').trim()});
  }
  const t = box.innerText.split('\n').map(s=>s.trim()).filter(Boolean);
  const dur = (t.find(x=>/^\d+(\.\d+)?s$/.test(x)))||null;
  const oi = t.indexOf('产出');
  const prod = {};
  if (oi>=0) { for (let j=oi+1;j<Math.min(t.length,oi+12);j++){ const n=parseFloat(t[j]); if(!isNaN(n) && j+1<t.length && !/精华|稀有|匣|箱|片/.test(t[j+1]) && !(t[j+1] in prod)) prod[t[j+1]]=n; } }
  return {name:(box.querySelector('[class*=SkillActionDetail_name]')?.textContent||'').trim(), mats, dur, prod, lv:t[2]||null};
})()'''

PANEL_JS = r'''(()=>{const p=[...document.querySelectorAll('[class*=GatheringProductionSkillPanel]')].find(e=>e.offsetParent);if(!p)return null;return [...p.querySelectorAll('*')].filter(e=>e.children.length===0&&(e.textContent||'').trim()).map(e=>e.textContent.trim()).filter(t=>t.length<12)})()'''


def close_modals(b):
    for js in (
        """[...document.querySelectorAll('button')].find(e=>e.offsetParent&&(e.innerText||'').trim()==='关闭'&&e.closest('[class*=OfflineProgressModal]'))""",
        """[...document.querySelectorAll('[class*=SkillActionDetail_regularComponent]')].find(e=>e.offsetParent)?.closest('[role=dialog]')?.querySelector('button')""",
    ):
        try:
            if b.eval("!!(%s)" % js):
                b.eval("(%s).click()" % js)
                time.sleep(0.6)
        except Exception:
            pass
    # Escape as fallback
    try:
        b.client.call("Input.dispatchKeyEvent", {"type": "rawKeyDown", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
        b.client.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
    except Exception:
        pass
    time.sleep(0.4)


def open_action(b, skill, subtab, name):
    nav_js = """[...document.querySelectorAll('.NavigationBar_textContainer__7TdaI')].find(e=>e.querySelector('.NavigationBar_label__1uH-y')?.textContent.trim()===%s)?.parentElement""" % json.dumps(skill)
    b.click(nav_js)
    time.sleep(1.2)
    PANEL_ON = "!![...document.querySelectorAll('[class*=GatheringProductionSkillPanel]')].find(e=>e.offsetParent)"
    if not b.eval(PANEL_ON):
        tab_skill = """[...document.querySelectorAll('[class*=MuiTab-root]')].find(e=>e.offsetParent&&(e.innerText||'').trim()==='技能')"""
        if b.eval("!!(%s)" % tab_skill):
            b.click(tab_skill)
            time.sleep(1.2)
        if not b.eval(PANEL_ON):
            b.click(nav_js)
            time.sleep(1.2)
    if not b.eval(PANEL_ON):
        print("  PANEL NOT OPEN", skill)
    if subtab:
        tab_js = """[...document.querySelectorAll('[class*=MuiTab-root]')].find(e=>e.offsetParent&&(e.innerText||'').trim()===%s)""" % json.dumps(subtab)
        if b.eval("!!(%s)" % tab_js):
            b.click(tab_js)
            time.sleep(0.8)
        else:
            print("  SUBTAB MISSING", subtab)
    action_js = """[...document.querySelectorAll('*')].find(e=>e.children.length===0&&(e.textContent||'').trim()===%s&&!!e.closest('[class*=GatheringProductionSkillPanel]')&&e.getBoundingClientRect().y<innerHeight-80)""" % json.dumps(name)
    for _ in range(3):
        p = b.point(action_js, scroll=True)
        if p:
            break
        time.sleep(1)
    if not p:
        print("  CARDS", b.eval(PANEL_JS))
        raise RuntimeError("card not found: " + name)
    b.click(action_js, scroll=True)
    time.sleep(1.2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cid")
    ap.add_argument("--port", type=int, default=9222)
    ap.add_argument("--recipes", action="append", default=[])
    ap.add_argument("--filter", default="")
    ap.add_argument("--noinv", action="store_true")
    args = ap.parse_args()

    b = Browser(args.port)
    try:
        b.client.call("Page.navigate", {"url": "https://www.milkywayidle.com/game?characterId=%s" % args.cid})
        time.sleep(8)
        b.client.call("Page.bringToFront")
        time.sleep(1)
        for js in ("""[...document.querySelectorAll('button')].find(e=>e.offsetParent&&(e.innerText||'').trim()==='关闭')""",):
            try:
                if b.eval("!!(%s)" % js):
                    b.eval("(%s).click()" % js)
                    time.sleep(0.6)
            except Exception:
                pass
        info = b.eval(r"""(()=>{const t=document.body.innerText;return JSON.stringify({lv:(t.match(/总等级:\s*\d+/)||[])[0],queue:(t.match(/\+\d+\s*队列/)||[])[0]||null,inBattle:!![...document.querySelectorAll('button')].find(e=>e.offsetParent&&e.innerText.trim()==='逃跑'),qlines:t.split('\n').map(s=>s.trim()).filter(l=>/队列|准备|剩余|战斗/.test(l)&&l.length<60).slice(0,14)})})()""")
        print("INFO", info)
        if not args.noinv:
            inv_js = """[...document.querySelectorAll('[class*=MuiTab-root]')].find(e=>e.offsetParent&&(e.innerText||'').trim()==='库存')"""
            if b.eval("!!(%s)" % inv_js):
                b.click(inv_js)
                time.sleep(1.5)
            inv = b.eval(INV_JS) or []
            keys = [k for k in args.filter.split(",") if k]
            if keys:
                inv = [x for x in inv if any(k in x["n"] for k in keys)]
            print("INV", json.dumps(inv, ensure_ascii=False))

        for spec in args.recipes:
            skill, subtab, names = (spec.split(":", 2) + [""])[:3]
            for name in [n for n in names.split(",") if n]:
                try:
                    open_action(b, skill, subtab, name)
                    m = b.eval(MODAL_JS)
                    print("RECIPE", json.dumps(m, ensure_ascii=False))
                except Exception as e:
                    print("RECIPE", skill, subtab, name, "ERR", e)
                close_modals(b)
                time.sleep(0.5)
    finally:
        b.close()


if __name__ == "__main__":
    main()
