import sys, json, time
sys.path.insert(0, "E:/Projects/mwidle-helper")
from ironbull_restock import open, queue_list
cid = sys.argv[1]
b = open(cid)
try:
    print("now", time.strftime("%H:%M:%S"), "cid", cid)
    print("current", b.eval(r"""(()=>{const s=[...document.querySelectorAll('button')].find(e=>e.offsetParent&&e.innerText.trim()==='停止');if(!s)return 'NO STOP BUTTON';let p=s.parentElement;for(let i=0;i<3;i++)p=p.parentElement;return p.innerText.replace(/\n/g,' | ').slice(0,200)})()"""))
    print("queue", json.dumps(queue_list(b), ensure_ascii=False))
finally:
    b.close()
