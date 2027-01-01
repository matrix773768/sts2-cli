"""Independent restoration per backward pass. No gradient differencing to manufacture ONLY."""
from learn121 import *
def tensor_digest(tensors):
    h=hashlib.sha256()
    for t in tensors:h.update(t.detach().cpu().numpy().tobytes())
    return h.hexdigest()
def aligned(m):
    return torch.cat([t.grad.flatten() if t.grad is not None else torch.zeros_like(t).flatten()for t in m.parameters()]).numpy().copy()
def execute(m,opt,src,seed,j,phase,rs,mode,alt=False,mutant='',empty=False):
    # Each execution owns parameter tensors, optimizer buffers, RNG streams and graph.
    a,b=copy.deepcopy((m,opt))
    data=copy.copy(src);data.arm='N'if mode=='off'else 'M'
    assert b.param_groups[0]['params'][0] is next(a.parameters())
    b.zero_grad(set_to_none=True)
    loss,z=batch(a,data,seed,j,phase,copy.deepcopy(rs),only=mode=='only',alter=alt,empty=empty,mutant=mutant)
    partial=[]
    if mode=='only':
        for typ in range(4):
            for col in range(3):
                target=z['parts'][2*typ:2*typ+2,col].mean()
                grad=torch.autograd.grad(target,[a.feature.weight,a.answer121[-1].weight],retain_graph=True)
                partial.append([typ+1,col,*[p.norm().item()for p in grad]])
    loss.backward()
    none=[k for k,t in a.named_parameters()if t.grad is None]
    grad=aligned(a)
    norm=float(torch.nn.utils.clip_grad_norm_(a.parameters(),1.))
    b.step()
    return dict(g=grad,none=none,other={k:t.item()for k,t in z['other'].items()},den=z['den'],loss=loss.item(),w=z['w'],
        before=tensor_digest(m.parameters()),after=tensor_digest(a.parameters()),raw=tensor_digest(z['raw']),partial=partial,norm=norm,
        req=z['req'],used=z['parts']is not None)
def contrast(on,off,only,alt,non):
    if off['other']!=on['other']or on['den']!=off['den']:return 'lost other loss'
    if off['used']:return 'pair still active'
    if on['raw']!=off['raw'] or any(not np.array_equal(v,off['req'][k])for k,v in on['req'].items()):return 'different inputs'
    if not math.isclose(on['loss']-off['loss'],on['w']*only['loss'],rel_tol=2.e-5,abs_tol=2.e-6):return 'loss'
    if not np.allclose(on['g']-off['g'],on['w']*only['g'],rtol=2e-5,atol=2e-6):return 'detached'
    if not np.array_equal(off['g'],non['g'])or off['after']!=non['after']or off['raw']!=non['raw']:return 'OFF changed'
    if np.allclose(on['g'],alt['g'],atol=2.e-6,rtol=2.e-5)or on['after']==alt['after']:return 'ON unresponsive'
    return 'ok'
def diagnostic(m,opt,data,seed,j,phase,rs):
    work=lambda *a,**kw:execute(m,opt,data,seed,j,phase,rs,*a,**kw)
    on=work('on');off=work('off');only=work('only');alt=work('on',True);non=work('off',True)
    rep=work('on');noise=np.max(abs(rep['g']-on['g']))
    assert noise==0 and rep['after']==on['after']
    assert min(min(v[-2:])for v in only['partial'])>noise,only['partial']
    assert contrast(on,off,only,alt,non)=='ok'
    faults={}
    for op,expected in [('detach','detached'),('leak','pair still active'),('erase','lost other loss')]:
        bad=work('on'if op=='detach'else 'off',mutant=op)
        a,b=(bad,off)if op=='detach'else(on,bad)
        msg=contrast(a,b,only,alt,non)
        assert msg==expected,(op,msg)
        restored=work('on'if op=='detach'else 'off')
        ref=on if op=='detach'else off
        assert np.array_equal(ref['g'],restored['g'])
        faults[op]=dict(reason=msg,hashes=[sig(y['g'].tolist())for y in (ref,bad,restored)],
            delta=float(np.max(abs(bad['g']-ref['g']))),other=bad['other'],command='python -B run121.py M 120',sample=[j,phase])
    empty=work('on',empty=True);vacant=work('off',empty=True)
    assert np.array_equal(empty['g'],vacant['g'])and empty['after']==vacant['after']
    gap=on['g']-off['g']-on['w']*only['g'];offset=0;table=[]
    for k,t in m.named_parameters():
        last=offset+t.numel()
        table.append([k,list(t.shape),offset,last,float(abs(gap[offset:last]).max())])
        offset=last
    w=on['w'];strong=np.max(abs(only['g']*w))
    assert strong>1.01e-5,strong
    print(phase,j,float(abs(gap).max()),strong,only['loss'],flush=True)
    out=io.BytesIO()
    np.savez(out,weight=w,loss_on=on['loss'],loss_off=off['loss'],p4_loss=only['loss'],
        other_on=list(on['other'].values()),other_off=list(off['other'].values()),
        den_on=list(on['den'].values()),den_off=list(off['den'].values()),
        g_on=on['g'],g_off=off['g'],g_only=only['g'],g_on_alt=alt['g'],g_off_alt=non['g'])
    name=f'{phase}_{j}'
    if phase=='joint':
        put(BASE/f'back/{name}.npz',out.getvalue())
        name='joint_'+str(len(list((BASE/'back').glob('joint_*.npz'))))
    path=W/f'deliver/{name}.npz';put(path,out.getvalue())
    save(BASE/f'back/{phase}_{j}.gz',dict(table=table,noise=noise,faults=faults,archive=digest(path),
        runs=[{k:v for k,v in row.items()if k!='g'}for row in (on,off,only,alt,non,empty,vacant)]))
    return on['after']
def pre():
    m,opt=build(120,'M');data=Sources('M');rs=rngs(120)
    for j in (1,2):
        diagnostic(m,opt,data,120,j,'pre',rs)
        data.draw(rs)
if __name__=='__main__':pre()
