import json, time, sqlite3, os
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
ROOT=Path(__file__).resolve().parent
START=time.monotonic()
DB=ROOT/'practice.sqlite3'
def db():
    c=sqlite3.connect(DB,timeout=5)
    c.execute('CREATE TABLE IF NOT EXISTS attempts(correct INTEGER, elapsed REAL)')
    return c
class Handler(BaseHTTPRequestHandler):
    def send(self,status,data,kind='application/json'):
        if kind=='application/json': data=json.dumps(data).encode()
        self.send_response(status); self.send_header('Content-Type',kind); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        if self.path=='/api/health': self.send(200,{'online':True,'uptime':round(time.monotonic()-START,2)}); return
        if self.path=='/api/stats':
            with db() as c: n,k,a=c.execute('SELECT count(*),coalesce(sum(correct),0),coalesce(avg(elapsed),0) FROM attempts').fetchone()
            self.send(200,{'attempts':n,'correct':k,'average_ms':round(a)}); return
        files={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript'),'/worker.js':('worker.js','text/javascript')}
        if self.path in files:
            name,kind=files[self.path]; self.send(200,(ROOT/name).read_bytes(),kind); return
        self.send(404,{'error':'Not found'})
    def do_POST(self):
        if self.path!='/api/attempt': self.send(404,{'error':'Not found'}); return
        if self.headers.get('Content-Type')!='application/json': self.send(415,{'error':'JSON required'}); return
        if self.headers.get('Origin') not in (None,'http://127.0.0.1:8765'): self.send(403,{'error':'Origin denied'}); return
        try:
            n=int(self.headers.get('Content-Length','0')); assert 0<n<=4096
            d=json.loads(self.rfile.read(n)); assert type(d['correct']) is bool and type(d['elapsed']) in (int,float) and 0<=d['elapsed']<=86400000
            with db() as c: c.execute('INSERT INTO attempts VALUES (?,?)',(int(d['correct']),d['elapsed']))
            self.send(200,{'saved':True})
        except (ValueError,KeyError,AssertionError,TypeError): self.send(400,{'error':'Invalid attempt'})
if __name__=='__main__':
    with db(): pass
    print('Listening at http://127.0.0.1:8765',flush=True)
    ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()
