from ctx5 import *
U=10**12
def proof(r,t):
    name=r['name'];p=f'bounds/{name}-{t}.gz'
    if (Z5/p).exists():return
    gate();u=Engine5('limited' if '--saturate' in sys.argv else 'bounds')
    try:
        msg=trial4.query(r['st'],r['hp'],r['mask'],t,2)
        *menu,stats=u.ask(msg).split(b'|')
    finally:u.close()
    lo,hi,*counts=map(int,stats.split());opt={}
    for line in menu:
        word,c,l,h=map(int,line.split())
        opt[trial4.show(trial4.decode(word))]=[c,l,h]
    assert len(menu)==len(opt)
    assert lo==min(x[1]for x in opt.values()) and hi==min(x[2]for x in opt.values())
    print(name,t,counts,lo/U,hi/U,len(menu),[k for k,v in opt.items()if v[1]<=hi][:8],flush=True)
    put5(p,dict(id=name,root=r['public'],t=t,scale=U,lo=lo,hi=hi,options=opt,stats=counts))
def main():
    gen5('bounds',chain4.chain_src().split('fn cost(g:G)')[0]+(H5/'bounds.rs').read_text())
    data={r['name']:r for p in ('dev.gz','new.gz')if (Z5/p).exists() for r in read(Z5/p)if 'st'in r}
    if '--saturate'in sys.argv:
        src=(Z5/'build/bounds/code.rs').read_text()
        gen5('limited',src.replace('assert!(self.menus.len()<1_000_000);','').replace('self.menus.insert(key,m.clone());','if self.menus.len()<1_600_000{self.menus.insert(key,m.clone());}'))
    for s in sys.argv[1:]:
        if s=='--saturate':continue
        name,t=s.split('-');proof(data[name],int(t))
if __name__=='__main__':main()
