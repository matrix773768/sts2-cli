"""Reconstruct each takeover. Uses archived service v1 to check conditional moves, v35p for exact integer branches."""
from cold7 import *
import verify6
from attest7 import root
def inherited(p6,v1,alt,r,s,b,m,v,h,ss):
    a='E'if m==0 else 'J51'if m==7 else 'J173'
    assert CONF[a]==[m,b]
    j=v['J'][-1];rd=Reader(alt,r);q=root(v1,r,s,b,m)
    stats,f,keys,graph=verify6.attest(p6,alt,r,s,R6PLAN,a,j)
    assert q['idx']==j[2] and path(f['T'][0])==path(v['T'][h])
    assert [q['path'],q['l']]==next(z[2:4]for z in f['A6']if z[1]==j[2])
    # TREE-6's tuple places the turn bit at column 9, TREE-7 at 8.
    temp=dict(T=[t[:4]+[2 if t[4]==7 else t[4]]+t[5:9]+[t[8]]+t[10:]for t in v['T']])
    verify6.replayed(temp,ss,h,keys,graph)
    stats=Counter(stats)
    return dict(value=stats['policy'],resource='',worst=stats['worst'],baseline_L=stats['L'],fixed_L=stats['L'],
            low='',actual_first=v['T'][h][1]&255,tree_first=q['path']&255,initial_in_menu=1,in_menu=1,
            guarantee=stats['margin'],counts={'v1':1,'legal':stats['legal'],'state_l':stats['lower'],'state_u':stats['upper'],
                 'rows_l':stats['lower_children'],'rows_u':stats['policy_children'],'forks':stats['forks'],
                 'follow':len(ss)-h,'dealt':stats['root_rows']})
def proofs():
    z=lock();n=completed();pop=past('pool.gz');at=elapsed()
    dest=OUT/'verified'
    def worker(w,tasks):
        with ref()as alt,old.serve('v1',MODELS)as v1,pilot.serve('c')as p6,serve(TAG)as p:
            for ix in tasks:
                f=dest/f'{ix}.gz'
                if f.exists():continue
                q,r,key=sample(z,pop,ix);games=q['games'];a=get(f'cold/v{n}/{ix}.gz')
                assert a['record']==digest(destination(ix))
                records=[];cache={}
                for e in a['states']:
                    name=e['name'];arm,b,m=z['program'][name];h=e['h'];s=e['s'];v=games[name]
                    ss=[None]*h+[s]+e['after'];u=e['source']
                    assert h==take(v) and source(v)==u and list(certinfo(v))==e['claim']
                    # Cache only literally identical transcripts on this same entrance and prefix.
                    heading={'source':u,'h':h,'b':b,'m':m,'state':s,'after':e['after'],'path':old.tape(v)[h:],
                             'j':v.get('J7',[None])[-1]if u!=6 else v['J'][-1][:-1],
                             'k':v.get('K7',[]),'plan':plan7(name,z['program'][name]) if u!=6 else R6PLAN}
                    token=sha(raw(heading))
                    if token in cache:
                        d=cache[token];reuse=1
                    else:
                        reuse=0
                        try:
                            if u==6:d=inherited(p6,v1,alt,r,s,b,m,v,h,ss)
                            else:d=confirm(p,v1,alt,r,s,heading['plan'],b,m,v['J7'][-1],(v,h,ss))
                        except Exception:
                            print('certificate failure',ix,name,u,h,flush=True);raise
                        cache[token]=d
                    lo,hi,worst=e['claim'];assert F(d['value'])<=F(hi,Q) and d['worst']==worst
                    initial=name.split('-')[0]+'-B'
                    standard=games[initial]
                    if u in (1,5,6):
                        assert lo>hi and F(d['guarantee'])==F(lo-hi,Q)
                        assert (standard['T'][h][1]&255)==d['tree_first']
                    else:assert F(d['value'])==F(hi,Q)
                    records.append(dict(ix=ix,world=q['i'],k=q['k'],name=name,base=initial,enc=r['enc'],step=h,source=u,
                        paid=standard['B'][0][0]-v['B'][0][0],state=code(s),unique=token,reuse=reuse,**d))
                save(f,records)
                if ix%512==0:print(ix,elapsed()-at,watch())
    schedule(range(n),4,worker)
    counts=Counter();stats=Counter();strict=[];allrows=[]
    for ix in range(n):
        rows=get(dest/f'{ix}.gz')
        for x in rows:
            ct=x.pop('counts');totals=dict(x,**ct)
            allrows.append(totals);stats[str(x['source'])]+=1
            if not x['reuse']:counts.update(ct);stats['unique']+=1
            if x['source']in (1,5,6):strict.append(totals)
    expected=get('check/math.json')['count']
    assert expected['strict']==len(strict)and expected['exact']+len(strict)==len(allrows)
    table(OUT/'verified.csv',allrows)
    if strict:table('STRICT.csv',[{k:v for k,v in t.items()if k not in ('unique','alt_L','alt_fixed')}for t in strict])
    save('check/witness.json',dict(counts=counts,stats=stats,approved=len(allrows),strict=len(strict)));print(counts,stats)
def native():
    z=lock();c=Counter();records=[]
    with ref()as alt,old.serve('v1',MODELS)as v1,pilot.serve('c')as p6,serve(TAG)as p:
        for i,r in enumerate(group('native')):
            q=get(f'native/{i}.gz')
            for arm in ('B','D','F'):
                v=q['games'][arm]
                for ix,d in enumerate(v['decisions']):
                    a=d['ctrl'];src=a['T'][0][4];s=d['public']
                    if src not in (1,3,5,6):continue
                    decisions=v['decisions'][ix:]
                    combined=dict(T=[x['ctrl']['T'][0]for x in v['decisions']],K7=sum((y['ctrl'].get('K7',[])for y in decisions),[]),
                          J=a.get('J',[]))
                    # Native trace stores the post code in the independent physical log. Last is not a math RNG result.
                    ss=[x['public']for x in v['decisions']]
                    if src==6:
                        j=a['J'][0];stats,f,keys,gr=verify6.attest(p6,alt,r,s,R6PLAN,'E',j)
                        assert stats['worst']<d['life'] and path(f['T'][0])==d['path']
                        c['legacy']+=1;records.append([i,arm,stats]);continue
                    j=a['J7'][-1];params=exact_low()if arm=='D'else adaptive()['fast']
                    result=confirm(p,v1,alt,r,s,params,58,0,j,(combined,ix,ss))
                    assert result['worst']<d['life']
                    records.append([i,arm,result]);c.update(result['counts']);c['current']+=1
    assert len(records)==get('check/full.json').get('take',0)
    print(c);save('check/nativewitness.gz',dict(ct=c,rows=records))
if __name__=='__main__':
    for s in sys.argv[1:]:globals()[s]()
