"""Independent pass over raw columns and original native settlement receipts."""
from panelro import *
from reviewro import audit,verify_result
import verifyss,copy,csv
def table(name):return list(csv.DictReader((DOC/(name+'.csv')).read_text('utf8-sig').splitlines()))
def recompute():
    z=get('freeze.json')
    seal=get('choices/retest.json');book=get('judge/retest/book.json')
    assert book['at']>=seal['at']>=z['at'] and book['domain']==1903
    roots_={r['key']:r for r in roots('retest')}
    assert roots_.keys()==seal['items'].keys()and len(roots_)==80
    known={e['r']['key']:e for e in book['rows']}
    assert len(known)==len(book['rows'])
    assert known.keys()=={k for k,x in seal['items'].items()if len(set(x['votes'].values()))>1}
    domains=set()
    for group in ['dev','hard','dispute','extra','retest']:
        b=get('judge/'+group+'/book.json')
        assert b['domain'] not in domains;domains.add(b['domain'])
        for i,e in enumerate(b['rows']):
            assert e['serial']==(0xdf<<56)|(b['domain']<<44)|(i<<28)
    streams=[]
    for i,n in enumerate([24,48,64]):
        x={0xb185ef235b0479ab^(i*4451)^(j*9973)^k for j in range(n)for k in range(128)}
        assert len(x)==n*128 and all(not x&y for y in streams)
        streams.append(x)
    assert len({0xea,0xdf,0xec,0xa7,0xb1})==5
    score={};tot=Counter()
    for key,r in roots_.items():
        pair=seal['items'][key];votes=pair['votes']
        assert set(votes)==set(z['methods'])
        orig='path/retest/'+key+'.gz'
        rep=get('repeat/'+key+'.json')
        assert digest(OUT/orig)==rep['source']==seal['records'][orig]
        x=get(orig)
        for m,slot in votes.items():
            rec=x['runs'][m]
            assert slot==rec['s']['j']==rep['logs'][m]['slot']
            assert pair['menu']==[v[0]for v in rec['s']['menu']]
            assert pair['menu'][slot][0]==rec['a']==rep['logs'][m]['first']
            audit(rec['s'],z['methods'][m],tot)
            tot.update(repeated=1)
        if key not in known:continue
        e=known[key]
        y=get(f'judge/retest/{key}-0000.gz')
        assert y['ids']==sorted(set(votes.values()))and y['menu']==pair['menu']
        assert e['serial']==y['start']and not y['roll']
        assert len(y['runs'])==16
        rep2=get('back/'+key+'.gz')
        assert rep2['z']['ids']==y['ids'][::-1]and rep2['z']['menu']==y['menu']
        for k,row in enumerate(y['runs']):
            assert len(row)==len(y['ids'])
            for j,w in zip(y['ids'],row):
                h,paid,acts,decisions,draw,pots,token,ns,trace=w
                assert type(h)==int and 0<=h<=255 and paid>=0 and 1<=decisions<=160 and 0<=draw<4096 and ns>0
                assert acts>=decisions and not trace
                score[key,k,j]=h
                tot.update(raw=1,actions=acts)
            if k==rep2['k']:
                assert y['start']+(k<<12)==rep2['z']['start']
                for t,b in zip(rep2['z']['runs'][0],row[::-1],strict=True):
                    assert t[:7]==b[:7]
                    tot.update(b7_repeat=1)
    changes=defaultdict2()
    for row in table('ROOT_DIFF'):
        key=row['key'];a=row['method'];b=row['ref']
        votes=seal['items'][key]['votes']
        def U(k,m):
            h=score[key,k,votes[m]]
            return h+48 if h else 0
        diff=[U(k,a)-U(k,b)for k in range(16)] if votes[a]!=votes[b]else [0]*16
        assert abs(sum(diff)/16.-float(row['du']))<1.e-6
        assert abs(statistics.stdev(diff)/4.-float(row['se']))<1.e-6
        changes[a,b].append(sum(diff)/16.)
    for t in table('FIRST'):
        if t['stratum']!='all':continue
        src=changes[t['method'],t['ref']]
        assert len(src)==80 and abs(sum(src)/80.-float(t['avg']))<1.e-6
    assert not tot['unsettled']
    return dict(stats=tot,disagreements=len(known),domains=sorted(domains))
def defaultdict2():
    from collections import defaultdict
    return defaultdict(list)
def combats():
    methods=set(get('freeze.json')['native'])
    times=defaultdict2();hpvals=defaultdict2()
    raw={(v['id'],v['method']):v for v in table('COMBAT')}
    assert len(raw)==40*len(methods)
    c=Counter()
    for r in entries('retest'):
        key=r['id'];file='native/live/'+key+'.gz'
        q=get(file);recheck=get('cold/live/'+key+'.json')
        assert recheck['evidence']==digest(OUT/file)and set(q['runs'])==methods==set(recheck['results'])
        assert q['receipt']==digest(OUT/'freeze.json')
        paid={}
        for m,z in q['runs'].items():
            assert z['status']=='complete'
            u=z['result'];full=recheck['results'][m]
            assert u['won']==full['win']==bool(u['settled'])and u['settled']==full['hp']
            assert sum(u['fees'])==full['paid']==u['paid']
            t=raw[key,m]
            assert abs(float(t['ms'])*1e6-z['ns'])<1
            assert int(t['win'])==int(u['won']) and int(t['hp'])==u['settled'] and int(t['pot'])==u['drink']
            times[m].append(z['ns']/1e6)
            paid[m]=u['settled']
            if m!='P':assert abs(float(t['vsP'])-z['ns']/q['runs']['P']['ns'])<1.e-6
            c.update(full=1,commands=len(u['tape']))
        for a in methods:
            for b in methods:
                hpvals[a,b].append(paid[a]-paid[b])
    for z in table('ONLINE'):
        if z['group']=='all':
            d=hpvals[z['method'],z['ref']]
            assert abs(sum(d)/len(d)-float(z['avg']))<1.e-6 and int(z['worst'])==min(d)
    for z in table('COST'):
        d=sorted(times[z['method']])
        assert abs(sum(d)/len(d)-float(z['ms']))<1.e-6 and abs(max(d)-float(z['max_ms']))<1.e-6
        assert abs((d[37]*.95+d[38]*.05)-float(z['p95']))<1.e-6
    return c
def tamper():
    tests=[]
    def reject(name,op):
        try:op()
        except (AssertionError,ValueError):tests.append(name);return
        raise AssertionError('accepted '+name)
    for label,m,kind in [('levels','A','mass'),('devfit','target','points'),('devfit','order','duplicate'),
                         ('devfit','G','choice'),('devfit','rank0','cache')]:
        for f in (OUT/'path'/label).glob('*.gz'):
            x=read(f);s=x['runs'][m]['s'];d=s.get('detail')or {}
            if kind=='mass':
                law=next((l for p,l in d['proof']if l),None)
                if not law:continue
                law[0][1]=law[0][0]+.01
            if kind in ('points','duplicate','choice'):
                if not d.get('book'):continue
                if kind=='points':d['weight'][0]+=1
                if kind=='duplicate':d['book'][1][0]=0
                if kind=='choice':s['j']=(s['j']+1)%len(s['menu'])
            if kind=='cache':
                if not isinstance(s['ss'],dict):continue
                s['ss']['cached']=-1
            reject(kind,lambda:audit(s,x['methods'][m],Counter()));break
    raw=get('native/live/'+entries('retest')[0]['id']+'.gz')['runs']['target']['result']
    for k in ('hp','fee','action'):
        y=copy.deepcopy(raw)
        if k=='hp':y['settled']+=1
        if k=='fee':y['fees'][0]+=1
        if k=='action':y['rows'][0]['a']+=1
        reject(k,lambda:verify_result(y,get('freeze.json')['methods']['target'],Counter()))
    assert len(tests)==8
    return tests
if __name__=='__main__':
    check()
    a=dict(at=now(),freeze=digest(OUT/'freeze.json'),roots=recompute(),native=combats(),tamper=tamper())
    info(a,save('audit.json',a))
