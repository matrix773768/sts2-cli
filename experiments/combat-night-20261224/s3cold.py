"""Isolated CPU-only reopen of retained models. No episode generation or historical writes."""
from nbase import *
S=W/'storage-3'
def recover():
    a=W/'GRM-1';b=L/'grm-1/main'
    for script in ('model.py','lab.py','design.py','public.py'):
        assert fh(a/script)==read(a/'MANIFEST.json.gz')['local'][script][1]
    sys.path.insert(0,str(a))
    import model,torch,numpy as np
    torch.set_num_threads(1)
    extra=[np.ndarray,np.dtype,np._core.multiarray._reconstruct,np._core.multiarray.scalar]+[type(np.dtype(i))for i in ('int32','int64','uint32','uint64','uint8','str','bytes','int16','float16','uint16','int8','float32','float64','bool')]
    out=[]
    for x in read(a/'frozen.json')['checkpoints']:
        name=x['arm'];s=x['seed']
        k=len(x['records'])-1
        file=b/f'runs/{name}-{s}/{k:02d}.pt'
        info=file.with_suffix('.json')
        assert fh(info)==x['records'][k]
        cfg=read(info)
        assert fh(file)==cfg['pt']
        with torch.serialization.safe_globals(extra):
            v=torch.load(file,map_location='cpu',weights_only=True)
        assert v['cursor']['epoch']==k and v['cursor']['seed']==s and v['cursor']['weights']==cfg['meta']['weights']
        m=model.GRM('Small' if name=='Direct' else name,int(v['weights']['board.emb.weight'].shape[0])).cpu()
        m.load_state_dict(v['weights'],strict=True);m.eval()
        h=model.weight_sig(m)
        assert h==cfg['meta']['weights']
        out.append([name,s,k,h,fh(file)])
    print(orjson.dumps(out).decode())
def main():
    assert not (S/'closed.json').exists()
    from s3scan import seal
    d={}
    for k,py,args in [('models',H/'s3cold.py',['reopen']),('official',W/'storage-2/runtimecheck.py',[]),
                      ('grm',W/'GRM-1/verify.py',[]),('por',E/'combat-por-1-night/replicate.py',[])]:
        guard()
        x=subprocess.run([sys.executable,'-X','utf8','-B',py,*args],cwd=R,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                   timeout=550,creationflags=subprocess.CREATE_NO_WINDOW)
        if x.returncode:
            print(k,x.stderr.decode(errors='replace')[-1050:]);x.check_returncode()
        d[k]=dict(source=fh(py),output=x.stdout.decode(),error=x.stderr.decode())
        print(k,d[k]['output'][-60:],flush=True)
    assert len(orjson.loads(d['models']['output']))==21
    seal(S/'cold.json',d)
if __name__=='__main__':
    if sys.argv[1:]==['reopen']:recover()
    else:main()
