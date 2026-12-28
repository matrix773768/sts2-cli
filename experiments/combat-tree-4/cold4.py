"""Rebuild PyTorch independently from the exported payload. Check both domains."""
from train4 import *
def run():
    pins();torch.set_num_threads(1)
    exe=B/'cold/cpu1/cold.exe'
    assert digest(exe)==get(B/'closed.json')['private']['cold/cpu1/cold.exe'][1]
    mat=Matrix();files=[];finite=[];keep=[]
    for tag in ['set01/0','data/nat2/000']:
        flag=tag.startswith('data')
        root=B if flag else OUT
        t=get(root/(tag+'.gz'))
        f=root/(tag+'.bin')
        assert digest(f)==t['binary'if flag else 'sha']
        n=sum(len(row[-1])+int(not flag)for row in t['meta'])
        mat.append(f,n);finite.extend([flag]*n);keep.extend(mat.sizes[-1]>0);files.append(f)
    mat.finish()
    rows=[];finite=np.array(finite);keep=np.array(keep)
    inputs=mat.inputs(np.arange(mat.total))
    for s in [51,173]:
        for a in 'FRVQJTK':
            name=f'a{a}{s}';path=OUT/'weights'/name/'model.bin'
            assert digest(path)==get(path.parent/'meta.json')['sha']
            u=Net()
            with torch.no_grad():
                d=path.read_bytes()
                w=np.frombuffer(d,'<f',offset=36).copy()
                i=0
                for p in [u.table,u.bias,u.hidden.weight.T,u.hidden.bias,u.out.weight.T,u.out.bias]:
                    k=p.numel();p.copy_(torch.tensor(w[i:i+k]).view(p.shape));i+=k
                assert i==len(w) and u.export5('full',np.ones(65536))==d
                y=u.cuda()(*inputs).cpu()
                oracle=np.stack([np.where(finite,y[:,1],y[:,0]),np.where(finite,torch.sigmoid(y[:,2]),0.)],1)
            before=elapsed()
            run=subprocess.run([exe,path,'0',*files],check=True,stdout=-1)
            t=elapsed()-before
            lines=run.stdout.splitlines();cold=[row.split()for row in lines if row.startswith(b'Z ')]
            z=np.fromstring(b' '.join(row for row in lines if not row.startswith(b'Z ')),sep=' ').reshape(-1,2)
            assert z.shape==oracle.shape and not z[~keep].any()
            assert sum(int(q[1])for q in cold)==keep.sum()
            err=np.max(np.abs(z[keep]-oracle[keep]),axis=0)
            assert err[0]<.002 and err[1]<.00002,(name,err)
            rows.append(dict(model=name,math=int((keep&~finite).sum()),finite=int((keep&finite).sum()),
                paid_max=err[0],risk_max=err[1],ns=sum(int(q[2])for q in cold)/int(keep.sum()),process_ms=t*1000,sha=digest(path)))
    mutant=bytearray(d);mutant[8]^=1;save('checks/wrong-version.bin',bytes(mutant))
    q=subprocess.run([exe,OUT/'checks/wrong-version.bin','0'],stdout=-1,stderr=-1)
    assert q.returncode and b'invalid feature version'in q.stderr
    print(rows[0],max(r['paid_max']for r in rows),max(r['risk_max']for r in rows))
    save('checks/cold.json',dict(wrong=q.returncode,stderr=q.stderr.decode(errors='replace'),exe=digest(exe)))
    table('COLD.csv',rows)
if __name__=='__main__':run()
