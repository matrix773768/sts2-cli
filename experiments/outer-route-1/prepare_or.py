"""Historical measurements and same-enemy V7 reference panel. Only recorded outcomes."""
from base_or import *
from collections import defaultdict,Counter
import math
def phase(act,fl):return int(fl>(8 if act==1 else 24))
def region(a,r):return r if a==1 else 'Hive'
def family(kind):return 'Monster' if kind in ('Normal','Weak','Ordinary') else kind
def load_v():
    import od_models as om
    om.torch.set_num_threads(1)
    nets=[om.r.load(k) for k in om.SEEDS]
    frozen=load(U/'identity.json')['deploy']['frozen']
    assert [om.r.fingerprint9(v) for v in nets]==[frozen['v7-'+str(k)] for k in om.SEEDS]
    om.r.catalog()
    return om.r,nets
def evaluate(r,nets,batch):
    pack=r.batch(batch,'cpu')
    return r.np.stack([r.pred(n,pack) for n in nets],1)
def measure(row):
    reg=row['end_region']
    by_floor=defaultdict(list)
    for f in row['fights']:by_floor[f['act'],f['floor']].append(f)
    records=[]
    seen=set()
    for u in row['rooms']:
        a=u['act'];fl=u['fl'];g=region(a,reg);t=phase(a,fl)
        typ=u['room']
        fs=by_floor[a,fl]
        p=u['pre'];post=u['end']
        gain=max(0,post[4]-p[4])+.55*max(0,post[5]-p[5])
        if fs:gain+=(.10 if t else .25)
        if typ=='Boss':gain=0.
        # Center over real progress, never condition the baseline on room type.
        records.append([g,t,'progress',typ,p[0]/p[1],p[3],p[2],1,0,0,0,gain])
        if typ in ('Shop','Unknown','Treasure'):
            alive=not u.get('dead',False)
            records.append([g,t,typ,typ,p[0]/p[1],p[3],p[2],int(alive),
                (p[0]-post[0])/p[1] if alive else 0,post[3]-p[3],post[2]-p[2],gain])
        for f in fs:
            assert f['i'] not in seen
            seen.add(f['i'])
            k=family(f['room'])
            h,m,_,pot,*_=f['before']
            v=f['post']
            alive=f['win']
            assert h>0 and (alive or v[0]==0)
            # Only book actual room rewards once. Boss uses settlement before inter-act healing.
            if typ=='Boss' or len(fs)>1:after=v
            else:after=post
            cash=0 if typ=='Boss' else after[2]-p[2]
            records.append([g,t,k,f['enc'],min(h/m,1.),pot,p[2],int(alive),(h-v[0])/m if alive else 0.,
                            after[3]-pot,cash,gain if len(fs)==1 else 0.])
    # Non-map special fights remain in the raw archive, outside supported map laws.
    return records,len(row['fights'])-len(seen)
def main():
    guard()
    history=load(U/'history.json')
    r,nets=load_v()
    examples=[]
    sample=[]
    unseen=0
    tally=Counter()
    scores=defaultdict(list)
    def flush():
        if not sample:return
        out=evaluate(r,nets,[(x,e) for k,x,e in sample])
        for v,(k,x,e) in zip(out,sample):
            scores[k].append(v.tolist())
        sample.clear()
    for p in history['parts']:
        src=U/'history'/p['file']
        assert digest(src)==p['sha']
        for row in load(src):
            reg=next((x['reg'] for x in row['fights']),None)
            if not reg:continue
            row['end_region']=reg
            xs,extra=measure(row)
            unseen+=extra
            examples.append([row['seed'],xs])
            for f in row['fights']:
                tally[f['room']]+=1
                if f['room'] not in ('Boss','Elite'):continue
                state=f['state'];e=f['enc']
                assert state['act']==f['act'] and state['max']==f['before'][1]
                sample.append((e+'@'+str(phase(f['act'],f['floor'])),r.public8(state,'N'),e))
                if len(sample)>=384:flush()
        print('bound',p['file'],len(examples),elapsed(),flush=True)
    flush()
    assert len(examples)==3072
    save(U/'observations.gz',examples)
    moments={k:dict(n=len(v),mean=float(r.np.mean(v)),by_seed=r.np.mean(v,0).tolist()) for k,v in scores.items()}
    put(U/'anchors.json',dict(source=digest(U/'history.json'),n=len(examples),tally=dict(tally),
                 unmatched=unseen,models=moments,records=digest(U/'observations.gz')))
    print(tally,len(moments),unseen,elapsed())
if __name__=='__main__':main()
