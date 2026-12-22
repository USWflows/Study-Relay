import asyncio, os, time, sqlite3, secrets, json
from concurrent.futures import ProcessPoolExecutor
from fastapi import FastAPI, WebSocket, HTTPException, Request
from fastapi.responses import FileResponse
from pathlib import Path
from contextlib import asynccontextmanager
ROOT=Path(__file__).parent
DB=ROOT/'relay.db'
TOKEN=os.environ.get('RELAY_TOKEN') or secrets.token_urlsafe(24)
START=time.monotonic(); active=0; completed=0; clients=0

def db():
    c=sqlite3.connect(DB); c.execute('CREATE TABLE IF NOT EXISTS results (id INTEGER PRIMARY KEY, name TEXT, score INTEGER, total INTEGER, created REAL)'); return c

def grade(items):
    return [{'correct':str(i['response']).strip().casefold()==str(i['answer']).strip().casefold(),'answer':i['answer']} for i in items]
@asynccontextmanager
async def lifespan(app):
    global pool
    pool=ProcessPoolExecutor(max_workers=2); db().close(); print('Relay access token:',TOKEN,flush=True)
    yield
    pool.shutdown(cancel_futures=True)
app=FastAPI(lifespan=lifespan)
def auth(token):
    if not secrets.compare_digest(token or '',TOKEN): raise HTTPException(401,'Invalid token')
def stats():
    with db() as c: count=c.execute('SELECT COUNT(*) FROM results').fetchone()[0]
    return dict(uptime=round(time.monotonic()-START),active=active,completed=completed,clients=clients,sessions=count,workers=2,cpu_count=os.cpu_count())
@app.get('/')
def home(): return FileResponse(ROOT/'index.html')
@app.get('/api/status')
def status(): return stats()
@app.get('/api/results')
def results(request:Request):
    auth(request.headers.get('x-relay-token'))
    with db() as c: return [dict(zip(['name','score','total','created'],r)) for r in c.execute('SELECT name,score,total,created FROM results ORDER BY id DESC LIMIT 50')]
@app.post('/api/grade')
async def submit(request:Request):
    global active,completed
    auth(request.headers.get('x-relay-token')); data=await request.json(); items=data.get('items',[])
    if not isinstance(items,list) or not 1<=len(items)<=500 or any(not isinstance(i,dict) or not all(k in i for k in ('answer','response')) for i in items): raise HTTPException(400,'Invalid question set')
    if active>=16: raise HTTPException(429,'Queue full')
    active+=1
    try:
        out=await asyncio.get_running_loop().run_in_executor(pool,grade,items); score=sum(i['correct'] for i in out)
        with db() as c: c.execute('INSERT INTO results(name,score,total,created) VALUES(?,?,?,?)',(str(data.get('name','Practice'))[:100],score,len(out),time.time()))
        completed+=1; return dict(score=score,total=len(out),details=out)
    finally: active-=1
@app.websocket('/ws')
async def ws(socket:WebSocket):
    global clients
    await socket.accept(); clients+=1
    try:
        while True:
            await socket.send_json(stats()); await asyncio.sleep(1)
    except Exception: pass
    finally: clients-=1
