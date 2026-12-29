"""Diagnostic on joint starts only. P is an observed reference, never an oracle or fallback."""
from pairs8 import *
from plan8 import CELLS
import re
def bind(first,i):
    menu=first['menu']
    s=menu[i]
    if s.startswith('PlayCard'):
        j=int(re.search(r'hand_idx: (\d+)',s).group(1))
        c=first['board']['hand'][j]
        return ('card',raw(c),s.split('target: ')[1])
    return ('other',s)
def opener(p,e):
    if 'rows'not in e:return 'math'
    s=e['rows'][0]['s'];first=e['entry']['first'];v=p['tape'];a=v[0]
    if 'menus'not in s:
        assert s['forced']and a==e['tape'][0]
        return 'forced'
    m=s['menus'];used=m[s['winner']];b=bind(first,a)
    def match(route):
        return len(route)<=len(v)and v[:len(route)]==route
    if match(used):return 'same_route'
    if any(map(match,m)):return 'offered_route'
    if a==used[0]:return 'same_first'
    if any(a==q[0]for q in m):return 'offered_first'
    if any(b==bind(first,q[0])for q in m):return 'matching_card'
    return 'unseen_first'
def summary(rows,labels):
    out=[]
    for cell in ['All',*CELLS]:
        group=[x for x in rows if cell=='All'or x['cell']==cell]
        if not group:continue
        for k in labels:
            if not any(k in x for x in group):continue
            eligible=[x for x in group if k in x]
            counts=Counter(x[k]for x in eligible)
            for g in ['All',*sorted(counts)]:
                u=[x for x in eligible if g=='All'or x[k]==g]
                out.append(dict(cell=cell,arm=k,opening=g,n=len(u),donors=len({x['donor']for x in u}),
                                fraction=round(len(u)/len(eligible),5),rescue=sum(x[k+'_win']>0 for x in u),
                                lost=sum(x[k+'_win']<0 for x in u),hp=round(mean(x[k+'_hp']for x in u),4),
                                paid_shared=clean(mean(a)if(a:=[x[k+'_paid']for x in u if x[k+'_paid']is not None])else math.nan)))
    return out
def fields(arms):
    p=arms['P']
    r={}
    for k,x in arms.items():
        if k=='P'or'gap'in x:continue
        assert p['projection'][0]==x['projection'][0]
        r[k]=opener(p,x)
        r[k+'_win']=int(x['won'])-int(p['won'])
        r[k+'_hp']=x['settled']-p['settled']
        r[k+'_paid']=x['paid']-p['paid']if x['won']and p['won']else None
    return r
def context(label):
    path=f'study/{label}'
    q=get(path+'/study.json')
    assert q['access']=='DEV'
    for cell,j,i,u in q['targets']:
        r=get(f'{path}/{cell}/{j:04}.gz')
        assert [i,u]==r['pos']
        yield cell,j,r
def analyze(label,selected):
    data=[];gaps=[];candidates=set()
    full=[]
    for cell,j,r in context(label):
        arms=r['arms']
        gaps+=[dict(cell=cell,index=j,enc=r['enc'],arm=k,why=z['gap'])for k,z in arms.items()if'gap'in z]
        if any('gap'in z for z in arms.values()):continue
        candidates.update(arms)
        row=dict(cell=cell,index=j,enc=r['enc'],donor=r['donor'])
        if 'P'in arms:data.append(row|fields(arms))
        full.append((cell,r['donor'],{k:tip(v)for k,v in arms.items()}))
    if data:
        sums=summary(data,sorted(candidates-{'P'}))
        for r in sums:
            if r['cell']=='All'and r['arm']==selected:print(r['opening'],r['n'],r['rescue'],r['lost'],r['hp'])
        publish(label.upper()+'_FIRST.csv',sums)
    pairs=[];summ=[]
    for scope in ['All',*CELLS]:
        pool=[(u,v)for c,u,v in full if scope=='All'or c==scope]
        if not pool:continue
        for a in sorted(candidates):
            vals=[z[a]for _,z in pool]
            ticks=[x['whole']/1e6 for x in vals]
            summ.append(dict(cell=scope,arm=a,n=len(vals),gaps=sum(x['arm']==a and scope in ('All',x['cell'])for x in gaps),
                donors=len(set(u for u,_ in pool)),won=sum(x['won']for x in vals),hp=round(mean(x['settled']for x in vals),4),
                paid=round(mean(x['paid']for x in vals),4),drink=round(mean(x['drink']for x in vals),5),
                mean_ms=round(mean(ticks),4),p95_ms=round(pct(ticks),4),max_ms=round(max(ticks),4)))
            for b in sorted(candidates&{'U','R','P',selected}):
                if a==b or a!='E'and b not in ('U',selected,'P'):continue
                q=combat([(d,v[a],v[b])for d,v in pool],count=4999 if scope=='All'else 1999)
                pairs.append(dict(cell=scope,arm=a,baseline=b,**q))
    for x in summ:
        if x['cell']=='All':print(*[x[k]for k in ('arm','n','gaps','won','hp','drink','mean_ms')])
    publish(label.upper()+'_DEV.csv',summ);publish(label.upper()+'_DEV_PAIRS.csv',pairs)
    if gaps:publish(label.upper()+'_DEV_GAPS.csv',gaps)
if __name__=='__main__':analyze(*sys.argv[1:])
