"""Rebuild frozen matrix, run single-threaded closed-loop sweeps and P diagnostics."""
from build import *
import json, gzip, csv, time, statistics, collections, datetime, itertools
from fractions import Fraction as F
def rows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
def save(p,rows):
    rows=list(rows)
    assert rows,p
    with p.open('w',newline='',encoding='utf8')as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def dump(p,x):
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n','utf8')
def read(p):return json.loads(p.read_text('utf8'))
matrix=rows(E/'matrix.csv')
def config(c):
    r=matrix[c-1]
    a=[0,28,7][(c-1)%3] if c<16 else [2,5,3,4][(c-16)%4] if c<24 else [0,7,10][(c-24)%3]
    i=(c-1)//3 if c<16 else (0 if c<20 else 2)if c<24 else (5 if c<27 else 6)
    records=[x for x in rows(R/'docs'/r['source']/'ROOTS.csv') if x['enc']==r['enc'] and x.get('deck','D0')==r['deck']]
    assert len(records)==int(r['nroots'])
    hp={int(x['root'].split('.')[1]):x for x in records}
    assert len(records)==len(hp) and sum(F(x['weight'])for x in records)==1
    return i,a,hp
main='iid,A1,A2,ctrl,time,pool,base,wide,w4,ask,ask0,tail,clock,plan,plan0,demand,equal,wideC,due2,due3,due4,due5'
hist='A1,A2,time,pool,base,wideC,demand,clock,plan0,plan,equal,tail'
def stamp(label,setup,files):
    sources=[*sorted(E.glob('*.rs')),*sorted(E.glob('*.py')),E/'matrix.csv',*files]
    digests={str(p.relative_to(R)).replace('\\','/'):sha(p)for p in sources}
    p=D/('LOCK.json'if label=='M'else f'LOCK-{label}.json')
    rec=dict(stage=label,base='4757900878b21afe5ba252e52298fba01ad72d5e',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),free=shutil.disk_usage(W).free,archive='c20e6a03b3a62d3b9a1a711cd1254f0e1017040fbefe54659e045243b36bffdb',freeze=setup,sha256=digests)
    assert not p.exists()
    dump(p,rec)
    print(sha(p),flush=True)
def lockM():
    setup=dict(scope='OPTIMAL-1/2/3 Ironclad A10 V0_113_0, unlimited HP, paid HP only, public information. Unchanged historic research and production.',dev='F01-06',transfer='F07-15',versions=main,historical=hist,
        primary='A2, no takeover. 9 transfer cells equal weighted after exact root weights. <=0.25 mean <=0.75 worst, speed >=2x vs full state including setup, B <=0.1 extra with time savings. No promotion.',
        strategic='plan vs plan0, equal and clock. demand vs wideC, same one extra slot. due2..5 are soft commitments, +10 for miss only in proposals. Recompute on reveal. No additional priority for fast kill in scoring.',
        origin='A1 marginals, greedy one segment proxy. P historical opportunity costs, by original clusters including new injuries. Missing historical options remain unknown.',
        horizon='6 future, tail 3+0.32*h only in planner. True-deal distribution to 12,16. Unfinished mass not victory. Check against original fractions to 1e-8. Ties rounded 1e-9 then damage/vulnerable/payment/word.',
        windows='A2 top overlap pressure among first 4 nonindependent adjacent pairs. ctrl nearest other by joint support and TV. clock shifts to first dependent pair for <=36 HP if first pair dependent. time smears future attack only. B stock largest remainders.',
        dev_change='M1: high pressure missed free window on F05. Add clock based on two plain 18-damage turns, preserve A2. ask loses 0.368 on F02. Add minimum-payment hold plus competing soft deadline nominations. Test against same width and saturated menus, keep loss cases.',
        proof='tail: OP3 integer strict lower=upper, all moves, depth 3, hp<=18, e=3, no immediate win. No exact tables accessible to other actors.',
        score='separate true visit mass with no pre-peek. miss+rank telescopes. Missing not zero. Performance single-thread cold decision, trajectory and finite full REF same rules, rotate order, median and slow, <=10% for time matches. disk GB 75/72/70.')
    fs=[R/'docs'/f'combat-optimal-{i}'/n for i in range(1,5) for n in ('ROOTS.csv','RULES.md')]+[R/'experiments'/f'combat-optimal-{i}'/'kernel.rs'for i in (3,4)]
    stamp('M',setup,fs)
def call(c,op,depth,end,detail,modes,inputs=None):
    i,a,hp=config(c)
    assert shutil.disk_usage(W).free>72*10**9
    cmd=[W/'front.exe',op,str(i),str(a),','.join(map(str,hp)),str(depth),str(end),str(detail),modes]
    r=subprocess.run(cmd,input=inputs,text=True,capture_output=True)
    if r.returncode:print(cmd,r.returncode,r.stderr[-1200:],flush=True);r.check_returncode()
    return r.stdout
valuecols='hp depth budget mode low loss miss rank unfinished visits errors turns offered accepted certified tail_changed states us decisions quotes bags marg joint dp frontiers trials pairs hits raw kept attempts closed tail_ns'.split()
casecols='enemy hp phase strength status block vuln spent hand bag energy guard turn mass chosen optimal pay output predicted forced value floor mode'.split()
def sweep(c,end,modes,tag,depths=(12,16),level=1):
    i,a,hp=config(c)
    for dep in depths:
        t=time.perf_counter()
        raw=call(c,'eval',dep,end,level if dep==max(depths) else 0,modes)
        p=W/f'{tag}-{c:02}-{end}-{dep}.txt'
        p.write_text(raw,'utf8')
        n=0
        for r in csv.reader(raw.splitlines()):
            if r[0]=='VALUE':
                assert len(r)-1==len(valuecols),(r,len(valuecols))
                n+=1
        assert n==len(hp)*len(modes.split(','))
        print(p.name,round(time.perf_counter()-t,2),flush=True)
def collect(tag,cells,budgets,depths,mainonly=True):
    out=[];cases=[];cut=[]
    for c in cells:
        i,a,hp=config(c)
        for end in budgets:
            prev={}
            for dep in depths:
                p=W/f'{tag}-{c:02}-{end}-{dep}.txt'
                cdf={}
                for r in csv.reader(p.read_text().splitlines()):
                    if r[0]=='CDF':cdf[r[1],r[2]]=r[3:]
                    elif r[0]=='VALUE':
                        z=dict(zip(valuecols,r[1:]));root=hp[int(z['hp'])]
                        ref=F(root.get('lower',root.get('L')))
                        assert ref==F(root.get('upper',root.get('U')))
                        reg=float(z['loss'])-float(ref)
                        key=z['hp'],z['mode']
                        cut.append(dict(cell=c,hp=z['hp'],mode=z['mode'],budget=end,depth=dep,ref_error=float(z['low'])-float(ref),loss=z['loss'],resid=z['unfinished'],regret=reg))
                        if dep==max(depths):
                            w=F(root['weight'])
                            out.append(dict(cell=c,root=root['root'],weight=str(w),ref='%.13f'%float(ref),regret=round(reg,11),trunc_diff=round(float(z['loss'])-prev.get(key,float(z['loss'])),12),**z,**{f'kill{k}':v for k,v in enumerate(cdf[key],1)}))
                        prev[key]=float(z['loss'])
                    elif r[0]in ('WORST','WEIGHT','OPEN','ERROR')and dep==max(depths):
                        assert len(r)-1==len(casecols)
                        cases.append(dict(cell=c,which=r[0],budget=end,**dict(zip(casecols,r[1:]))))
    save(W/f'{tag}-cuts.csv',cut);save(W/f'{tag}-roots.csv',out);save(W/f'{tag}-cases.csv',cases)
    print(tag,len(out),'max tail',max(float(r['unfinished']) for r in out),'depth delta',max(abs(r['trunc_diff'])for r in out),'ref delta',max(abs(r['ref_error'])for r in cut if r['depth']==max(depths)))
    agg=[]
    for k,group in itertools.groupby(sorted(out,key=lambda x:(x['cell'],x['mode'],x['budget'])),key=lambda x:(x['cell'],x['mode'],x['budget'])):
        z=list(group);assert sum(F(r['weight'])for r in z)==1
        av=lambda key:round(sum(float(F(r['weight']))*float(r[key])for r in z),10)
        agg.append(dict(cell=k[0],mode=k[1],budget=k[2],**{col:av(col) for col in 'ref loss regret miss rank unfinished visits errors turns offered accepted certified tail_changed kill2 kill3 kill4 kill5 kill6 kill7 kill8'.split()},states=sum(int(r['states'])for r in z),score_ms=round(sum(int(r['us'])for r in z)/1000,3),**{f'cum_{col}':int(z[-1][col]) for col in ['attempts','closed','tail_ns']}))
    save(D/f'RESULTS-{tag}.csv',agg)
    save(D/f'WORST-{tag}.csv',[r for r in cases if r['which']=='WEIGHT' and r['mode']in ('A1','A2','clock','plan','pool','time','tail','equal','K0','K1','K2','K4','K5','K6','K7','K8')])
def runM():
    for c in range(1,16):sweep(c,6,main,'M')
    collect('M',range(1,16),[6],[12,16])
if __name__=='__main__':globals()[sys.argv[1]]()
