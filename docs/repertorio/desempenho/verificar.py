"""Valida identidade do script, contagens, faixas e resumos; não é um gate de velocidade."""
import copy
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys

def check(ok, msg):
    if not ok: raise ValueError(msg)

def verify(doc, logic):
    check(doc['schema']==1 and doc['logic_sha256']==hashlib.sha256(logic).hexdigest(),'script/recibo')
    check((doc['reps'],doc['rows'],doc['integers'],doc['jobs_per_burst'])==(6,72,75000,40),'workload')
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
    folder=Path(__file__).resolve().parent
    data=json.loads((Path(sys.argv[1]) if len(sys.argv)>1 else folder/'recibo.json').read_text())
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
    bad=copy.deepcopy(data); bad['results']['async']['runs']['4'][0]['p95_ms']=bad['results']['async']['runs']['4'][0]['p50_ms']; reject(bad,'percentil por rajada')
    bad=copy.deepcopy(data); bad['logic_sha256']='0'*64; reject(bad,'script/recibo')
    print('PASS: recibo consistente; quatro mutações sintéticas recusadas (mediana, concorrência, percentil, identidade).')

if __name__=='__main__': main()
