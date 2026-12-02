from envkit import ROOT, TMP, PY
import sys, json, subprocess, os, time

CDP = ROOT + '/cdp.py'
ENV = dict(os.environ, TMPDIR=TMP, TEMP=TMP,
           TMP=TMP, PYTHONDONTWRITEBYTECODE='1')
PORT = '9222'

def cdp(action, **kw):
    cmd = [PY, CDP, '--port', PORT, '--action', action]
    for k, v in kw.items():
        cmd += ['--' + k, v]
    r = subprocess.run(cmd, env=ENV, capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except Exception:
        return r.stdout.strip()

READ_JS = r'''(()=>{
  const items = Array.from(document.querySelectorAll('[class*=Item_item__]')).map(e=>({
    name: e.querySelector('svg[aria-label]')?.getAttribute('aria-label') || '',
    cnt: e.querySelector('[class*=Item_count]')?.innerText || ''
  })).filter(x=>x.name);
  const teas = items.filter(x=>/茶$/.test(x.name) || ['绿茶叶','黑茶叶','紫茶叶','哞龙茶叶','红茶叶','虚空茶叶'].includes(x.name));
  const box = document.querySelector('[class*=Header_communityBuffs]');
  const cb = box ? Array.from(box.children).map(c=>({
    id: c.querySelector('use')?.getAttribute('href')?.split('#')[1],
    lv: c.querySelector('[class*=level]')?.innerText
  })) : [];
  const t = document.body.innerText;
  return {
    url: location.href,
    name: (t.match(/活跃角色:\s*(\d+)/)||[])[1],
    buffs: cb,
    teas: teas
  };
})()'''

HEAD_JS = r'''(()=>{
  const t=document.body.innerText;
  return {
    url: location.href,
    head: t.slice(0, 60),
    totalLv: (t.match(/总等级:\s*(\d+)/)||[])[1],
    cook: (t.match(/烹饪\n([\d.]+)%/)||[])[1],
    brew: (t.match(/冲泡\n([\d.]+)%/)||[])[1]
  };
})()'''

for cid in ['204048', '220326', '281016']:
    print('=== characterId=%s ===' % cid)
    cdp('navigate', url='https://www.milkywayidle.com/game?characterId=' + cid)
    time.sleep(7)
    print('head:', json.dumps(cdp('eval', js=HEAD_JS), ensure_ascii=False))
    cdp('eval', js=r'''(()=>{const b=Array.from(document.querySelectorAll('[class*=MuiTab-root]')).find(e=>(e.textContent||'').trim()==='库存');if(b&&b.getAttribute('aria-selected')!=='true')b.click();return 'ok'})()''')
    time.sleep(2)
    data = cdp('eval', js=READ_JS)
    if isinstance(data, dict):
        print('buffs:', json.dumps(data.get('buffs'), ensure_ascii=False))
        print('teas:', json.dumps(data.get('teas'), ensure_ascii=False))
    else:
        print('ERR:', data)
