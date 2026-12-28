"""Três sondas sintéticas: Python stdlib; sem rede, perfis de usuário ou carga externa."""
import asyncio
import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time
import tracemalloc

NROWS = 72
NINT = 75000
NJOBS = 40
REPS = 6
SEED = 11849

def require(ok, message):
    if not ok:
        raise ValueError(message)

def q(vals, p):
    """Nearest rank; usar só quando a população faz sentido para o alvo."""
    return sorted(vals)[max(1, math.ceil(len(vals)*p))-1]

def summary(vals):
    return dict(n=len(vals), median=statistics.median(vals), min=min(vals), max=max(vals))

def order(arms):
    # Cada posição ocorre duas vezes para 3 braços / três vezes para 2 braços.
    r = random.Random(SEED); x = list(arms); r.shuffle(x)
    blocks = [x[i % len(x):] + x[:i % len(x)] for i in range(REPS)]
    r.shuffle(blocks)
    return blocks

def sql(group):
    with tempfile.TemporaryDirectory() as td:
        path = Path(td)/"fixture.db"
        with sqlite3.connect(path, isolation_level=None) as conn:
            journal = conn.execute("PRAGMA journal_mode=DELETE").fetchone()[0]
            require(journal.lower() == 'delete', 'journal incorreto')
            conn.execute("PRAGMA synchronous=FULL")
            synchronous = conn.execute("PRAGMA synchronous").fetchone()[0]
            require(synchronous == 2, 'synchronous incorreto')
            conn.execute("CREATE TABLE x(id INTEGER PRIMARY KEY, v INTEGER NOT NULL)")
            start = time.perf_counter_ns()
            for pos in range(0, NROWS, group):
                conn.execute("BEGIN")
                conn.executemany("INSERT INTO x VALUES(?,?)", [(i,i*i) for i in range(pos,min(NROWS,pos+group))])
                conn.commit()
            elapsed =(time.perf_counter_ns()-start)/1e6
        conn.close()
        with sqlite3.connect(path) as restored:
            integrity = restored.execute("PRAGMA integrity_check").fetchone()
            require(integrity == ("ok",), 'integridade SQLite incorreta')
            rows = restored.execute("SELECT id,v FROM x ORDER BY id").fetchall()
            require(rows == [(i,i*i) for i in range(NROWS)], 'dados persistidos incorretos')
        restored.close()
    return elapsed

def values():
    return ((i*17+31)%997 for i in range(NINT))

def memchild(mode, trace):
    if trace:
        tracemalloc.start()
    t = time.perf_counter_ns()
    result = sum(list(values()) if mode=="list" else values())
    elapsed = (time.perf_counter_ns()-t)/1e6
    peak = tracemalloc.get_traced_memory()[1] if trace else None
    require(result == 37347306, 'soma incorreta')
    return peak if trace else elapsed

async def io(concurrency):
    # Todos os pedidos chegam numa rajada a t0; fila local e remota incluídas.
    start=time.perf_counter_ns()
    client=asyncio.Semaphore(concurrency); service=asyncio.Semaphore(4)
    latency=[0.]*NJOBS
    inflight=0; maxflight=0
    async def one(i):
        nonlocal inflight,maxflight
        async with client:
            inflight+=1; maxflight=max(maxflight,inflight)
            async with service:
                await asyncio.sleep(.010 if i%11==0 else .003)
            inflight-=1
            latency[i]=(time.perf_counter_ns()-start)/1e6
        return (i,i*i)
    got=await asyncio.gather(*(one(i) for i in range(NJOBS)))
    end=(time.perf_counter_ns()-start)/1e6
    require(got==[(i,i*i) for i in range(NJOBS)], 'resultado assíncrono incorreto')
    require(maxflight==min(NJOBS,concurrency), 'admissão incorreta')
    return dict(batch_ms=end,p50_ms=q(latency,.50),p95_ms=q(latency,.95),admitted_max=maxflight, latencies_ms=latency)

def machine():
    cpu = None
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu=line.split(':',1)[1].split(' @ ')[0].strip(); break
    except OSError: pass
    try:
        fs = subprocess.check_output(["stat","-f","-c","%T",tempfile.gettempdir()],text=True,stderr=subprocess.DEVNULL).strip() if platform.system()=="Linux" else None
    except (OSError, subprocess.CalledProcessError):
        fs = None
    return dict(sql_fixture_fs=fs,os=platform.system(),arch=platform.machine(),
                cpu_model=cpu,logical_visible=os.cpu_count(),affinity_n=len(os.sched_getaffinity(0)) if hasattr(os,"sched_getaffinity") else None,
                python=platform.python_version(),sqlite=sqlite3.sqlite_version,clock_s=time.get_clock_info('perf_counter').resolution)

def run():
    raw={}
    so=order([1,12,72]); sr={str(k):[] for k in so[0]}
    for block in so:
        for k in block: sr[str(k)].append(sql(k))
    raw['sql']={'order':so,'wall_ms':sr,'summaries':{k:summary(v) for k,v in sr.items()}}
    mo=order(['list','stream']); mr={m:{'wall_ms':[],'trace_peak_b':[]} for m in mo[0]}
    for block in mo:
        for m in block:
            for flag,metric in [(0,'wall_ms'),(1,'trace_peak_b')]:
                val=json.loads(subprocess.check_output([sys.executable,"-I","-B",__file__,"worker",m,str(flag)],text=True))
                mr[m][metric].append(val)
    raw['memory']={'order':mo,'runs':mr,'summaries':{k:{kk:summary(vv) for kk,vv in v.items()} for k,v in mr.items()}}
    ao=order([1,4,40]); ar={str(k):[] for k in ao[0]}
    for block in ao:
        for k in block: ar[str(k)].append(asyncio.run(io(k)))
    raw['async']={'order':ao,'runs':ar,'summaries':{k:{m:summary([row[m] for row in v]) for m in ('batch_ms','p50_ms','p95_ms','admitted_max')} for k,v in ar.items()}}
    return dict(schema=1,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),machine=machine(),
                logic_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),seed=SEED,reps=REPS,rows=NROWS,integers=NINT,jobs_per_burst=NJOBS,results=raw)

if __name__=="__main__":
    if not __debug__:
        raise SystemExit('modo otimizado (-O) não permitido')
    if len(sys.argv)>1 and sys.argv[1]=="worker":
        print(json.dumps(memchild(sys.argv[2],bool(int(sys.argv[3])))))
    else:
        print(json.dumps(run(),indent=2,sort_keys=True))
