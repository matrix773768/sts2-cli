"""Certified TP8 O96 natural run and independent FULL receipts, recorded in DATA1 only."""
from night import *
sys.path.insert(0,str(HERE.with_name('throughput-8')))
import tp8_natural_run as tp
from rp_trace import Trace,same
from library import digest
from multiprocessing.util import Finalize
import traceback

ENV=dict(TP8_ARM='o96',TP8_AUDIT='1',TP71_TRACE='',TP71_QUEUE='0',TP6_MODE='reference',TP2_MODE='MEK')
REG=X/'design/partition.json.gz'
def setup():
    global LIVE,TR
    os.environ.update(ENV)
    tp.p.torch.set_num_threads(1)
    paths=read(X/'design/os1.json')['engine']
    out=X/'runtime'/f'fast-{os.getpid()}-{time.time_ns()}'
    out.mkdir(parents=True)
    LIVE=tp.Lab(out,open_pin(paths['legacy']),open_pin(paths['proof']))
    LIVE.boundary_proof.close()
    LIVE.boundary_proof=tp.BoundaryReplay(open_pin(paths['boundary']),True)
    Finalize(None,LIVE.close,exitpriority=25)
    TR=Trace();Finalize(None,TR.close,exitpriority=30)
def proof(d,x):
    w=d['world'];r=d['result'];p=d['proof']
    assert r['arm']=='B2-NBC' and not r['invalid'] and d['verification']=='FULL' and p['actual'] and p['outside']
    assert d['verified'] and d['seed']==w['world'] and w['tape']==r['tape']
    assert x['end']==p['boundary']['end'] and x['death']==p['boundary']['death']
    if d['status']=='Boss2Clear':assert x['fights'][-1]['boss']==2 and x['fights'][-1]['win']
    else:assert d['status']=='Death' and x['death']
    search=tp.check_search(d,'o96')
    short={};issues=[]
    for key in ('b','c'):
        short[key]=[]
        for q in r[key+'_receipts']:
            samples=[]
            for v in q['samples']:
                if 'failure' in v:
                    assert not v['verified']
                    issues.append([key,q['step'],v])
                else:
                    assert v['verified']
                    samples.append([v['key'],[a[1] for a in v['actions']],v['quote'],v.get('candidate'),v.get('status')])
            short[key].append([q['step'],q['chosen'],q['applied'],samples,q.get('quote',q.get('estimates'))])
        n=sum(len(i[3]) for i in short[key])
        assert n==p['counts'][key+'_passed']==search.get(key+'_verified',0)
        assert n+sum(i[0]==key for i in issues)==search.get(key+'_samples',0)
    compact=dict(seed=d['seed'],tape=w['tape'],status=d['status'],end=w['ov_end'],hash=w['hash'],queries=short,
                 issues=issues,search=search,counts=p['counts'],service=d['service_s'],
                 times={k:v for k,v in p.items() if k.endswith('_s')},verification=d['verification'],
                 boundary=digest(p['boundary']),log=digest([w['search_log'],r['b_receipts'],r['c_receipts']]),
                 summaries=[[q['step'],q.get('chosen'),q.get('scores'),q.get('chance_override'),q['stats']['steps']]
                            for q in w['search_log']])
    return compact

def play(s):
    begin=time.perf_counter()
    g=tp.all_cpu(LIVE);cpu=time.process_time_ns()
    d=LIVE.cross_act(s,tp.VARIANTS['Legacy-A2'],chance=True,match_legacy=False)
    assert d['verified'],d.get('error')
    if d['status'] not in ('Death','Boss2Clear'):return d,None,None
    x=TR.run(s,d['world']['tape'])
    same(d['world'],x)
    v=proof(d,x)
    after=tp.all_cpu(LIVE)
    v.update(seconds=time.perf_counter()-begin,worker_ns=time.process_time_ns()-cpu+sum(n-g.get(pid,0) for pid,n in after.items()))
    return d,x,v
