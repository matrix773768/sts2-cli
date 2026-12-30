"""Development experiments with prospective finite question lists."""
from hostactive import *
ITERS=['same','restore','stop','mass','fit','state','action','joint','open','joint4','mass4','open4','shuffle4','mask4','rank']
def sampling():
    keys=get('pilot.json')['keys']
    rows=panel('t');deck=[]
    for cell,n in [('2Elite',4),('1Elite',4),('1Boss',6),('2Boss',7),('2Normal',5),('2Weak',3),('1Normal',1)]:
        have=[k for k in keys if k.split('-')[0][4:]==cell]
        opts=[k for r in rows if r['cell']==cell for k in r['keys']if k not in keys]
        deck+=have+sorted(opts,key=lambda k:sha(raw(['m2',k])))[:n-len(have)]
    assert len(deck)==len(set(deck))==30
    book=dict(at=now(),keys=deck,modes=ITERS,source=digest(OUT/'roles.json'),cut=48,tag='q1',
        pool='Freeze root + shallow catalog first. Then query top of each rule, one uniform known and one uniform blank per root. Full menus. Keep identical commitments. Early cut 12% separate.',
        eval='Score all distinct final paths with independent b7. Offline comparison excludes rank and multi. Separate select and score. Never filter by changed result.',
        select=8,score=16,seeds=[0xc9a1000000000000,0xc9a2000000000000],counts=Counter(k.split('-')[0][4:]for k in deck))
    info('pre',book['counts'],save('questions.json',book))
def scan(lane,total):
    plan=get('questions.json')
    pn.old.time=pn.Stems()
    with options('restore',True,plan['cut']),closing(Wide(plan['tag']))as host:
        for i,key in enumerate(plan['keys']):
            if i%int(total)!=int(lane):continue
            path='catalog/'+key+'.gz'
            if (OUT/path).exists():continue
            r=position('t',key)
            c=runq(host,message(r),r)
            oc=order(c['s']);rows=oc['table']if oc else []
            chosen={}
            for b in (False,True):
                ids=[v[0]for v in rows if bool(v[3][1])==b]
                if ids:chosen['blank'if b else'known']=random.Random(92051+i*2+b).choice(ids)
            save(path,orjson.dumps(dict(r=r,record=c,chosen=chosen)))
def register():
    p=get('questions.json')
    catalog={k:digest(OUT/('catalog/'+k+'.gz'))for k in p['keys']}
    info('frozen catalog',len(catalog),save('catalog.json',dict(at=now(),questions=digest(OUT/'questions.json'),sha=catalog)))
def exercise(lane,total):
    plan=get('questions.json');cat=get('catalog.json');pn.old.time=pn.Stems()
    assert cat['questions']==digest(OUT/'questions.json')
    with ExitStack()as stack:
        cache={}
        for i,k in enumerate(plan['keys']):
            if i%int(total)!=int(lane):continue
            dest=f'medium/{k}.gz'
            if (OUT/dest).exists():continue
            assert cat['sha'][k]==digest(OUT/f'catalog/{k}.gz')
            x=get(f'catalog/{k}.gz');r=x['r'];q=message(r)
            runs={'restore':x['record']}
            orderlist=[m for m in plan['modes']if m!='restore']+list(x['chosen'])
            random.Random(16803+i).shuffle(orderlist)
            for m in orderlist:
                guard()
                if m in x['chosen']:
                    with closing(Wide(plan['tag']))as fresh,options('fork:'+str(x['chosen'][m]),True,plan['cut']):
                        runs[m]=runq(fresh,q,r)
                else:
                    if m not in cache:cache[m]=stack.enter_context(closing(Wide(plan['tag'])))
                    with options(m,True,plan['cut']):runs[m]=runq(cache[m],q,r)
            for m in ['blank','known']:
                if m not in runs:runs[m]=runs['same']
            compare(runs)
            save(dest,orjson.dumps(dict(r=r,order=orderlist,runs=runs)))
            info('medium',i,k,len({z['s']['j']for z in runs.values()}))
def cost(lane,total):
    keys=get('pilot.json')['keys']
    pn.old.time=pn.Stems()
    modes=[('same',58000),('floor',1500),('reduced',16000),('more',62500),('rank',58000),('rank:16',58000),('joint4',58000),('open4',58000),('mass4',58000)]
    with ExitStack()as stack:
        hosts={m:stack.enter_context(closing(Wide('q1')))for m,_ in modes}
        for i,k in enumerate(keys):
            if i%int(total)!=int(lane):continue
            dest='calibrate/'+k+'.gz'
            if (OUT/dest).exists():continue
            r=position('t',k);q=message(r)
            names=modes.copy();random.Random(25543+i).shuffle(names)
            ans=[]
            for seq in [names,names[::-1]]:
                results={}
                for m,f in seq:
                    with options('same' if m in ('floor','reduced')else m,False,12):results[m]=runq(hosts[m],q,r,fuel=f)
                ans.append(results)
            for m,f in modes:assert project(ans[0][m]['s'])==project(ans[1][m]['s'])
            save(dest,orjson.dumps(dict(r=r,order=names,runs=ans)))
            info('clock',i,k)
if __name__=='__main__':
    task,*args=sys.argv[1:]
    if task=='tune':
        sampling()
        lanes(3,'scan')
        register()
        lanes(3,'exercise')
    elif task=='reverse':lanes(2,'cost')
    else:dict(scan=scan,register=register,exercise=exercise,cost=cost)[task](*args)
