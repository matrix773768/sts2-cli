"""DEV-only conditional resolution. Pure ordered public 5-card draws, exact multiplicities, no sampled answer injection."""
from source11 import *
from data11 import answers,questions
from fractions import Fraction
from swap_f6 import paired
def keycard(c):return sig(c)
def universe(c):
    bag=[keycard(x) for x,n in c['bag']for j in range(n)]
    return Counter(itertools.permutations(bag,5))
def simple(v):
    # Independent enumeration from the public D. Vanilla Nibbit diagnostic.
    b=v['d']['board'];e=b['enemies'][0]
    assert not b['powers'] and len(b['enemies'])==1 and not e['block'] and not b['block'] and b['energy']==3
    power=dict(e['powers']);amp=9 if power.get('Vulnerable',0)>0 else 6
    legal=[]
    for n in [1,2]:
        for word in itertools.permutations(b['hand'],n):
            a=sum(c['kind']=='StrikeIronclad' for c in word)
            if a*amp<e['hp']:legal.append((a*amp,(n-a)*5,3-n))
    obs=sorted(tuple(path[1:4])for path in v['paths'])
    assert sorted(legal)==obs,(legal,obs)
    return len(legal)
def run():
    guard();h.setup()
    idx=read(H/'index.json');seq=[];panels=[];ts=time.monotonic()
    for p in sorted((W/'native/N/dev').glob('*.gz')):
        d=read(p);a=d['rows'][0]
        for t in a['cuts']:
            c=t['c'];q=t['d']
            if not q or any(c[k]for k in ('top','bottom','hand'))or not 5<=sum(n for k,n in c['bag'])<=7:continue
            if len(c['bag'])>3 or len(q['board']['hand'])!=5 or a['trail'][t['i']][0]!='EndTurn' or not answers(t)[0][0][-1]:continue
            if not all(k['kind']in ('StrikeIronclad','DefendIronclad','Bash','Anger','IronWave','Thunderclap','PommelStrike','ShrugItOff','TwinStrike')for k,n in c['bag']):continue
            seq.append((d['id'],a['tape'][:t['i']+1],c))
    with closing(Probe())as pr,closing(h.port.Paired())as obs:
        for j,(name,tape,c)in enumerate(seq):
            b=entry(idx[name]);dist=universe(c);seen={};ref=None;analytical=0;hist=Counter()
            for it in range(1400):
                key=1128000000000000+j*1900999+it*47
                trial=pr(b,tape,len(tape)-1,key)
                if not trial['cuts']:continue
                t=trial['cuts'][-1]
                if t['c']!=c or not t['d']or not answers(t)[0][0][-1]:continue
                board=t['d']['board'];word=tuple(map(keycard,board['hand']))
                if word not in dist:continue
                sig_rest=sig({k:v for k,v in board.items() if k not in ('hand','bag')})
                if ref is None:ref=sig_rest
                if ref!=sig_rest:continue
                if word in seen:
                    assert answers(t)[0]==seen[word]['answer']
                    continue
                if name=='w1861Weak' and len(tape)==3:analytical+=simple(t)
                f=paired(obs,b,tape,len(tape)-1,key)
                assert f[-1]['board']==board
                seen[word]=dict(key=key,count=dist[word],answer=answers(t)[0],item=t)
                if len(seen)==len(dist):break
            mass=sum(v['count']for v in seen.values());n=sum(dist.values())
            k=f'{name}_{len(tape)-1}'
            panels.append(dict(root=k,words=len(dist),verified=len(seen),mass=mass,n=n,trials=it+1,analytic=analytical))
            if mass==n:
                # Every ordered draw class has an independently observed native witness.
                exact=[[float(sum(Fraction(v['count'],n)*Fraction(str(v['answer'][iq][m])) for v in seen.values()))for m in range(3)]for iq in range(7)]
                store(W/'exhaustive'/(k+'.gz'),dict(root=k,tape=tape,c=c,exact=exact,support=list(seen.values())))
            print(panels[-1],flush=True)
    table('EXACT_SUPPORT',panels)
    log(H/'exhaust.json',dict(seconds=time.monotonic()-ts))
def price():
    from net11 import load,torch,pack
    torch.set_num_threads(1);m=load(read(H/'models/main_KB_110.json'))
    out=[]
    with torch.inference_mode():
        for p in sorted((W/'exhaustive').glob('*.gz')):
            z=read(p);a,b,q=[torch.from_numpy(x)for x in pack([z['c']])]
            mu,_,_,_,f,*_=m(a,b,q)
            truth=torch.tensor([z['exact']])
            revised=m(a,b,q,override=truth)[0]
            mask=m(a,b,q,mask=True)[0]
            for j,(d,h,r)in enumerate(questions(z['c'])):
                out.append(dict(root=z['root'],q=j,damage=d,block=h,energy=r,p=float(f[0,j,0]),exact=z['exact'][j][0],
                    m1=z['exact'][j][1]*15,m2=z['exact'][j][2]*225,price=float(mu[0,0])*80,replace=float(revised[0,0])*80,mask=float(mask[0,0])*80))
    table('EXACT',out)
if __name__=='__main__':globals()[sys.argv[1]]()
