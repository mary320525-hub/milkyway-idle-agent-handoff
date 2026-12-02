from envkit import ROOT, TMP, PY
import sys, json, subprocess, os, time

CDP = ROOT + '/cdp.py'

def make_env(port):
    return dict(os.environ, TMPDIR=TMP, TEMP=TMP,
                TMP=TMP, PYTHONDONTWRITEBYTECODE='1', PORT=str(port))

def run(port, action, js=None, url=None):
    cmd = [PY, CDP, '--port', str(port), '--action', action]
    if js: cmd += ['--js', js]
    if url: cmd += ['--url', url]
    r = subprocess.run(cmd, env=make_env(port), capture_output=True, text=True)
    try: return json.loads(r.stdout)
    except Exception: return r.stdout.strip()

# 库存面板文本：按分组标题读（货币/战利品/地下城钥匙/食物/饮料/技能书/装备/资源）
INV_JS = r'''(()=>{
  const tabs = [...document.querySelectorAll('[class*=MuiTab-root]')];
  const inv = tabs.find(e=>(e.innerText||'').trim()==='库存');
  if (inv && inv.getAttribute('aria-selected')!=='true') inv.click();
  return 'ok';
})()'''

READ_JS = r'''(()=>{
  const t = document.body.innerText;
  const groups = {};
  const names = ['战利品','地下城钥匙','食物','饮料','技能书','装备','资源','货币'];
  for (const g of names) {
    const i = t.indexOf(g+'\n价值');
    if (i>=0) {
      const after = t.slice(i);
      const vm = after.match(/价值\s*([\d.]+[KMB]?)/);
      groups[g] = vm?vm[1]:'?';
    }
  }
  // 我的挂牌数
  const lt = [...document.querySelectorAll('[role=tab]')].find(e=>(e.innerText||'').trim().startsWith('我的挂牌'));
  const listings = lt ? (lt.innerText.match(/(\d+)/)||[])[1] : null;
  return {url:location.href, groups, listings, coin:(t.match(/([\d.]+[KMB]?)\n金币/)||[])[1]};
})()'''

# 分类物品详情：点分类 tab 后读每个 item 名字+数量
CAT_JS = r'''(()=>{
  const items = [...document.querySelectorAll('[class*=Item_item__]')].map(e=>({
    name: e.querySelector('svg[aria-label]')?.getAttribute('aria-label')||'',
    cnt: e.querySelector('[class*=Item_count]')?.innerText||''
  })).filter(x=>x.name);
  return items;
})()'''

for port, cid, label in [(9222, '195061', 'gsgsyr'), (9223, '450326', '93mk')]:
    print('=== %s (port %d) ===' % (label, port))
    run(port, 'navigate', url='https://www.milkywayidle.com/game?characterId=' + cid)
    time.sleep(7)
    # 关离线弹窗
    run(port, 'eval', js=r'''(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.textContent.trim()==='关闭'&&x.closest('[class*=OfflineProgressModal]'));if(b)b.click();return 1})()''')
    time.sleep(0.5)
    print('head:', json.dumps(run(port, 'eval', js=READ_JS), ensure_ascii=False))
    print('invtab:', run(port, 'eval', js=INV_JS))
    time.sleep(1.5)
    items = run(port, 'eval', js=CAT_JS)
    if isinstance(items, list):
        # 过滤出可能可卖的
        keep_kw = ['精华','宝石','皮革','布料','茶叶','钥匙碎片','宝箱','技能书','骨头','牙','角','壳','丝','碎片','结晶','核心','矿石','锭','粉','羽毛','鳞','爪','眼','血','肉','木材','原木','木板','走私','陨石','精华']
        no_kw = ['咖啡','软糖','酸奶','蛋糕','甜甜圈','茶','装备','剑','盾','枪','矛','锤','弓','杖','甲','盔','靴','戒','项链','护符','耳环','帽子','披风','护手','腰带']
        sellable = [x for x in items if x['cnt'] and any(k in x['name'] for k in keep_kw) and not any(k in x['name'] for k in no_kw)]
        print('sellable count:', len(sellable))
        print(json.dumps(sellable, ensure_ascii=False))
    else:
        print('ERR:', items)
