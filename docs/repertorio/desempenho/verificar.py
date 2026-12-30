"""Valida identidade do script, contagens, faixas e resumos; não é um gate de velocidade."""
import copy
import datetime
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys

def check(ok, msg):
    if not ok: raise ValueError(msg)

def generic_text(value):
    return (type(value) is str and 0 < len(value) <= 160 and value == value.strip()
            and value.isprintable() and not any(c in value for c in ('/', chr(92), '@')))

def verify_provenance(doc):
    required={'schema','utc','machine','logic_sha256','seed','reps','rows','integers','jobs_per_burst','results'}
    check(type(doc) is dict and set(doc)==required,'proveniência: campos do recibo')
    check(type(doc['seed']) is int and doc['seed']==11849,'proveniência: seed')
    value=doc['utc']
    check(type(value) is str,'proveniência: UTC')
    try:
        stamp=datetime.datetime.fromisoformat(value)
    except ValueError:
        raise ValueError('proveniência: UTC') from None
    check(stamp.utcoffset()==datetime.timedelta(0) and stamp.isoformat(timespec='seconds')==value,'proveniência: UTC')
    machine=doc['machine']
    texts={'os','arch','python','sqlite'}
    optional_texts={'cpu_model','sql_fixture_fs'}
    optional_counts={'logical_visible','affinity_n'}
    check(type(machine) is dict and set(machine)==texts|optional_texts|optional_counts|{'clock_s'},'proveniência: campos de máquina')
    for key in texts:
        check(generic_text(machine[key]),'proveniência: ambiente')
    for key in optional_texts:
        check(machine[key] is None or generic_text(machine[key]),'proveniência: ambiente')
    for key in optional_counts:
        n=machine[key]
        check(n is None or (type(n) is int and n>0),'proveniência: ambiente')
    res=machine['clock_s']
    check(type(res) in (int,float) and math.isfinite(res) and res>0,'proveniência: relógio')

def verify(doc, logic):
    verify_provenance(doc)
    check(type(doc['schema']) is int and doc['schema']==1 and doc['logic_sha256']==hashlib.sha256(logic).hexdigest(),'script/recibo')
    dims=tuple(doc[k] for k in ('reps','rows','integers','jobs_per_burst'))
    check(all(type(v) is int for v in dims) and dims==(6,72,75000,40),'workload')
    expected={'sql':{'1','12','72'},'async':{'1','4','40'},'memory':{'list','stream'}}
    for k,arms in expected.items():
        result=doc['results'][k]
        order=[[str(x) for x in b] for b in result['order']]
        check(len(order)==6 and all(len(b)==len(arms) and set(b)==arms for b in order),'blocos')
        for col in zip(*order):
            check(set(Counter(col).values())=={6//len(arms)} and set(col)==arms,'posições')
        check(set(result['summaries'])==arms,'braços')
        for a in arms:
            if k=='sql':
                metrics={'ms':result['wall_ms'][a]}
                sums={'ms':result['summaries'][a]}
            elif k=='memory':
                metrics=result['runs'][a]; sums=result['summaries'][a]
                check(set(metrics)=={'wall_ms','trace_peak_b'},'métricas memória')
            else:
                rows=result['runs'][a]; sums=result['summaries'][a]
                check(len(rows)==6 and all(0<=r['p50_ms']<=r['p95_ms']<=r['batch_ms'] and r['admitted_max']==int(a) for r in rows),'latência/admissão')
                for r in rows:
                    obs=r['latencies_ms']
                    check(len(obs)==40 and all(math.isfinite(v) and 0<v<=r['batch_ms'] for v in obs),'amostras por tarefa')
                    for q in (.50,.95):
                        check(r['p%d_ms' % int(q*100)]==sorted(obs)[math.ceil(len(obs)*q)-1],'percentil por rajada')
                metrics={m:[r[m] for r in rows] for m in ('batch_ms','p50_ms','p95_ms','admitted_max')}
            check(set(metrics)==set(sums),'identidade de métrica')
            for m,values in metrics.items():
                check(len(values)==6 and all(math.isfinite(v) and v>0 for v in values),'amostras')
                check(sums[m]=={'n':6,'median':statistics.median(values),'min':min(values),'max':max(values)},'resumo')

def main():
    if not __debug__:
        raise SystemExit('modo otimizado (-O) não permitido')
    folder=Path(__file__).resolve().parent
    recibo=Path(sys.argv[1]) if len(sys.argv)>1 else folder/'recibo.json'
    if not recibo.is_file():
        print(f'uso: verificar.py RECIBO.json (arquivo ausente: {recibo.name})',file=sys.stderr)
        raise SystemExit(2)
    data=json.loads(recibo.read_text(encoding='utf-8'))
    logic=(folder/'experimentos.py').read_bytes()
    verify(data,logic)
    def reject(bad,expected):
        try: verify(bad,logic)
        except ValueError as e:
            if str(e)==expected: return
            raise
        raise ValueError('falso verde: '+expected)
    bad=copy.deepcopy(data); bad['results']['sql']['summaries']['1']['median']*=2; reject(bad,'resumo')
    bad=copy.deepcopy(data); bad['results']['async']['runs']['40'][0]['admitted_max']=4; reject(bad,'latência/admissão')
    # Empates legítimos devem passar. O mutante tem p95 distinto, mas permanece
    # no intervalo admissível: precisa ser a verificação do percentil que falha.
    tied=copy.deepcopy(data)
    rows=tied['results']['async']['runs']['4']
    for r in rows:
        r.update(batch_ms=3.,p50_ms=1.,p95_ms=1.,latencies_ms=[1.]*40)
    for m in ('batch_ms','p50_ms','p95_ms','admitted_max'):
        vals=[r[m] for r in rows]
        tied['results']['async']['summaries']['4'][m]={'n':6,'median':statistics.median(vals),'min':min(vals),'max':max(vals)}
    verify(tied,logic)
    bad=copy.deepcopy(tied); bad['results']['async']['runs']['4'][0]['p95_ms']+=1; reject(bad,'percentil por rajada')
    bad=copy.deepcopy(data); bad['logic_sha256']='0'*64; reject(bad,'script/recibo')
    for key in ('machine','utc','seed'):
        bad=copy.deepcopy(data); del bad[key]; reject(bad,'proveniência: campos do recibo')
    bad=copy.deepcopy(data); bad['utc']='2026-12-28T19:00:00'; reject(bad,'proveniência: UTC')
    bad=copy.deepcopy(data); bad['seed']+=1; reject(bad,'proveniência: seed')
    bad=copy.deepcopy(data); del bad['machine']['sql_fixture_fs']; reject(bad,'proveniência: campos de máquina')
    bad=copy.deepcopy(data); bad['machine']['clock_s']=0; reject(bad,'proveniência: relógio')
    optional=copy.deepcopy(data)
    for key in ('sql_fixture_fs','cpu_model','logical_visible','affinity_n'):
        optional['machine'][key]=None
    verify(optional,logic)  # ausência honesta, representada explicitamente por null

    for args in ([str(folder/'experimentos.py')],
                 [str(folder/'experimentos.py'),'worker','stream','0'],
                 [str(folder/'verificar.py')]):
        proc=subprocess.run([sys.executable,'-X','utf8','-I','-B','-O',*args],capture_output=True,text=True,encoding='utf-8',errors='replace')
        check(proc.returncode!=0 and not proc.stdout and 'modo otimizado (-O) não permitido' in proc.stderr,'falso verde: CLI otimizada')
    probe=(
        "import importlib.util,sys;"
        "spec=importlib.util.spec_from_file_location('bench',sys.argv[1]);"
        "bench=importlib.util.module_from_spec(spec);spec.loader.exec_module(bench);"
        "bench.values=lambda:iter([0]);bench.memchild('stream',False)"
    )
    proc=subprocess.run([sys.executable,'-X','utf8','-I','-B','-O','-c',probe,str(folder/'experimentos.py')],capture_output=True,text=True,encoding='utf-8',errors='replace')
    check(proc.returncode!=0 and not proc.stdout and 'ValueError: soma incorreta' in proc.stderr,'falso verde: oráculo otimizado')
    print('PASS: recibo consistente; 11 mutações recusadas, dois casos positivos (empates/null), quatro contraprovas com -O.')

if __name__=='__main__': main()
