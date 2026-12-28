from samples5 import *
def compile_cold(tag):
    d=OUT/'cold'/tag
    for n in ['definitions5','facts5','online5']:save(d/(n+'.rs'),(HOME/(n+'.rs')).read_bytes())
    save(d/'cold.rs',b'''#![allow(dead_code)]
mod facts5;mod definitions5;mod online5;
fn main(){
    let args:Vec<_>=std::env::args().collect();
    let reader=online5::Reader5::open(&args[1]);
    for f in args[3..].iter(){online5::read_frames(&reader,f,&args[2]=="1")}
}
''')
    compile5(d,'load',['cold.rs','-o','cold.exe'])
def reader(tag,name,sets,mask=0):
    d=OUT/'cold'/tag
    paths=[];meta=[]
    w=OUT/'weights'/name/'model.bin'
    assert digest(w)==get(w.parent/'meta.json')['sha']
    for src in sets.split(','):
        for part in get(f'data/{src}/parts.json')['parts']:
            paths.append(OUT/'data'/(part+'.bin'))
            meta+=get('data/'+part+'.gz')['meta']
    lines=[];n=dt=0
    for j in range(0,len(paths),24):
        res=subprocess.run([d/'cold.exe',w,str(mask),*paths[j:j+24]],stdout=-1,check=True)
        for l in res.stdout.splitlines():
            if l.startswith(b'Z '):
                _,a,b=l.split();n+=int(a);dt+=int(b)
            else:lines.append(l)
    y=np.fromstring(b' '.join(lines),sep=' ').reshape(-1,2)
    assert len(y)==sum(len(r[-1])for r in meta)
    return y,meta,n,dt
def compare(tag,name):
    d=OUT/'cold'/tag
    m=get(f'weights/{name}/meta.json')
    y,meta,n,dt=reader(tag,name,m['test'])
    oracle=np.frombuffer(gzip.decompress((OUT/'weights'/name/'pred.gz').read_bytes()),'<f').reshape(-1,3)
    mask=np.array([not a[3] for r in meta for a in r[-1]])
    assert mask.sum()==n and not y[~mask].any()
    err=np.max(abs(oracle[mask,:2]-y[mask,:]),0)
    print(name,n,dt/n,err)
    assert err[0]<.002 and err[1]<.00002
    w=bytearray((OUT/'weights'/name/'model.bin').read_bytes())
    w[8]^=1
    p=d/(name+'-wrong.bin');save(p,bytes(w))
    t=subprocess.run([d/'cold.exe',p,'0'],stdout=-1,stderr=-1)
    assert t.returncode and b'invalid feature version'in t.stderr
    save(d/(name+'.json'),dict(n=n,ns=dt,maxdiff=err.tolist(),negative=t.returncode,exe=digest(d/'cold.exe')))
if __name__=='__main__':
    tag=sys.argv[1]
    if not (OUT/'cold'/tag/'cold.exe').exists():compile_cold(tag)
    for a in sys.argv[2:]:compare(tag,a)
