"""Pre-appointed development roots. T originals, disabled copy, silent scan."""
from resport import *
from collections import defaultdict
DEFAULT=dict(mode='scan',style='link',detail=True,short=3,replay=2,votes=8,uses=2,delay=1,
   margin=.6,z=.2,late=.6,triple=True,flex=False,protect=False)
def development():
    t=get('roles.json')['groups']['t']
    by=defaultdict(list)
    for k in sorted(t,key=lambda k:sha(('DEV_43'+k).encode())):by[t[k]['cell']].append(t[k])
    cells=['1Elite','2Boss','1Boss','2Elite','2Normal','1Elite','1Boss','2Boss','2Normal','1Elite','1Normal','1Weak']
    cells+=['1Elite','1Boss','2Boss']*6+['2Elite','2Normal','1Boss','2Normal','1Elite','2Normal']
    rows=[by[k].pop()for k in cells]
    assert len(rows)==36==len({x['id']for x in rows})
    return rows
def ticket(r,k,label):
    return int(sha(orjson.dumps(['RES1-FRESH',label,r['id'],k]))[:15],16)+2**60
def front(y):
    z=y['result']
    return next((x[4]for x in z.get('log',[])if x[0]==0),{})
def note(y):return front(y).get('resource',{})
def package(y):return note(y).get('discovery',{}).get('package')
def strip(y):
    return [(j,t,k,n,{key:x for key,x in row.items()if key!='resource'})for j,t,k,n,row in y['result'].get('log',[])]
def equivalent(y,z):
    assert all(y['result'][k]==z['result'][k]for k in ('tape','won','settled','backend','drink','fees'))
    assert strip(y)==strip(z)
def pilot(tag,n,lane,total):
    with closing(Connection('confirm1'))as ref,closing(Connection(tag))as fork:
        for i,r in enumerate(development()[:int(n)]):
            if i%int(total)!=int(lane):continue
            file=f"pilot/{tag}/{r['id']}.gz"
            if (OUT/file).exists():continue
            runs={}
            for m in (['T','off','link']if i%2 else ['link','off','T']):
                h=ref if m=='T'else fork
                x=h.run(r,dict(rule=DEFAULT)if m=='link'else{})
                runs[m]=x
                info(r['id'],m,round(x['ns']/1e6),x['result']['settled'],note(x).get('state'),front(x).get('skip'))
            for m in ['off','link']:equivalent(runs['T'],runs[m])
            save(file,orjson.dumps(dict(r=r,runs=runs)))
def forced(z,cell,rule):
    p=package(z)
    return dict(rule=dict(rule,mode='force',early=cell[0]=='1',advice=cell[1]=='1',package=p))if p else {}
def small(tag,lane,total):
    with closing(Connection(tag))as h:smoke(tag,lane,total,h)
def smoke(tag,lane,total,h):
    for i,r in enumerate(development()[:10]):
        if i%int(total)!=int(lane):continue
        k=f"small/{tag}/{r['id']}.gz"
        if (OUT/k).exists():continue
        x=get(f"pilot/{tag}/{r['id']}.gz")['runs']['link']
        key=ticket(r,0,'smoke')
        if x:
            runs={}
            for arm in ['00','10','01','11','one']:
                opt=forced(x,arm,DEFAULT)if arm!='one'else dict(rule=dict(DEFAULT,mode='one'))
                y=h.run(r,dict(opt,ticket=key))
                runs[arm]=y
                assert {k:v for k,v in front(y).items()if k!='resource'}=={k:v for k,v in front(x).items()if k!='resource'}
                info(r['id'],arm,y['result']['settled'],note(y).get('state'),round(y['ns']/1.e6))
            if package(x):assert note(runs['one'])['discovery']==note(x)['discovery']
            a='11'if note(x).get('state')=='buy'else'00'
            equivalent(runs['one'],runs[a])
            save(k,orjson.dumps(dict(r=r,ticket=key,runs=runs)))
if __name__=='__main__':
    op,*args=sys.argv[1:]
    if op=='child':globals()[args[0]](*args[1:])
    else:lanes(int(args.pop()),'child',op,*args)
