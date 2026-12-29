"""Locate first observable disagreement. Report association, never assign causal blame from one tape."""
from book8 import *
from opening8 import opener
from itertools import zip_longest
LABEL=['one_terminal','lethal','defence','life','growth','shuffle','heavy']
def names(v):
    return v['proof'].get('binding',v['proof'].get('settlement'))['actions']
def first(v,w):
    a=v['tape'];b=w['tape']
    joint=next((k for k,(x,y)in enumerate(zip_longest(a,b))if x!=y),None)
    if joint is None:
        assert v['projection']==w['projection']and v['settled']==w['settled']
        return dict(difference='same_tape',step='',decision='',turn='',before='',x='',y='',commit='',width='')
    assert joint<min(len(a),len(b))and v['projection'][:joint+1]==w['projection'][:joint+1]
    moves=dict(step=joint,x=names(v)[joint],y=names(w)[joint])
    if 'rows'not in v:return dict(difference='math',decision='',turn='',before='',commit='',width='',**moves)
    s=joint
    while s>0 and v['rows'][s]['s'].get('committed'):s-=1
    r=v['rows'][s];q=r['s']
    if q.get('forced'):
        return dict(difference='single',decision=s,turn=r['t'],before=r['hp'],commit=0,width=1,**moves)
    prefix=b[s:]
    assert r['k'] and a[s:s+len(q['menus'][q['winner']])]==q['menus'][q['winner']]
    assert len(q['menus'][q['winner']])>joint-s
    if any(prefix[:len(t)]==t and len(t)>joint-s for t in q['menus']):group='offered_segment'
    elif any(t[:joint-s+1]==prefix[:joint-s+1]for t in q['menus']):group='offered_move'
    elif s<joint:group='inside_commit'
    else:group='missing_index'
    return dict(difference=group,decision=s,turn=r['t'],before=r['hp'],commit=joint-s,width=len(q['menus']),**moves)
def same_menu(u,k,name):
    common=0;seen=0;match=0
    for i,(r,t)in enumerate(zip(u['rows'],k['rows'])):
        assert r['k']==t['k']and r['t']==t['t']
        x=r['s'];y=t['s']
        if 'winner'in x and 'winner'in y:
            common+=1
            if x['menus']==y['menus']:
                match+=1
                if name=='R':
                    assert x['base']==y['base']and x['window'][2]==y['window'][2]
                    assert [a[:3]for a in x['q']]==[a[:3]for a in y['q']]
                    seen+=x['window'][0]!=y['window'][0]
                if x['winner']!=y['winner']:
                    base=y['base'][0];a=x['winner'];b=y['winner'];chosen,_,marks=y['window']
                    assert y['menus'][a]!=y['menus'][b]
                    weights=[sum(marks[j][2][m]for j in chosen)for m in range(7)]
                    tag=LABEL[weights.index(max(weights))]if max(weights)>0 else'none'
                    def delta(q,j):return round(q['q'][a][j]-q['q'][b][j],6)
                    return [common,match,seen],dict(t=t['t'],step=i,root_hp=t['hp'],event=tag,base=base,left=a,right=b,
                        anchor_gap=delta(y,2),left_gap=delta(x,3),right_gap=delta(y,3),candidates=len(x['menus']),
                        movement=round(delta(y,3)-delta(y,2),6),shifted=base!=b,
                        changed_actions=t['a']!=r['a'],**dict(zip(LABEL,weights)))
            elif x['menus'][x['winner']]!=y['menus'][y['winner']]:
                return [common,match,seen],None
        if t['a']!=r['a']:break
    return [common,match,seen],None
def run():
    f=locked();diff=[];roots=[];c=Counter();agg=[];stage=[]
    for i,d in enumerate(entries()):
        records={a:get(arm_file(d,a))for a in d['play'] if (OUT/arm_file(d,a)).exists()}
        z={a:q['result']for a,q in records.items()if q['status']=='FULL'}
        if not z:continue
        if 'U'not in d['play']and'T'in z:z['U']=z['T']
        meta=dict(slot=d['id'],cell=d['cell'],enc=next(v['enc']for v in records.values()if v['status']=='FULL'),donor=d['donor'])
        for a,b in [('T','P'),('K','P'),('K','U'),('K','R')]:
            if a not in z or b not in z:continue
            x=z[a];y=z[b];e=first(x,y)
            row=dict(**meta,test=a,baseline=b,rescue=int(x['won']and not y['won']),lost=int(y['won']and not x['won']),
                hp=x['settled']-y['settled'],drink=x['drink']-y['drink'],both=int(x['won']and y['won']),
                paid=x['paid']-y['paid']if x['won']and y['won']else'')
            if b=='P':
                stage.append(row|dict(opening=opener(y,x)))
            else:
                vals,r=same_menu(y,x,b)
                for k,n in zip(('joint','matched','different_allocation'),vals):c[b,k]+=n
                c[b,'pair']+=1;c[b,'changed']+=x['tape']!=y['tape']
                if r:
                    assert not (row.keys()&r.keys())
                    roots.append(row|r)
                    c[b,'pivot']+=1
            diff.append(row|e)
        if (i+1)%512==0:info('divergence',i+1)
    def stats(data,key,group):
        for a,b in sorted({(r['test'],r['baseline'])for r in data}):
            q=[v for v in data if v['test']==a and v['baseline']==b]
            for scope in ['All',*CELLS]:
                w=[r for r in q if scope=='All'or r['cell']==scope]
                for value in ['all',*sorted({r[key]for r in w})]:
                    u=[r for r in w if value=='all'or r[key]==value]
                    if not u:continue
                    shared=[r['paid']for r in u if r['both']]
                    agg.append(dict(level=group,cell=scope,test=a,baseline=b,feature=value,n=len(u),donors=len({r['donor']for r in u}),
                        rescue=sum(x['rescue']for x in u),lost=sum(x['lost']for x in u),
                        increase=sum(x['hp']>0 for x in u),decrease=sum(x['hp']<0 for x in u),hp=round(mean(x['hp']for x in u),4),
                        drinks=round(mean(x['drink']for x in u),4),both=len(shared),paid=round(mean(shared),4)if shared else''))
    stats(diff,'difference','first action mismatch');stats(stage,'opening','opening');stats(roots,'event','largest selected priority component')
    changes=[dict(baseline=b,**{k:c[b,k]for k in ('pair','joint','matched','different_allocation','changed','pivot')})for b in 'UR']
    pick=[]
    for a,b in [('T','P'),('K','P'),('K','U'),('K','R')]:
        u=[r for r in diff if (r['test'],r['baseline'])==(a,b)]
        for sign in (1,-1):
            r=sorted(u,key=lambda y:(sign*(y['lost']-y['rescue']),-sign*y['hp'],y['slot']))
            pick.extend(dict(end='gain'if sign==1 else'loss',**v)for v in r[:3])
    target=DOC/'DIVERGENCE.csv'
    if target.is_file()and target.read_bytes()!=csvbytes(agg):
        # Preserve the first draft with the raw root HP mislabelled as a difference.
        original=table(target)
        for old,new in zip(original,agg,strict=True):
            assert all(str(new[k])==v or old['level'].startswith('largest')and k in ('hp','increase','decrease')for k,v in old.items())
        save('review/first-draft.csv',target.read_bytes())
        save('review/corrected.csv',csvbytes(agg))
    else:publish('DIVERGENCE.csv',agg)
    publish('TURNS.csv',changes);publish('EXTREMES.csv',pick)
    save('work/paths2.gz',orjson.dumps(dict(diff=diff,roots=roots,opening=stage)))
    info('finished',changes)
if __name__=='__main__':run()
