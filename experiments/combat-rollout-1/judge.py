"""b7 cannot see proposed alternatives, experimental code, outcomes or the test ticket."""
from anchorsro import *
DOMAINS=dict(dev=1901,hard=1902,retest=1903,extra=1904,confirm=1905)
def book(label):
    group='retest'if label in ('confirm','retest')else 'dev' if label=='extra'else label
    rows=[]
    for r in roots(group):
        key=r['key']
        if group=='retest' or label=='extra':
            submitted=get('choices/'+label+'.json')['items'][key]
            menu=submitted['menu']
            ids=sorted(set(submitted['votes'].values()))
        else:
            e=get(original(r));menu=paths(e['s']);ids=e['pair']
        if len(ids)>1:rows.append(dict(r=r,ids=ids,menu=menu))
    rows.sort(key=lambda z:sha(raw([label,z['r']['key']])))
    for i,e in enumerate(rows):e['serial']=(0xdf<<56)+(DOMAINS[label]<<44)+(i<<28)
    info(label,len(rows),sum(len(e['ids'])for e in rows),save('judge/'+label+'/book.json',dict(at=now(),domain=DOMAINS[label],rows=rows)))
def block(label,start,n,lane,total):
    check()
    tasks=get('judge/'+label+'/book.json')['rows'];tick=time.perf_counter()
    # Put long battles first, balance using development room costs only.
    cost={'2Boss':10,'1Boss':6,'2Elite':4,'1Elite':3,'2Normal':2,'1Normal':1.5,'2Weak':1,'1Weak':1}
    loads=[0.]*int(total);route={}
    for e in sorted(tasks,key=lambda z:-cost[z['r']['cell']]*len(z['ids'])):
        i=min(range(len(loads)),key=loads.__getitem__)
        route[e['r']['key']]=i;loads[i]+=cost[e['r']['cell']]*len(e['ids'])
    count=0
    with conf(),closing(Client('judge1'))as host:
        for ix,e in enumerate(tasks):
            if (ix%int(total) if label in ['dev','hard'] else route[e['r']['key']])!=int(lane):continue
            r=e['r'];key=r['key'];name=f'judge/{label}/{key}-{int(start):04}.gz'
            if (OUT/name).exists():
                assert len(get(name)['runs'])==int(n)
                continue
            guard()
            z=host.wide(query(r),cont_ss=e['ids'],serial_ss=e['serial']+(int(start)<<12),step_d=r['idx'],roll_ss=False,n_ss=int(n))
            assert z.get('menu')==e['menu'] and z['ids']==e['ids'],str(z)[:320]
            assert len(z['runs'])==int(n)and all(len(col)==len(e['ids'])for col in z['runs'])
            save(name,orjson.dumps(z))
            count+=int(n)*len(e['ids'])
            info(label,lane,key,count,round(time.perf_counter()-tick,2))
def do(label,start,n):
    if not (OUT/f'judge/{label}/book.json').exists():book(label)
    lanes(3,'part',label,str(start),str(n))
if __name__=='__main__':
    cmd,*a=sys.argv[1:]
    if cmd=='part':block(*a)
    elif cmd=='run':do(*a)
    else:raise ValueError(cmd)
