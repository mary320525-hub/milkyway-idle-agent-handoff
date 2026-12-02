from envkit import ROOT, TMP, PY
import sys, json, urllib.request
sys.path.insert(0, ROOT + '/deps')
import websocket

port = sys.argv[1]
x = int(sys.argv[2])
y = int(sys.argv[3])
v = json.load(urllib.request.urlopen('http://127.0.0.1:%s/json/version' % port))
ws = websocket.create_connection(v['webSocketDebuggerUrl'], timeout=20)
ws.send(json.dumps({'id': 1, 'method': 'Input.dispatchMouseEvent',
                    'params': {'type': 'mouseMoved', 'x': x, 'y': y}}))
while True:
    m = json.loads(ws.recv())
    if m.get('id') == 1:
        break
ws.close()
print('hovered', x, y)
