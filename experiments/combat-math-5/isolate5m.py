"""Offline forced-fragment evaluation. No new decisions or paired runs."""
from ctx5 import *
from oracle5m import sequences
from timed5m import PILOT,show
def source():
    s=(Z5/'build/joint/code.rs').read_text()
    return s.replace('if kind>=20{','''if kind==10||kind==12||kind==13||kind==2{
            // Input here is post enemy phase, before second deal.
            let v=z.before(1,g,b).unwrap();
            println!("{v}");io::stdout().flush().unwrap();continue
        }
        if kind>=20{''')
def main():
    gen5('forced',source())
    u=Engine5('forced');items=[]
    try:
        for r in read(Z5/'dev.gz')+read(Z5/'new.gz'):
            name=r['name']
            if name not in PILOT+['N01']:continue
            g,h,b,e,d=roots3.state(r['st'])
            runs={k:read(Z5/(f'study/{name}-{k}.gz'if name=='N01'else f'pilot/{name}-{k}.gz'))['p']
                  for k in (('C1','K1','S1')if name=='N01'else ('C1','K','S'))}
            paths={show(p['path'])for p in runs.values()}
            if name=='976065':paths.add('D S0 S0 E')
            if name=='961382':paths.add('B1 E')
            for path,y,hand,ee,dd in sequences(g,h,e,d):
                word=' '.join(path)
                if word not in paths:continue
                paths.remove(word)
                assert path[-1]=='E'
                cost,(ng,)=rules4.end(y,dd);cost+=path.count('L')*3
                z=dict(name=name,path=word,paid=cost,guard=dd,after=' '.join(map(str,ng)))
                for k,mode in [('D2',2),('C1',10),('K',12),('S',13)]:
                    v=cost+float(u.ask(trial4.query((ng,dp.Z,b,3,0),64,r['mask'],2,mode)))
                    z[k]=v
                    ref=runs.get(k,runs.get(k+'1'))
                    if ref and show(ref['path'])==word:assert abs(ref['v']-v)<1e-9,(name,k,v,ref)
                items.append(z);print(name,word,cost,*[round(z[k],5)for k in ('D2','C1','K','S')])
            assert not paths
    finally:u.close()
    table(D5/'FORCED.csv',items)
if __name__=='__main__':main()
