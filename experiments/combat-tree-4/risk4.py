"""Historical finite-life forgetting probe. Only locked Act II/III world x act pairs. No new futures."""
from match4 import *
import struct
def run():
    x=lock();later={(r['i'],r['act'])for r in x['later']}
    ids=get(B/'native-registry.gz')['rows']
    cases=[];buf=[]
    for split in ['native-transfer','native-review']:
        for name in get(B/f'data/{split}/parts.json')['parts']:
            f=B/f'data/{name}.bin';m=get(B/f'data/{name}.gz')
            assert digest(f)==m['binary']==get(B/'closed.json')['private'][f'data/{name}.bin'][1]
            b=f.read_bytes();off=0
            for act,w,i,k,room,n,menu in m['meta']:
                for rank,c,_,done,death,ys,ds,pr in menu:
                    l,=struct.unpack_from('<I',b,off)
                    here=off;off+=16+8*l
                    if (i,act)not in later or not l:continue
                    assert ids[i]['role']==split[7:] and ids[i]['seed']==w and not done and len(ys)==len(ds)==24
                    cases.append([act,w,k,c,ys,ds])
                    buf.append(b[here:off])
            assert off==len(b)
    save('checks/held.bin',b''.join(buf))
    lines=[]
    for m in x['models'][:6]:
        path=Path(weights([m]))
        v=subprocess.check_output([B/'cold/cpu1/cold.exe',path,'0',OUT/'checks/held.bin'])
        for act in [2,3]:
            cells=defaultdict(list)
            for row,(a,w,k,c,y,d)in zip(v.splitlines()[:-1],cases,strict=True):
                if a!=act:continue
                price,risk=map(float,row.split())
                cells[w].append([abs(price-mean(y)),price-mean(y),mean((risk-z)**2 for z in d),risk,mean(d),abs(risk-mean(d))])
            q=[mean(mean(z[i]for z in seq)for seq in cells.values())for i in range(6)]
            lines.append(dict(model=m,act=act,worlds=len(cells),candidates=sum(map(len,cells.values())),paid_mae=q[0],bias=q[1],brier=q[2],risk=q[3],death=q[4],risk_mae=q[5]))
    table('RISK.csv',lines);print(len(cases),len(set(r['master']for r in x['later'])))
if __name__=='__main__':run()
