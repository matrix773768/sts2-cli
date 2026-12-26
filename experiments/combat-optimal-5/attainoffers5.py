"""How often can a lower bound at depth H be attained in H+3?
No full-combat claim for negatives. All jobs selected using prior development
certificates only. Independent witness verification remains mandatory."""
from attain5 import *
import attain5 as att,deepoffer5 as deep,genstudy5
def records():
    return {r['k']:r for r in read(DOC/'DEEP33-PROOF.json')}
def item(key):
    game,nm=key.split('-',1)
    genstudy5.DATA=deep.HERE
    f=genstudy5.conditional(deep.load_rows()[0][game],nm)
    return f,0,'nxp',['offer','arsenal','deeper33']
def plan():
    jobs=[]
    for k in ['18642','30178']:
        v=records()[k]
        for nm,(lo,hi,src,levels)in v['table'].items():
            if lo==hi:continue
            key=k+'-'+nm;f,op,ver,dirs=item(key)
            arr=[]
            for d in dirs:
                for p in (J/f'reach/{d}/{key}').glob('*/result.json'):
                    z=evidence5.norm(p)
                    if z['lo']==lo:arr.append(z)
            if not arr:continue
            first=min(arr,key=lambda z:z['depth'])
            h=first['depth'];t=h+3
            if width5(Game(f),t,0)not in (8,16)or first['floor_ms']>60000:continue
            jobs.append(dict(key=key,lower=lo,upper=hi,h=h,t=t,mass=sum(q.get(nm,0)for q in v['choices'])))
    jobs.sort(key=lambda z:-z['mass'])
    store(A/'offer.json',dict(jobs=jobs,at=now(),snap=hashfile(HOME/'attainoffers5.py')))
    print(len(jobs),now())
def go(j,n):
    att.material=item
    q=read(A/'offer.json');assert q['snap']==hashfile(HOME/'attainoffers5.py')
    for v in q['jobs'][j::n]:
        if left()<4080:return
        z=att.trial(v['key'],v['h'],v['t'],23000000,1650000)
        if z:assert z['lo']==v['lower']
def report():
    q=read(A/'offer.json')
    out=[]
    for v in q['jobs']:
        p=A/v['key']/f"{v['h']}-{v['t']}/summary.json"
        r=read(p)if p.exists()else {}
        out.append(dict(v,result=('exact'if 'exact'in r else r.get('boolean',{}).get('stop','unreached'))if r else 'untested',
            cpu_ms=r.get('cpu',0)/1e6,proof=r.get('boolean',{}).get('proof','')))
    sheet('ATTAIN-OFFERS',out);print(Counter(q['result']for q in out))
if __name__=='__main__':
    if sys.argv[1]=='plan':plan()
    if sys.argv[1]=='go':go(*map(int,sys.argv[2:]))
    if sys.argv[1]=='report':report()
