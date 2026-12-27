"""A triggered bow strike, a different slot, no shot, and retrieval controls.
All control requests are synthetic, legal public-rule comparisons only."""
from timed8 import locked as selection8
from roll8 import *
import risk7,re
from collections import Counter
FIX='retort37'
def impaled(f,n):
    return bool(dict(f['board']['enemies'][n]['powers']).get('Impaled',0))
def fixture(probe,area,level,mode):
    seed=risk7.domain('diagnostic')[0]
    q=risk7.case(seed,area,['RainShot','BowSmack'+level,'TwinStrike','StrikeIronclad','DefendIronclad'])
    q['control'].update(remove=[9,8,7,6,5,4,3,2,1,0],potions=['EnergyPotion','EnergyPotion'])
    f,=probe(**q);snapshot=[f];tape=[]
    def step(idx):
        nonlocal f
        assert idx is not None
        tape.append(idx);f,=probe(actions=[idx])
        snapshot.append(f)
        assert 'board'in f
    def play(kind,target):
        b=f['board']
        for i,v in enumerate(f['detail']):
            if v.startswith('PlayCard')and f'target: Some({target})'in v:
                card=b['hand'][int(re.search(r'\d+',v).group())]
                if card['kind']==kind:
                    step(i);return card['cost']
        raise AssertionError((kind,target,b['turn'],[t['kind']for t in b['hand']],f['detail']))
    while True:
        i=next((j for j,v in enumerate(f['detail']) if v.startswith('DrinkPotion')),None)
        if i is None:break
        step(i)
    if mode!='bare':play('RainShot',0)
    if mode in ('late','after'):play('TwinStrike',0)
    if mode=='after':play('StrikeIronclad',0)
    t=int(mode=='adjacent')
    pre=f;before=impaled(f,t)
    cost=play('BowSmack',t)
    assert f['board']['energy']==pre['board']['energy']-cost+int(before)
    assert probe(**q,actions=tape)==snapshot
    return dict(enc=area,level=level,mode=mode,request=q,tape=tape,frames=snapshot,target=t,cost=cost,before=before,
                after=impaled(f,t),e0=pre['board']['energy'],e1=f['board']['energy'])
def compare(tag,worker,v):
    seq=v['frames'];g=Game8(seq[0]);s=g.init
    seen=[]
    for k,(x,y,i)in enumerate(zip(seq[:-1],seq[1:],v['tape'],strict=True)):
        menu=compare8(g,s,worker,x);a=next(m for m,n in menu.items()if i==n)
        if k==len(v['tape'])-1:
            assert bool(s[371]==v['target']+1)==v['before']
            cost,draw,end,d,rows=worker.step(g,s,a)
            assert len(rows)==1
            w,z=rows[0]
            assert w==d and z[21]==v['e1']-int(tag!=FIX and v['before'])
            if tag!=FIX and v['before']:
                # One energy correction must restore the entire native projection.
                corrected=list(z);corrected[21]+=1
                project8(g,tuple(corrected),y['board'])
                try:edge8(g,s,a,worker,x['board']['hp'],y)
                except (ValueError,AssertionError):
                    return dict(edges=seen,mismatch=k,code=a,energy=z[21],projection='energy only')
                raise AssertionError('unobserved defect')
        s,c,w,d=edge8(g,s,a,worker,x['board']['hp'],y)
        assert s and 0<w<=d and c==sum(max(0,l-h)for l,h in y['paid'])
        compare8(g,s,worker,y)
        seen.append([a,c,w,d])
    return dict(edges=seen,mismatch=None,energy=s[21],projection='match')
def test():
    bind8();preflight();p=Probe('g3');out=[];counts=Counter()
    try:
        for area,modes in [('MAWLER_NORMAL',['bare','hit','late','after']),('SNAPPING_JAXFRUIT_NORMAL',['bare','hit','adjacent'])]:
            for level in ('','+'):
                for mode in modes:
                    v=fixture(p,area,level,mode)
                    print(area,mode,level,v['before'],v['after'],v['e0'],v['e1'],flush=True)
                    for tag in ('end8',FIX):
                        with worker8(tag)as u:v[tag]=compare(tag,u,v)
                        counts[(tag,v[tag]['projection'])]+=1
                    out.append(v)
    finally:p.close()
    print(counts,timestamp(),flush=True)
    save('fixture/bow38.gz',out)
def full():
    bind8();tag,a,table,order=selection8('balance')
    p=Life();reader=Probe('g3');out=[]
    try:
        with worker8(FIX)as u:
            for j,rank in [(5292,'24978'),(2726,'24986')]:
                r=order[j]
                assert r['rank']==rank and table[j]['key']==key(r)
                x=actual([r])[r['entry']]
                rec=drive(p,x['request'],u,a,quote,fast=False)
                assert not rec.get('error'),str(rec.get('error'))[-400:]
                receipt(reader,x,rec)
                assert rec['bills']==rec['paid']and not rec['off']
                print(rank,len(rec['tape']),rec['loss'],rec['death'],timestamp(),flush=True)
                out.append(dict(rank=rank,key=key(r),trial=rec,tag=FIX,j=j,original=hashfile(Z/f'paired/balance/{j}.gz')))
    finally:p.close();reader.close()
    save('backtrack/bow38.gz',out)
if __name__=='__main__':
    if sys.argv[1]=='test':test()
    else:full()
