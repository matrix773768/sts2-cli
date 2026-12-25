"""TRAIN benchmark in a private namespace. Only fixed POR-3 donors. No production cert issued."""
from nbase import *
import ctypes,struct,multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
from nightjob import accounting
sys.path.insert(0,str(E/'verify-fast-1'))
import common, vf_bench as bench,gate,host,records as rec,pohost
VF=common.T
OLD=VF/'checkF'
ROOT=T/'perf'
FIX='6c41ee3999b8c76c0bc80b8922663dd66d8572bc12752d3448020aa55c55cd72'
def topology():
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    buf=ctypes.create_string_buffer(16384);n=ctypes.c_uint()
    assert k.GetSystemCpuSetInformation(buf,len(buf),ctypes.byref(n),None,0)
    j=0;ids=[]
    while j<n.value:
        size,kind=struct.unpack_from('<II',buf,j)
        if kind==0:
            logical,physical,l3,numa,eff=struct.unpack_from('5B',buf,j+14)
            ids.append([logical,physical,eff])
        assert size>0;j+=size
    assert [r[0] for r in sorted(ids)]==list(range(16)) and pohost.affinity()==65535
    return ids
def attach():
    # No changes to proof/selection. Only redirect artifacts into a separate, kill-on-close experiment.
    for x in (bench,host,rec,gate):
        x.put=put;x.HOME=HOME;x.guard=guard
    assert not (common.HOME/'halt'/FIX).exists()
def warm(path,slots,mask):
    attach()
    original=host.lab.boot
    def pinned_boot(folder,shared,p=6):
        return original(folder,shared,p=mask)
    host.lab.boot=pinned_boot
    bench.initialize(path,slots,True)
    slot=host.lab.slot
    m=255 if slot<mask else 65535
    assert pohost.affinity()==m and host.lab.proc_events and all(l[2]==m for l in host.lab.proc_events)
    put(path/'masks'/f'{slot}.json',dict(parent=os.getpid(),slot=slot,mask=m,procs=host.lab.proc_events))
def init():
    attach();guard(1e9)
    ident=gate.identity('fixed')
    assert ident==read(OLD/'identity.json')==read(R/'docs/verify-fast-1/FIXED-IDENTITY.json') and sig(ident)==FIX
    groups=[gate.schedule(OLD/f'b{i}')[0]for i in range(4)]
    assert groups[0]==groups[1] and groups[2]==groups[3] and groups[0]+groups[2]==host.order(host.FIX,False,128)
    # Fixed block splits; use only first 16 of each for tuning. Reuse independent historical draw on full blocks.
    ids=groups[0][:16]+groups[2][:16]
    t=ROOT/'lock'
    for i in range(2):gate.lock(t/f's{i}',f'PLAN-perf-screen-{i}',ids)
    put(t/'rules.json',dict(at=now(),base=BASE,version=FIX,host=topology(),mask='slot < p uses mask 255, rest default 65535. Child masks audited.',
        screen=['8p6','12d','8d','12p6'],extras='10d,10p6,14d,16d if resources permit. Both directions in screening. Prefer highest aggregate unless unstable.',
        pair='8p6 and best alternative, same 2 x 64 distinct historical Dfight with both directions, then reversed order repeat. Full blocks are reused performance engineering only. Keep original if order interaction or no gain.',
        inputs={str(f.relative_to(OLD)):fh(f) for i in range(4)for f in [OLD/f'b{i}/issued.json',OLD/f'b{i}/audit.json',OLD/f'b{i}/TRAIN/release.json']},
        qualification='Every TRAIN release. Conservative rolling 120s uses whole block publication at return from admit. Warm starts with first dispatch and ends at final block acceptance. Tail included; teardown separate.',
        hashes=[fh(H/f) for f in ('perf.py','nightjob.py')]))
    print(topology(),len(ids),sum(t['battles']for t in ids))
def run(label,*args):
    attach()
    if label=='init':return init()
    kind,n,p=args;n,p=map(int,(n,p));assert kind in ('screen','pair','smoke') and label.isalnum() and n<=16 and p in (0,6)
    checktime(900);guard(1.25e9)
    plan=read(ROOT/'lock/rules.json')
    assert plan['version']==sig(gate.identity('fixed'))==FIX and topology()==plan['host']
    assert plan['hashes']==[fh(H/f)for f in ('perf.py','nightjob.py')]
    for name,ref in plan['inputs'].items():assert fh(OLD/name)==ref
    start=clock();cpu=accounting()
    chain=['s0','s1']if kind=='screen'else ['b0','b1','b2','b3','b3','b2','b1','b0']if kind=='pair' else ['s0']
    path=ROOT/label;host.prepare(path,host.FIX)
    put(path/'identity.json',read(OLD/'identity.json'))
    put(path/'warm.json',read(OLD/'warm.json'))
    put(path/'schedule.json',dict(at=now(),kind=kind,n=n,p=p,sources=chain,topology=topology()))
    for j,name in enumerate(chain):
        src=(OLD if name[0]=='b'else ROOT/'lock')/name;dest=path/f'b{j}'
        for filename in ('issued.json','audit.json'):
            put(dest/filename,(src/filename).read_bytes())
        assert gate.schedule(src)==gate.schedule(dest)
    slots=mp.Value('i',0);rows=[]
    with ProcessPoolExecutor(n,initializer=warm,initargs=(path,slots,p))as pool:
        bench.preheat(path,pool,n)
        for _ in range(125):
            if len(list((path/'masks').glob('*.json')))==n:break
            time.sleep(.04)
        masks=[read(path/'masks'/f'{k}.json') for k in range(n)]
        assert len({v['parent']for v in masks})==n
        t=clock()
        for j,name in enumerate(chain):
            d=path/f'b{j}'/'TRAIN';a=pohost.meters()
            item=bench.block(pool,d,FIX,'TRAIN',n,reverse=name[-1]in'13')
            pub=clock()-t
            rows.append(dict(i=j,source=name,publish=pub,before=a,after=pohost.meters(),metrics=item))
    now_sec=clock()
    doc=dict(at=now(),path=label,p=p,workers=n,results=rows,seconds=now_sec-start,cpu=accounting()-cpu,drain=now_sec-t-pub,
      net=sum(x['metrics']['net']for x in rows),cold=t-start,preheat=fh(path/'preheat.json'),health=guard())
    put(path/'done.json',doc)
    print(label,round(doc['seconds'],1),round(doc['cold'],1),doc['net'],flush=True)
def audit(*labels):
    """No runtime included. Compare every re-read to the old original at the same donor."""
    attach();references={}
    for i in (0,2):
        file=OLD/f'b{i}'/'TRAIN'
        for r in gate.admit(file,FIX,'TRAIN','benchmark')['rows']:references[r['task']['seed']]=(file,r)
    for lab in labels:
        f=ROOT/lab;d=read(f/'done.json');rows=[];count=0;values=Counter()
        for x in d['results']:
            p=f/('b'+str(x['i']))/'TRAIN'
            doc=gate.admit(p,FIX,'TRAIN','benchmark')
            t,plan=gate.schedule(p.parent)
            assert doc['coverage']==gate.inspect(p,FIX,'TRAIN',t,plan,doc['rows'],doc['audits'])
            assert doc['reverse']==(x['source'][-1]in'13')
            for a in doc['rows']:
                g,b=references[a['task']['seed']]
                y=rec.open_record(p/'main',a['ref'],a['task'],'TRAIN',FIX)
                z=rec.open_record(g/'main',b['ref'],b['task'],'TRAIN',FIX)
                rec.compare(y,z);count+=len(y['items'])
            main=doc['main'];extra=doc['audit'];cost=main['cost'];m=x['metrics']
            assert m['hash']==fh(p/'release.json') and m==read(p/'elapsed.json')
            values.update(dict(wall=m['wall'],cpu=m['cpu'],units=main['units'],quotes=main['quotes'],audit=extra['units']))
            rows.append(dict(panel='checkF',block='b'+str(x['i']),reverse=doc['reverse'],mode='TRAIN',wall_s=m['wall'],cpu_s=m['cpu'],
                counts=main['n'],units=main['units'],quotes=main['quotes'],audit_units=extra['units'],audit_quotes=extra['quotes'],
                q=x['source'],first=doc['first'],drain=doc['drain'],p95=main['p95'],finish=m['finish_ms'],net=m['net'],pub=x['publish'],
                publish_s=m['publish'],play_s=cost['play'],worker_s=cost['worker'],rate=m['rate']))
        # Interval (t-120,t]. Min occurs immediately before an event or at one of the closed endpoints.
        end=rows[-1]['pub']
        def flow(t):return sum(q['units']for q in rows if t-120<q['pub']<=t)/120
        slow=min(flow(q) for q in [120,end]+[r['pub']-1e-7 for r in rows if r['pub']>120]) if end>=120 else None
        assert values['units']==count
        doc=dict(label=lab,totals=values,warm=count/values['wall'],window=slow,wall=end,continuous=count/end,job=count/d['seconds'],jobcpu=d['cpu'],n=count,blocks=rows)
        put(f/'audited.json',doc)
        print(lab,count,round(doc['warm'],3),round(doc['job'],2),'min120',slow,round(values['cpu']/values['wall'],2),round(values['cpu']*1000/count,1),flush=True)
if __name__=='__main__':audit(*sys.argv[1:])
