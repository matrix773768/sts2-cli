"""Python 3.10+, NumPy. Read GRM-5 light files only. No model or challenge data."""
import ast,hashlib,json,csv,sys,random
from pathlib import Path
from collections import Counter
from fractions import Fraction
import numpy as np
MAN='93316dbcda48bbc9f52422dc6536b39059667278bae34693e393d1e5969a6f50'
def sig(x):
    return hashlib.sha256(json.dumps(x,separators=(',',':')).encode()).hexdigest()
def verify(parent):
    raw=(parent/'MANIFEST.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==MAN
    m=json.loads(raw)
    def read(fn,ext=False):
        p=Path(ext if ext else parent)/fn
        a,b=m['external' if ext else 'local'][fn]
        assert p.stat().st_size==a and hashlib.sha256(p.read_bytes()).hexdigest()==b,fn
        return p
    return read
def defs(read):
    # Only pure question, sampling and demonstration functions of the pinned source.
    scope=dict(np=np,random=random,Fraction=Fraction,sig=sig)
    for f,names in [('world.py','effects scalar simple exact norm record rc draw qbase family random_question primary'),
                    ('mentor.py','expression'),('driver.py','stream')]:
        mod=ast.parse(read(f).read_text('utf-8-sig'))
        mod.body=[n for n in mod.body if isinstance(n,ast.FunctionDef) and n.name in names.split()]
        exec(compile(mod,f,'exec'),scope)
    return scope
def tables(read,name):
    with read('tables/'+name+'.csv').open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def main(parent):
    assert __debug__
    read=verify(parent)
    rows=tables(read,'paired-retention')
    curves=tables(read,'primary-curve')
    full=tables(read,'by_group')
    symbols=tables(read,'symbolic')
    for a in ['DV','DH','CV','CH']:
        print(a,'stage, all4, old-good lost, lost with 4 valid answers (bounds), max/min good')
        for l,k in [(2,1024),(3,256),(3,512),(3,1024),(4,1024),(5,8192)]:
            match=lambda r:(r['arm'],int(r['level']),int(r['step']))==(a,l,k)
            group=[r for r in rows if match(r)]
            cells=sorted([r for r in group if r['cell']!='all'],key=lambda r:int(r['cell']))
            z,=[r for r in group if r['cell']=='all']
            ck,=[r for r in curves if match(r) and r['K']=='64']
            assert len(cells)==8 and z['correct']==ck['good4']
            for field in 'groups correct old_and_new gained lost unsubmitted'.split():
                assert sum(int(r[field]) for r in cells)==int(z[field])
            lower=upper=0
            for r in cells:
                n,c,bad,lost=map(int,[r['groups'],r['correct'],r['unsubmitted'],r['lost']])
                lower+=max(lost-bad,0)
                upper+=min(n-c-bad,lost)
            print(l,k,z['correct'],z['lost'],(lower,upper),[sum(int(r['correct']) for r in part) for part in (cells[:4],cells[4:])])
        for r in symbols:
            if r['arm']!=a:continue
            part=[int(t['correct']) for t in full if (t['arm'],t['category'],t['family'])==(a,r['category'],r['reduction'])]
            assert len(part)==256 and sum(part)==int(r['all4'])
            if r['category']=='RESPOND':print('RESPOND',r['reduction'],'all4, symbolic, histogram 0..7',sum(part),r['symbolic'],np.bincount(part,minlength=8).tolist())
    trace=defs(read)
    learn=tables(read,'learning')
    for level,n in [(2,32768),(3,24576)]:
        freq=Counter();counts=Counter();streams=[];opcount=Counter();byseed=np.zeros((7,3),int)
        bank=[(level,j) for j in range(n)]+[(h,j) for h in range(level) for j in range(2048//level)]
        lookup={}
        for u in range(256):
            ids,rng=trace['stream'](level,u,7,n,len(bank)-n,24,.25)
            streams.append(float(ids.sum()))
            for i,v in enumerate(rng.random(ids.shape).flat):
                idx=int(ids.flat[i]);h,j=bank[idx]
                if idx not in lookup:
                    g,r=trace['family'](h,j)
                    q=[g,r,0,1,4,2,j%2 if g==9 else 0,0,0]
                    lookup[idx]=(g,r,trace['expression'](q).split()+['return'])
                g,r,prog=lookup[idx]
                op=prog[int(v*len(prog))]
                freq[h]+=1;opcount[op]+=1
                if op in ['min','max']:
                    counts[h,g,op]+=1
                    if h==2:byseed[i//24,0 if op=='min' else 1]+=1
                if h==2:byseed[i//24,2]+=1
        block=[r for r in learn if r['arm'] in ['DV','DH','CV','CH'] and int(r['level'])==level and int(r['step'])==256]
        assert len(block)==4 and all(r['stream']==sig(streams) and int(r['labels'])==43008 and float(r['review'])==.25 for r in block)
        print('L',level,'first 256 stream',sig(streams),'source',sorted(freq.items()))
        print('sampled supervision by (source, goal, op)',sorted(counts.items()))
        print('L2 min,max,total by seed',byseed.tolist())
    print('OK')
if __name__=='__main__':main(Path(sys.argv[1]))
