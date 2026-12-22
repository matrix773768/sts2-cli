"""External, read-only inventory and load test. Files here belong to this study only."""
from lab import *
from verify_release import digest
import zipfile,stat
SCOPE='sts2-assets/experiment-logs/grm-research-1/night01'
def leaves(folder):
    assert folder.resolve()==folder and not (folder.stat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT)
    for p in sorted(folder.iterdir()):
        assert not (p.lstat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT)
        if p.is_dir():yield from leaves(p)
        else:yield p
def run():
    import torch
    assert (W/SCOPE).resolve()==D and js('readback.json')['rows']==3023328
    links={};models=[];detail=[];count=Counter();size=Counter()
    verify=Counter()
    def inspect(val):
        if torch.is_tensor(val):
            if val.is_floating_point():assert torch.isfinite(val).all(),key
            return val.numel()
        if isinstance(val,dict):return sum(map(inspect,val.values()))
        if isinstance(val,(tuple,list)):return sum(map(inspect,val))
        return 0
    for i,p in enumerate(leaves(D)):
        if i%1600==0:safety()
        key=p.relative_to(D).as_posix()
        assert p.is_file()and key not in links and not key.endswith('.partial')
        k=key.split('/')[0]
        n=p.stat().st_size
        h=digest(p);links[key]=[n,h];count[k]+=1;size[k]+=n
        if p.suffix=='.pt':
            assert zipfile.is_zipfile(p)
            with zipfile.ZipFile(p) as t:assert t.testzip()is None
            net=torch.load(p,map_location='cpu',weights_only=True)
            length=inspect(net)
            assert length>0
            q=p.with_suffix('.json')
            if q.exists():
                r=js(q);assert h==r.get('sha',r.get('weights')),key
            else:assert k=='history'
            models.append(dict(item=key,sha256=h,bytes=n,scalar_entries=length,record=int(q.exists()),layout=','.join(map(str,net.keys()))))
        elif p.suffix=='.gz':
            with gzip.open(p,'rb')as f:
                while f.read(131072):pass
        elif p.suffix=='.npz':
            with zipfile.ZipFile(p)as f:assert f.testzip()is None
        elif p.suffix=='.json':js(p)
        elif p.suffix=='.jsonl':
            for t in p.read_bytes().splitlines():json.loads(t)
        elif p.suffix=='.sha':
            assert len(p.read_text().strip())==64
        elif p.suffix=='.exe':assert p.read_bytes()[:2]==b'MZ'
        else:assert key=='vault/random.key'and n==24
        verify[p.suffix]+=1
    assert len(models)==1257
    full=js('freeze.json')
    for k,h in {**full['weights'],**full['recipes']}.items():assert links[k][1]==h
    for k in sorted(count):
        detail.append(dict(area=k,files=count[k],bytes=size[k],weights=sum(m['item'].startswith(k+'/')for m in models)))
    note=dict(files=len(links),bytes=sum(size.values()),types=dict(verify),weights=len(models),model_list=table('assets-weights',models),breakdown=table('assets-areas',detail))
    note['external']=put('EXTERNAL.json.gz',dict(scope=SCOPE,files=links))
    note['compiler']=torch.__version__
    note['verifier']=fh('inventory.py')
    print(put('inventory.json',note),note,flush=True)
if __name__=='__main__':
    with job('asset-integrity'):
        state('inventory','all','external file checksums and cold loading all tensor maps',150)
        run()
        state('report','all','external inventory verified; no further changes to external data',None)
