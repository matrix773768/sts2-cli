"""A single-target nested autoattack fixture plus coverage ledger."""
from passport import *
def nested(f):
    from hardships import begin
    projectors()
    return begin(f,lambda f:restricted(f,'nested'))
def test(tag='v20',dst='hammer'):
    suite({'Leaf':land(3,0,0),'B':land(3,30000)},tag,dst,['23_7'],entry=nested)
def control(dst='hammer/control.gz',label='v20'):
    from life8 import Life
    from hardrun import NF
    w=projectors()
    with service(label)as h,observe(label)as u,closing(Life())as pr:
        r=fresh()['23_7']
        v=dict(ok=False,control='play first affordable Hellraiser',build=label)
        game=[]
        def enter(f):
            game.append(nested(f))
            return game[-1]
        def act(h,r,s,a,limit):
            j=1+4*game[0].names.index('HellraiserCard')
            if s[27]==0 and j in u.menu(game[0],s):
                cost,draw,turn,d,rows=u.step(game[0],s,j)
                return {'D':[[{'word':j,'length':1,'fee':cost,'draw':draw,'turn':turn}.get(k,0)for k in NF]],'F':[]}
            return quote2(h,r,land(3,0,0),32,s)
        try:tested(r,pr,h,u,'exercise',0,v,act,enter)
        except (ValueError,KeyError,TypeError,OverflowError,IndexError,AssertionError,RuntimeError,AttributeError,ZeroDivisionError,BrokenPipeError) as e:
            v['error']=exc(e);v['trace']=traceback.format_exc()[-1400:]
        save(dst,v)
        print(v['ok'],len(v['steps']),v.get('paid'),v.get('error'),sum(t['s'][165]>0 for t in v['steps']))
def count():
    rows=[]
    first=set()
    import csv
    with (DOC/'EXT-CARDS.csv').open(encoding='utf-8-sig')as f:
        for r in csv.DictReader(f):first.add(r['key'])
    for k in get('capsules/lock.json')['keys']:
        v=get('capsules/'+k+'-D.gz')
        r=get('newdom/'+k+'.gz');a=get('coinsDEV/'+k+'-D.gz')
        items=sorted(set(r['frame']['board']['potions'])&set(ITEMS))
        actions=v.get('steps',[])
        deals=[j['law']for j in actions if j.get('law')]
        assert len(deals)<=1
        for d,n,*w in deals:assert len(w)==2*n and sum(w[1::2])==d
        gate=any(t['s'][27]==18 and t['a']!=101 for t in actions)
        free=any(t['a']in(88,89,90,93,120)for t in actions)
        if v['ok']:assert k not in first and r['phase']=='development'
        rows.append(dict(key=k,donor=r['donor'][:16],room=r['room'],type='+'.join(items),old_gate='+'.join(r['issues']),
            v18=int(a['ok']),v18_error=a.get('error',''),v19=int(v['ok']),v19_error=v.get('error',''),
            steps=len(actions),turns=v.get('turns'),paid=v.get('paid'),won=int(v.get('won',0)),reveal=len(deals),pick=int(gate),play=int(free),tickets=sum(x[0]for x in deals),after=sum(x[1]for x in deals)))
    out=[]
    for group in sorted(set((t['room'],t['type']) for t in rows)|{('all','all')}):
        sel=[t for t in rows if group==('all','all') or (t['room'],t['type'])==group]
        valid=[t for t in sel if t['v19']]
        z=dict(room=group[0],catalogue=group[1],openings=len(sel),donor=len({t['donor']for t in valid}),v18=sum(t['v18']for t in sel),complete=len(valid),
            **{q:sum(t[q]for t in valid)for q in ('steps','paid','won','reveal','pick','play','tickets','after')})
        print(*z.values());out.append(z)
    table('CAPSULES.csv',rows)
    table('CAPSULE-COUNTS.csv',out)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
