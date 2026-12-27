"""Second accounting pass. Reads the lightweight tables without any engine or training code."""
from pathlib import Path
import math, csv, json
from statistics import mean
from collections import defaultdict
import numpy as np
DOC=Path(__file__).resolve().parents[2]/'docs/combat-nnue-2'
def check(doc=DOC):
    def read(name):
        with (doc/(name+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
    def eq(x,y):
        assert math.isclose(float(x),float(y),abs_tol=1e-8),(x,y)
    people=read('ROSTER')
    assert len(people)==len({v['rank'] for v in people})==len({v['donor'] for v in people})==199
    assert len({p['key'] for p in people})==199 and not {'5786','24978','24986'}&{p['rank'] for p in people}
    labels={z['rank']:z for z in people}
    battles=read('BATTLES')
    seen={}
    tot=loss=0
    for line in battles:
        rank=line['rank']
        z=labels[rank]
        assert (z['donor'],z['room'])==(line['donor'],line['room'])
        vals=list(map(int,line['paid_list'].split()))
        assert len(vals)==int(line['done'])==int(line['tails'])
        assert int(line['cuts'])==0 and min(vals)>=0
        eq(mean(vals),line['paid'])
        key=(line['batch'],rank,line['arm'])
        assert key not in seen
        seen[key]=vals
        tot+=len(vals)
        loss+=sum(vals)
    replay=json.loads((doc/'REPLAY.json').read_bytes())
    assert tot==replay['trajectories'] and loss==replay['paid']
    def block(x):
        a,b=x['batch'],x['part']
        def fits(q):
            if q['room']!=x['room']:return False
            if a=='noise':
                if not (a,q['rank'],'Th') in seen or q['arm'] not in ('T','Th'):return False
            elif a!=q['batch']:return False
            if b in ('long','short'):return (int(q['n0'])>4)==(b=='long')
            return b=='all' or q[b[:-1]]==b[-1]
        return [row for row in battles if fits(row)]
    def interval(x):
        # Independent cluster implementation using weights, not expanded rows.
        n=len(x)
        picks=np.random.default_rng(2479).integers(n,size=n*10000).reshape(10000,n)
        freq=np.zeros((10000,n),dtype=int)
        for column in picks.T:freq[np.arange(10000),column]+=1
        return np.quantile((freq@x)/n,[.025,.975])
    pairs=0
    for v in read('AVERAGES'):
        f=[a for a in block(v) if a['arm']==v['arm']]
        assert len(f)==int(v['n'])
        for k in ['paid','wall','cpu','gen','filter','score','neural']:eq(mean(float(q[k]) for q in f),v[k])
    def paired(v,f):
        nonlocal pairs
        a={q['donor']:q for q in f if q['arm']==v['base']}
        b={q['donor']:q for q in f if q['arm']==v['test']}
        assert set(a)==set(b) and len(a)==int(v['n'])
        diff=[float(a[i]['paid'])-float(b[i]['paid']) for i in a]
        eq(mean(diff),v['mean'])
        eq(sum(x>0 for x in diff),v['better'])
        eq(diff.count(0),v['same'])
        eq(sum(x<0 for x in diff),v['worse'])
        eq(min(diff),v['min'])
        if len(a)>1:eq(mean(sorted(diff)[:-1]),v['without'])
        lo,hi=interval(diff)
        eq(lo,v['lo']);eq(hi,v['hi'])
        eq(1-sum(float(b[i]['wall']) for i in a)/sum(float(a[i]['wall']) for i in a),v['wall_saved'])
        pairs+=1
    for v in read('PAIRED'):paired(v,block(v))
    full=read('NATIVE')
    assert all(v['proof'] and int(v['death'])==int(float(v['settled'])==0) for v in full)
    for v in read('NATIVE-DELTA'):
        paired(v,[z for z in full if z['room']==v['room'] and z['round']=='results'])
    for v in read('NATIVE-AVG'):
        f=[z for z in full if z['arm']==v['arm'] and z['room']==v['room']]
        assert len(f)==int(v['clock_n'])
        eq(max(float(z['ratio']) for z in f),v['worst'])
        eq(mean(float(z['paid']) for z in f if z['round']=='results'),v['paid'])
    for r in read('CASES'):
        for k in ('G','mu','once','T'):eq(r[k],seen['L',r['rank'],k][int(r['index'])])
    events=read('EVENTS')
    sums=defaultdict(float)
    for x in events:
        eq((float(x['d1'])+float(x['d2']))/2,x['value'])
        sums[x['rank']]+=float(x['value'])
    for z in read('GAPS'):
        eq(sums[z['rank']]/8,z['qsum'])
        eq(mean(seen['L',z['rank'],'mu'])-mean(seen['L',z['rank'],'G']),z['actual'])
    menus=read('MENUS')
    for x in read('TOPK'):
        vv=[z for z in menus if all(z[k]==x[k] for k in ('room','kind','arm','k')) and
             (x['group']=='all' or (int(z['n'])>int(x['k']))==(x['group']=='filtered'))]
        eq(len(vv),x['n'])
        eq(sum(z['full']==z['choice'] for z in vv),x['same'])
        eq(mean(float(z['miss']) for z in vv),x['omission'])
        eq(max(float(z['miss']) for z in vv),x['max'])
        eq(sum(float(z['miss'])<=.25000001 for z in vv),x['near'])
    return dict(clusters=len(people),episodes=tot,paid=loss,pairs=pairs,physical=len(full),events=len(events),menu_rows=len(menus))
if __name__=='__main__':print(check())
