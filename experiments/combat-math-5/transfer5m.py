from ctx5 import *
import forge5m,timed5m
def generate():
    s=forge5m.generate();assert s.encode()==(Z5/'build/joint/code.rs').read_bytes()
    # No different public state may share a quote across mode boundaries.
    return (s.replace('fn main(){',(H5/'solo.rs').read_text()+'\nfn main(){')
        .replace('let x:Vec<u8>=words','let mut x:Vec<u8>=words')
        .replace('if x[0]!=0{base=Search::default();','''if matches!(x[36],14|15) && x[4]!=0 && x[5]!=0{x[36]=10}
        if x[0]!=0||z.model!=x[36]{base=Search::default();''')
        .replace('let v=self.direct(g,h,b,e,d);','let v=if matches!(self.model,14|15){self.solo(g,h,b,e,d)}else{self.direct(g,h,b,e,d)};')
        .replace('if self.model==12{val','if self.model==12||self.model==14{val'))
def lock():
    assert not (Z5/'new.gz').exists()
    gen5('solo',generate())
    r=dict(when=now(),head=BASE5,open=hashfile(Z5/'open.json'),panel=hashfile(Z5/'dev.gz'),src=src5(),
           programs={t:hashfile(Z5/f'build/{t}/roll.exe')for t in ('bounds','limited','joint','solo')},
           pilot={p.name:hashfile(p)for p in sorted((Z5/'pilot').glob('*.gz'))},
           plan='K1,S1 on single-enemy roots only. Otherwise stay on C1. Same forecast, x2, prices and tie order. One independent service per mode. Reject expansion of expensive regimes. 8 reserved public roots after lock. No FULL without new gain.')
    assert len(r['pilot'])==18
    print(put5('lock.json',r));put5(D5/'LOCK.json',r)
def locked():
    q=read(Z5/'lock.json')
    assert hashfile(Z5/'lock.json')==hashfile(D5/'LOCK.json') and q['open']==hashfile(Z5/'open.json')
    assert q['panel']==hashfile(Z5/'dev.gz')
    for k,h in q['src'].items():assert hashfile(H5/k)==h,k
    for k,h in q['programs'].items():assert hashfile(Z5/f'build/{k}/roll.exe')==h
    return q
def new():
    locked()
    p=Probe('g3');m=Unit('w')
    try:rows=[prepare4.prefix(p,m,r)for r in read(Z5/'open.json')['panel']]
    finally:p.close();m.close()
    put5('new.gz',rows)
    for r in rows:print(r['name'],r.get('hp'),r.get('st',[None])[0])
def run(stage,names,arms):
    timed5m.ARMS.update(K1=14,S1=15)
    timed5m.execute('solo',stage,arms,names)
def pilot():
    gen5('solo',generate())
    run('screen',timed5m.PILOT,['C1','K1','S1'])
def group(f):
    locked();rows=read(Z5/(f+'.gz'))
    run('study',[r['name']for r in rows if 'st'in r and r['name']not in timed5m.PILOT],['C1','K1','S1'])
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd in ('dev','new'):group(cmd)
    else:{'lock':lock,'pilot':pilot,'open':new}[cmd]()
