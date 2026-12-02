#!/usr/bin/env python3
from envkit import ROOT, TMP, PY
"""Read combat-bar consumables for all five characters reliably (navigate + retry)."""
import json, os, subprocess, sys, time

CDP = ROOT + '/cdp.py'
ENV = dict(os.environ, TMPDIR=TMP, TEMP=TMP,
           TMP=TMP, PYTHONDONTWRITEBYTECODE='1')

CHARS = [
    (9222, '195061', 'gsgsyr', '标准号'),
    (9222, '204048', 'wstn', '铁牛'),
    (9222, '220326', 'hstn', '铁牛'),
    (9222, '281016', 'ystn', '铁牛'),
    (9223, '450326', '93mk', '标准号'),
]

JS = r'''(()=>{
  const b=[...document.querySelectorAll('button')].find(x=>x.textContent.trim()==='关闭'&&x.closest('[class*=OfflineProgressModal]'));
  if(b)b.click();
  const items=[...document.querySelectorAll('[class*=CombatConsumable_combatConsumable]')].map(e=>({
    n: e.querySelector('svg[aria-label]')?.getAttribute('aria-label')||'',
    c: e.querySelector('[class*=Item_count]')?.innerText||''
  })).filter(x=>x.n);
  const m=document.body.innerText.match(/\n?(gsgsyr|wstn|hstn|ystn|93mk)\n总等级:/);
  return JSON.stringify({name:m?m[1]:'',items:items});
})()'''


def run(port, action, js=None, url=None):
    cmd = [PY, CDP, '--port', str(port), '--action', action]
    if js:
        cmd += ['--js', js]
    if url:
        cmd += ['--url', url]
    r = subprocess.run(cmd, env=ENV, capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except Exception:
        return r.stdout.strip()


for port, cid, label, kind in CHARS:
    run(port, 'navigate', url='https://www.milkywayidle.com/game?characterId=' + cid)
    time.sleep(4)
    parsed = None
    for attempt in range(8):
        data = run(port, 'eval', js=JS)
        try:
            parsed = json.loads(data)
        except Exception:
            parsed = {'raw': data}
        if parsed.get('items'):
            break
        time.sleep(1.5)
    print(f"{label}({kind})", json.dumps(parsed, ensure_ascii=False))
