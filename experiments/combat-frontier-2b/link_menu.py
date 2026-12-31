"""Evaluate three frozen public cost functions on the complete observed T menus."""
from return_lab import *
import inspect
from swap import loadq,vector,result,peak
BASE=W/'pipeline'
ARCS=['D21','D00','F00']
def code():
    return once(source(),'fn main(){','fn earlier(){')+'\n'+(X/'pipeline.rs').read_text('utf8')+'\nfn main(){pipeline()}\n'
def compile_menu():
    safe()
    BASE.mkdir(exist_ok=True)
    temp=BASE/'study.rs'
    if not temp.exists():temp.write_bytes(code().encode())
    assert temp.read_bytes()==code().encode()
    env=dict(vars(instrument),ready=safe,W=A,BASE=BASE)
    exec(once(inspect.getsource(instrument.build),'exe=W/','exe=BASE/'),env)
    if not (BASE/'study.exe').exists():env['build']('study',temp)
def register():
    add=[DOC/'PIPELINE.md',DOC/'LOCK-ORDER.json',DOC/'LOCK-RETURN.json',BASE/'study.exe',BASE/'study.rs']
    assert (BASE/'study.rs').read_bytes()==code().encode()
    add.extend(result(a).with_suffix('.ok')for a in CELLS)
    stamp('LOCK-PIPELINE',dict(pairs=CELLS,arms=ARCS,development=True,uniform_columns=[18,48],rule='PIPELINE.md'),add)
def cases(a):
    h,states=loadq(a);idx={}
    for s,m,num,z,off,j,w,c,dead,opts,planned in h['events']:
        if m!='T':continue
        assert w in opts and z==states[j][0]
        it=idx.setdefault(j,[w,opts,planned,[]])
        assert it[:3]==[w,opts,planned]
        it[3].append([s,num])
    return states,idx
def bind(seed,a,arm,st,menu,words,planned,p):
    p.stdin.write((' '.join(map(str,(seed,*st,*words)))+'\n').encode());p.stdin.flush()
    raw=p.stdout.readline().split()
    if not raw:raise ValueError((a,arm,st,words,p.poll()))
    assert len(raw)==len(words)*70+5
    best=int(raw[0]);low=float(raw[1])
    if arm=='D21':assert best==planned
    assert best in menu
    q=[]
    for i,u in enumerate(words):
        w,c,d,v,*sim=raw[2+i*70:2+(i+1)*70]
        assert int(w)==u and menu[u][0]==int(c)
        assert float(v)+1e-8>=float(menu[u][1]),(float(v),float(menu[u][1]))
        q.append([u,int(c),float(d),float(v),list(map(int,sim))])
    return [best,low,q,list(map(int,raw[-3:]))]
def run(a,arm,small=0):
    safe()
    dest=BASE/f'{arm}-{a}.gz'
    ok=dest.with_suffix('.ok')
    if not small:
        h=read(DOC/'LOCK-PIPELINE.json')['hashes']
        for p in (BASE/'study.exe',result(a).with_suffix('.ok')):
            assert h[p.relative_to(R.parent).as_posix()]==digest(p)
        if ok.exists():assert read(ok)['sha']==digest(dest);return
    t=time.perf_counter();states,codes=cases(a)
    ids=sorted(codes,key=lambda j:(states[j][0],j))
    if small:ids=ids[:small]
    lo=0;high=0;data=[];cache=[]
    while lo<len(ids):
        with subprocess.Popen([BASE/'study.exe',str(a),arm],stdin=-1,stdout=-1)as p:
            try:
                for i in range(lo,len(ids)):
                    if i%25==0:safe(False)
                    j=ids[i];turn,st,t0,V,_,menu=states[j]
                    w,opts,planned,events=codes[j]
                    seed=(1<<40)+(a<<32)+(j<<10)
                    entry=bind(seed,a,arm,vector(turn,st),menu,opts,planned,p)
                    item=[j,seed,entry]
                    data.append(item)
                    high=max(high,peak(p));assert high<5.5e9
                    if i%400==0:print(a,arm,i,len(ids),entry[-1],round(high/1e9,2),round(time.perf_counter()-t,1),flush=True)
                    lo=i+1
                    if high>3.8e9 and peak(p)>3.8e9:break
            finally:p.stdin.close()
            assert p.wait()==0
        cache.append((lo,item[-1][-1]))
        if now()>=HAND:return
    meta=dict(a=a,arm=arm,n=len(ids),high=high,cache=cache,seconds=time.perf_counter()-t,menus=sum(len(codes[j][1])for j in ids))
    print(meta,flush=True)
    if not small:
        with gzip.open(dest,'xb',compresslevel=2)as f:f.write(orjson.dumps(data))
        dump(ok,dict(meta,sha=digest(dest),Q=digest(result(a))))
def batch():
    for a in CELLS:
        for m in ARCS:
            while ram()<8e9:safe(False);time.sleep(45)
            if now()>=HAND:return
            run(a,m)
if __name__=='__main__':
    if sys.argv[1]=='prepare':compile_menu()
    elif sys.argv[1]=='lock':register()
    elif sys.argv[1]=='batch':batch()
    else:run(int(sys.argv[1]),sys.argv[2],int(sys.argv[3]))
