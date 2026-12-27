"""Readable projections from the independently cross-checked public trees."""
from main_tree import *
from fractions import Fraction
CAT={'4658':['Strike','Defend','Bash','Bane','EvilEye','SetupStrike','DingyDagger'],
     '30210':['Strike','Strike+','Defend','Bash','Bane','Dismantle','Tremble','Unrelenting+','FightMe']}
def hand(rank,num):
    slots=num.to_bytes(16,'little')
    return ' '.join(CAT[rank][i]+(f'*{n}' if n>1 else '') for i,n in enumerate(slots) if n)
def frag(f):return pathof([0]+f)
def trees():
    detail=[];menu=[];levels=[]
    for k in CAT:
        x=get(f'proofs/{k}-D2.gz')
        r=next(r for r in pilot() if r['rank']==k)
        nodes={a[0]:a for a in x['N']}
        cards={a[0]:hand(k,a[1]) for a in x['P']}
        actions=defaultdict(list)
        for f in x['F']:actions[f[0]].append(f)
        law=defaultdict(Fraction);ended={}
        for ob in get(f'proofs/{k}-observer.gz'):
            if ob['S'][0][0]!=nodes[0][3] or 'O' not in ob:continue
            for j,c,n,d,bill,win,*s in ob['O']:
                law[j,c]+=Fraction(n,d)
                if win:ended[j,c]=hand(k,s[0])
            break
        for a in actions[0]:
            j=a[1]
            s=dict(rank=k,j=j,current=cards[0],fragment=frag(a),spent=a[4],**{f'D{z[0]}':z[2+j]/1e9 for z in x['S']})
            for name in ('W0','W15','C640','R640'):s[name]=get(f'proofs/{k}-{name}.gz')['S'][-1][2+j]/1e9
            menu.append(s)
        for j in [0,3]:
            evidence=[]
            for i,a,t,c,p,fee,*_ in x['O']:
                if i or j!=a:continue
                prob=law[j,c]
                assert abs(prob*10**12-p)<=1 and ((j,c) in ended)==(t<0)
                if t<0:
                    evidence.append(dict(rank=k,j=j,child=t,public=c,observed=ended[j,c],prob=str(prob),toll=fee/1e9,
                          reply1="win",c1=0,value1=0,reply2="win",c2=0,value2=0,delta=0,all_replies="win"))
                    continue
                choices=actions[t];lo=min(choices,key=lambda x:x[8]);hi=choices[nodes[t][2]]
                record=dict(rank=k,j=j,child=t,public=c,observed=cards[t],prob=str(prob),toll=fee/1e9,
                     reply1=frag(lo),c1=lo[4],value1=lo[8]/1e9,reply2=frag(hi),c2=hi[4],value2=hi[10]/1e9,
                     delta=float(prob)*(hi[10]-lo[8])/1e9,all_replies=' | '.join(f'{frag(f)} ({f[8]/1e9:.6f} -> {f[10]/1e9:.6f})' for f in choices))
                evidence.append(record)
            assert sum(Fraction(z['prob']) for z in evidence)==1
            for d in (1,2):
                price=actions[0][j][4]+sum(float(Fraction(z['prob']))*(z['toll']+z[f'value{d}']) for z in evidence)
                assert abs(price-x['S'][d][2+j]/1e9)<2e-9
            detail.extend(evidence)
        for a in ['G1','D1','U640','C640','R640','E2','A2','T']:
            path='scout' if a in ['C640','R640','U640','D1'] else 'pilot'
            b=get(f'{path}/{k}-{a}.gz')
            assert b['salt']==number('scout-tree',r['key'])
            levels.append(dict(rank=k,a=a,ix=b['steps'][0][2],paid=b['paid'],won=b['won'],trace=' / '.join(pathof(q) for q in b['steps'])))
    table('BRANCHES.csv',detail);table('BACKUP.csv',menu);table('PILOT_TRACE.csv',levels)
def native_trace():
    rows=[]
    for i,r in enumerate(roster()[:10],1):
        cold=get(f'cold/native/{i}.gz')['results'];src=get(f'native/{i}.gz')['results']
        for arm,name in NATIVE.items():
            v=src[arm];seq=cold[arm]['acts'];j=0
            for m,q in enumerate(v.get('quotes',[dict(path=v['tape'])])):
                n=len(q['path'])
                rows.append(dict(rank=r['rank'],arm=name,fragment=m,state=q.get('state',''),chosen=q.get('j',''),
                     quote=q['quote']/1e9 if q.get('auto') and 'quote' in q else None,step=j,paid=sum(v['bills'][j:j+n]),
                     actions=' '.join(seq[j:j+n]),total=v['loss']))
                j+=n
            assert j==len(seq)
    table('NATIVE_TRACE.csv',rows)
if __name__=='__main__':
    for arg in sys.argv[1:]:globals()[arg]()
