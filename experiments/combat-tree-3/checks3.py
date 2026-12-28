"""Independent receipt from locked slots, counterfactual hidden tapes and the kit reader."""
from repair3 import *
import paired3,backup3
from statistics import mean
def blinded():
    base()
    h=Host('n1')
    tests=[]
    try:
        for i,j in [(23,2),(7,0)]:
            x=get(f'inspect2/{i}.gz')
            rr=x['results']['B'];q=rr['decisions'][j]
            for k in range(3):
                seq=h(**coords(x['r']),actions=rr['tape'][:q['at']])
                f,=h(ticket=number('hidden',i,k),init=True)
                start=h(fork='begin',audit=True)
                for key in ['board','deck','detail']:assert start[key]==f[key]==seq[-1][key]
                for cur,a,n,script,v in q['proof']['log']:
                    assert h(fork=cur,i=n,script=script,audit=True)==v
                tests.append([i,j,k,len(q['proof']['log'])])
            if i==23:
                proof=q['proof']
                s=backup3.solve(proof['tree'],'B')
                assert s['action']=='3' and abs(s['settled']-q['score'][0][3])<1e-9
                save(DOC/'TREE.json.gz',dict(mode='B',id='pilot23.2',expected=s,**proof))
    finally:h.close()
    return tests
def compare(lock):
    plan=[];pairs=[]
    for p in lock['plan']:
        g,i,j=p['group'],p['i'],p['j']
        if g=='weak':continue
        item=dict(world=p['world'],entry=p['entry'],condition=j)
        plan.append(dict(**item,group=g,index=i))
        v=merged(g,i,j)
        assert v['entry']==p['entry'] and v['key']==p['key']
        res=v['results']
        item['p_ms']=res['P']['clock']['wall']/1e6
        for a,b in [('E','old_'),('B','new_')]:
            x=res[a]
            item.update({b+k:z for k,z in dict(status='dead' if x['death']else 'win',
                settled=x['settled'],paid=x['loss'],drink=x['drink'],ms=x['clock']['wall']/1e6).items()})
        pairs.append(item)
    table('PLAN.csv',plan);table('PRIMARY.csv',pairs)
    a=paired3.audit(DOC/'PLAN.csv',DOC/'PRIMARY.csv')
    p=tab('PAIRS.csv')[0]
    assert p['panel']=='Normal' and p['old']=='E'and p['new']=='B'
    for k,n in [('settled_gain','hp'),('saved_paid_among_paired_survivors','paid'),('win_fraction_delta','win'),('extra_drinks','drug')]:
        for t,c in [('mean','mean'),('without_largest_abs','trimmed')]:
            assert abs(a[k][t]-float(p[n+'_'+c]))<1.e-10
    assert a['planned']==a['timed']==384 and not a['unresolved'] and a['over_20x']==0
    return a
def repeat():
    t=[]
    for i in range(32):
        x=get(f'repeat/{i}.json')
        assert x['entry']==get(stored('review',i))['entry']
        for a in x['order']:
            o=x['clock'][a]
            t.append(dict(i=i,entry=x['entry'],order=x['order'],arm=a,ms=o['wall']/1e6,cpu=o['cpu']/1e6,ratio=o['wall']/x['clock']['P']['wall']))
    table('SERIAL.csv',t)
    return {a:[mean(r['ms']for r in t if r['arm']==a),max(r['ratio']for r in t if r['arm']==a)]for a in 'PEBH'}
def cases():
    out=[]
    for i in [45,19]:
        for l in range(16):
            z=get(f'case1/{i}-{l}.gz')
            for k,r in z['result'].items():
                assert r['paid']==sum(max(0,x-y)for step in r['trace']for x,y in step[3])
                out.append(dict(i=i,trial=l,arm=k,hp=r['hp'],paid=r['paid'],dead=int(not r['hp']),
                    drinks=sum(s[1].startswith('DrinkPotion')for s in r['trace'])))
    table('CASES.csv',out)
def main():
    lock=check();pins()
    assert len(lock['plan'])==448
    assert not any(x['changed']for x in get('audit/price1.json'))
    assert not any(k.startswith('errors')for k in get('audit/replay1.json')['stats'])
    cases()
    z=dict(independent=compare(lock),serial=repeat(),hidden=blinded(),lock=digest(OUT/'lock.json'))
    print(z)
    save('audit/independent.json',z)
if __name__=='__main__':main()
