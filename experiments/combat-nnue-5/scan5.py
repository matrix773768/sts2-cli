from native5 import *
def scan(tag,shelf,lo,hi):
    p=start(tag)
    allbad={};c=Counter()
    for i in range(lo,hi):
        f=f'{shelf}/{i}.gz'
        if not (OUT/f).exists():c['absent']+=1;continue
        v=get(f)
        q=v['request'];rec=ask(p,dict(**q,scan=True))
        old=v['response']['rows'];ban={}
        if len(rec['rows'])!=len(old):
            assert 'error'in v['response']
            c['incomplete']+=len(q['points'])
            allbad[i]={'all':'incomplete'}
            continue
        for j,(p0,a,b)in enumerate(zip(q['points'],old,rec['rows'],strict=True)):
            e=a.get('error')or (b and b['error'])
            if e:ban[j]=e;c[e]+=1
            else:c['pass']+=1;c['labels']+=len(a['rows'])
        if ban:allbad[i]=ban
    save(f'scan/{shelf}-{lo}-{hi}.gz',dict(tag=tag,denied=allbad,c=c))
    print(c)
    assert close(p)==0
if __name__=='__main__':scan(*sys.argv[1:3],*map(int,sys.argv[3:]))
