"""Larger decision cache. Same actual dynamics, exact key and integer order.
Only additive evidence on unresolved controlled generation combinations."""
from grand5 import *
def enhanced():
    for n in [8,16]:
        def adapt(n,mods):
            d=J/f'build/cp{n}';assert hashfile(d/'math.rs')==read(d/'meta.json')['src']
            src=(d/'math.rs').read_text('utf8')
            for a,b in [('const CACHE_LOG:u32=16;', 'const CACHE_LOG:u32=19;'),
                ('if self.saves.len()>=55000{self.saves.clear()}', 'if self.saves.len()>=290000{self.saves.retain(|k,_| k.1>2);if self.saves.len()>270000{self.saves.clear()}}')]:
                assert src.count(a)==1
                src=src.replace(a,b)
            return src
        mathbuild.generate=adapt
        mathbuild.build('rg'+str(n),n)
def go(j):
    setup2()
    names=['TearAsunder-Equilibrium','TearAsunder-Prolong','Pillage-FlashOfSteel','TearAsunder-Finesse','TearAsunder-Scrawl']
    for nm in names[j::2]:
        a,c=nm.split('-')
        f=study.context(a,c);k=study.name(a,c)
        e=J/'reach/completepairs'/k
        start=read(e/'end.json')['steps'][-1]
        tr=[]
        if start[1]=='equal':continue
        for t in (5,6,7,8):
            if t==6 and start[1]=='interval':continue
            while ram()[1]<8500000000 and left()>4950:time.sleep(7)
            if left()<=4950:return
            wid=width5(Game(f),t,0)
            if wid>16 or not wid:break
            v=layer(k,f,0,t,'relief',88000000,'relief','rg'+str(wid),4600000)
            if (e/f'{t:02}/result.json').exists()and t==5:
                q=read(e/f'{t:02}/result.json')
                for key in ['lo','up','act']:assert q['solve'][key]==v['solve'][key]
                print(k,'baseline ms',q['cpu']//10**6,'rg ms',v['cpu']//10**6,now(),flush=True)
            tr.append([t,v['status']])
            if v['status']not in ('interval','lower','feasible')or v['solve']['nodes']>72000000:break
        store(J/'reach/relief'/k/'end.json',dict(steps=tr,src=hashfile(HOME/'relief5.py'),at=now()))
if __name__=='__main__':
    if sys.argv[1]=='build':enhanced()
    if sys.argv[1]=='go':go(int(sys.argv[2]))
