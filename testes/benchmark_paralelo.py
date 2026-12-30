import pathlib,sys,os,unittest,json,hashlib,time,subprocess,statistics
ROOT=pathlib.Path(__file__).resolve().parents[1]
class Track(unittest.TextTestResult):
 def __init__(self,*a,**kw):super().__init__(*a,**kw);self.ids=[]
 def startTest(self,t):self.ids.append(t.id());super().startTest(t)
def oracle():
 sys.path.insert(0,str(ROOT));os.chdir(ROOT);result=unittest.TextTestRunner(verbosity=0,resultclass=Track).run(unittest.defaultTestLoader.discover('testes'));ids=sorted(result.ids);print(json.dumps(dict(status='PASSOU' if result.wasSuccessful() else 'FALHOU',executados=len(ids),ids_sha256=hashlib.sha256(json.dumps(ids).encode()).hexdigest(),skips=[[t.id(),r] for t,r in result.skipped],expected=[t.id() for t,_ in result.expectedFailures],fail=len(result.failures),error=len(result.errors),unexpected=len(result.unexpectedSuccesses)),ensure_ascii=True));return int(not result.wasSuccessful())
def run(v):
 cmd=[sys.executable,'-B','-X','utf8',str(__file__),'oracle'] if v=='A' else [sys.executable,'-B','-X','utf8',str(ROOT/'testes/rodar_paralelo.py')]
 t=time.perf_counter();r=subprocess.run(cmd,cwd=ROOT,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,text=True,encoding='utf-8',timeout=180);elapsed=time.perf_counter()-t
 if r.returncode!=0:raise RuntimeError((v,r.returncode,r.stdout[-1500:],r.stderr[-1500:]))
 j=json.loads(r.stdout.splitlines()[-1]);j['skips']=sorted(j['skips']);j['expected']=sorted(j['expected']);assert j['status']=='PASSOU' and j['fail']==j['error']==j['unexpected']==0;return elapsed,j
if __name__=='__main__':
 if sys.flags.optimize: raise RuntimeError('benchmark exige asserts ativos')
 if 'oracle' in sys.argv:raise SystemExit(oracle())
 if hasattr(os,'sched_getaffinity'):
  cpus=sorted(os.sched_getaffinity(0))[:4];os.sched_setaffinity(0,cpus);print('affinity',len(cpus),flush=True)
 print('checkout',subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),flush=True)
 ref=None;rows=[]
 for order in ('AB','BA','AB'):
  for v in order:
   dt,j=run(v)
   if ref is None:ref=j
   assert j==ref,(j,ref)
   rows.append((v,dt));print(v,round(dt,3),j['executados'],j['ids_sha256'][:16],len(j['skips']),flush=True)
 a=statistics.median(t for v,t in rows if v=='A');b=statistics.median(t for v,t in rows if v=='B');print('median',a,b,a/b,'PASSOU')
