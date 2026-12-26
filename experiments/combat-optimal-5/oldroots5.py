"""Cold regression on the complete pre-deal distribution at old, exact ordered HP roots."""
from proof5 import *
def run(ver,tag,keys,limit=160000000,cap=1150000,max_sec=3600):
    lab=Probe()
    out=[];t0=time.monotonic()
    for a in keys:
        for i in ORDER:
            if time.monotonic()-t0>max_sec or left()<3100:break
            s=next(masters('development'))
            f=lab.start(seed(s,i,a));g=Game(f)
            root=rid(origin(i,a,f))
            [old]=[row for row in spec.read(D/'ROOTS.csv')if int(row['a'])==a and row['root']==root]
            assert old['upper']==old['lower']
            t=int(old['t']);name=f'{i}-{a}'
            v=certify(ver,tag,name,f,t,1,limit,cap,rcap=2400000)
            q=v['primary']
            if 'lo'in q:assert q['lo']==q['up']==old['upper'],(name,q,old)
            meta=dict(root=root,want=old['lower'],i=i,a=a,master=s,version=ver,tag=tag,cert=name,status=v['status'])
            store(f'oldroots/{tag}/{name}.json',meta);out.append(meta)
            print(name,v['status'],q.get('nodes',q.get('stop')),round(v['wall']/1e9,2),v['peak']//1000000,now(),flush=True)
    lab.close();return out
if __name__=='__main__':run(sys.argv[1],sys.argv[2],list(map(int,sys.argv[3:])))
