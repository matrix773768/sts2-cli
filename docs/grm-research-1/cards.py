"""Archived GRM-4 numeric application. Read only the 40 native, already published panels."""
from numeric_search import *
S4=R/'docs/grm-4';ROOT4=E/'grm-4/main'
PIN4='cc752b675009798351e8b5e650c22b56a9031f5134ca8d22b59a26101094b46d'
assert fh(S4/'MANIFEST.json')==js(S4/'SEAL.json')['manifest']==PIN4
M4=js(S4/'MANIFEST.json')
SEEDS4=(50111,50123,50131,50147,50153,50161,50177)
def verified(group,kind):
    assert 0<=group<40 and kind in ('truth','inputs')
    f=f'formal/{group:03d}/{kind}.gz'
    assert fh(ROOT4/f)==M4['external'][f][1]
    return unpack(ROOT4/f)
def fold(g):
    return {12:2,14:0}.get(g,g%4)
def features(v):
    e,pre,hp,damage_block,cost,mag,draw,skills,other,actor,entities=v
    subject=next(e for e in entities if e['slot']==actor)
    _,p,burn=subject['grammar'][:3]
    assert p in range(9)
    hits=skills if p==6 else len(other) if p==8 else p if p<=5 else 0
    # Visible listener kind, timing, operation and allegiance; no entity IDs in the numeric table.
    channels=[(0,0,1),(1,0,1),(2,1,2),(2,1,3)]
    mods=[]
    for k in channels:
        mods.append(sum(int(a['active'])*a['level'] for a in entities if a['owner']==0 and tuple(a['grammar'][3:6])==k))
    x=[mag if p!=7 else 0,hits,mag if p==7 else 0,burn,*mods]
    return x,damage_block,hp
def arrays():
    f=S4/'tables/syntax.csv'
    assert fh(f)==M4['local']['tables/syntax.csv'][1]
    groups=list(csv.DictReader(f.open(encoding='utf-8-sig')))
    assert all(fold(int(a['group']))==fold(int(b['group'])) for a in groups for b in groups if a['actor']==b['actor'])
    all_x=[];all_y=[]
    for g in range(40):
        rows=verified(g,'inputs');targets=verified(g,'truth')
        assert len(rows)==len(targets)==256
        xg=[];yg=[]
        for pair,truth in zip(rows,targets):
            assert len(pair)==len(truth)==2 and all(a['status']=='ok' for a in truth)
            z=[features(side)for side in pair]
            assert z[0][1:]==z[1][1:] and z[0][0][:4]==z[1][0][:4]
            xg.append([v+[armor,hp]for v,armor,hp in z])
            yg.append([a['net']for a in truth])
        all_x.append(xg);all_y.append(yg)
    x=np.array(all_x,np.int32);y=np.array(all_y,np.int32)
    assert x.shape==(40,256,2,10)and y.shape==(40,256,2,2)
    assert all(np.array_equal(x[0,:,:,8:],x[i,:,:,8:])for i in range(40))
    return x,y
def candidates(endpoint,split,support):
    groups=[*range(8),*range(24,32)]if endpoint==0 else list(range(8,24))
    return [g for g in groups if (fold(g)!=split)==support]
def orders(seed):
    r=np.random.default_rng(seed)
    keys=[];ids=[]
    for target in range(2):
        for j in range(4):
            groups=candidates(target,j,True)
            assert len(groups)==12
            g=np.concatenate([r.permutation(groups)for _ in range(11)])[:128]
            ids.append(np.stack((g,r.permutation(128)),1))
            keys.append((target,j))
    return keys,np.array(ids)
class Observed:
    def __init__(self,model,armor,hp,damage,method):
        self.model=model;self.armor=armor;self.hp=hp;self.damage=damage;self.method=method
    def forward(self,x,y,m):
        mult=len(x)//len(self.hp)
        def vec(t):return t.repeat_interleave(mult,0)[:,None,:]
        armor=vec(self.armor);hp=vec(self.hp);dm=vec(self.damage)
        lifted=torch.where(dm[:,0],y+armor[:,0],y)
        # Known postprocessing is applied to support hypotheses, never the target card rule.
        score,v,quality=self.model(x,lifted,m)
        clipped=torch.where(dm,torch.minimum((v-armor).relu(),hp),v).float()
        b=y[:,None,:].float()
        eq=(clipped==b).float().mean(-1)
        ok=quality>-1e6
        fit=(eq-.01*(clipped.log1p()-b.log1p()).abs().mean(-1)).masked_fill(~ok,-1e8)
        if self.method=='match':score=fit*5
        if self.method=='correlation':score=(4.*score_corr(clipped,b)+eq).masked_fill(~ok,-1e8)
        return score,v,fit
    __call__=forward
def derive(model,x,y,keys,orders0,n,width,device,method):
    # x and y in this function contain only support environment indices.
    g=orders0[:,:n,0];i=orders0[:,:n,1]
    target=np.array([k[0]for k in keys])
    pkt=x[g,i].reshape(len(g),2*n,10)
    truth=y[g,i,:,target[:,None]].reshape(len(g),2*n)
    batch=max(1,min(16,4096//(width*2*n)))
    out=[];steps=[]
    for j in range(0,len(pkt),batch):
        u=slice(j,j+batch)
        data=torch.as_tensor(np.ascontiguousarray(pkt[u].transpose(0,2,1)),device=device)
        goal=torch.as_tensor(truth[u],device=device)
        active=torch.as_tensor(target[u]==0,device=device)[:,None]
        adapter=Observed(model,data[:,8],data[:,9],active,method)
        path0,hit,fit=search(adapter,data[:,:8],goal,width,5)
        out.extend(path0.cpu().tolist());steps+=hit.cpu().tolist()
    return out,steps
def predict_rule(expr,x,endpoint):
    a=interp(expr,np.moveaxis(x[:,:,:,:8],-1,0))
    return np.minimum(np.maximum(a-x[:,:,:,8],0),x[:,:,:,9]) if endpoint==0 else a
def assess(x,y,keys,ids,n,paths,sat,method,width):
    logs=[];totals=[]
    for j,(endpoint,foldno,seed)in enumerate(keys):
        expr=decode(paths[j]);a=predict_rule(expr,x,endpoint)
        hit=a==y[:,:,:,endpoint]
        g,i=ids[j,:n].T
        assert hit[g,i].all()==bool(sat[j])
        idx=candidates(endpoint,foldno,False)
        for group in idx+[z for z in range(32,40) if z%4==foldno]:
            u=y[group,128:,:,endpoint];v=hit[group,128:,:]
            ch=u[:,0]!=u[:,1];both=v.all(-1)
            logs.append(dict(method=method,width=width,shots=n,seed=seed,endpoint=endpoint,fold=foldno,group=group,extra=int(group>=32),fit=int(sat[j]>0),step=sat[j],path=' '.join(str(r) for r in paths[j]if r>=0),expr=str(expr),both=int(both.sum()),total=len(both),changed=int(ch.sum()),on_changed=int(both[ch].sum()),abs_error=int(np.abs(u-a[group,128:]).sum()),single=int(v.sum())))
            totals.append(both)
    return logs,np.array(totals)
def run_one(kind,seed=0,step=0,width=4,device='cpu'):
    if kind in ('correlation','match','random'):
        name=kind;model=Guide(kind).eval().to(device)
    else:
        from guide_fit import restore
        name=kind+'-%s-%s'%(seed,step);model=restore(kind,seed,step,device)
    x,y=arrays()
    keys=[];idx=[]
    for k in SEEDS4:
        t,ids=orders(k)
        keys.extend([(*a,k) for a in t]);idx.extend(ids)
    idx=np.array(idx)
    all_log=[];bs=[]
    for n in [1,4,16,64,128]:
        t=time.perf_counter()
        paths,sat=derive(model,x[:32,:128],y[:32,:128],keys,idx,n,width,device,kind)
        rows,both=assess(x,y,keys,idx,n,paths,sat,name,width)
        all_log.extend(rows);bs.append(both)
        print(name,width,n,*[round(np.mean([r['both']/r['total'] for r in rows if r['endpoint']==j and not r['extra']]),4)for j in range(2)],round(time.perf_counter()-t,2),flush=True)
    tag=name+'-w'+str(width)
    put(D/('cards/'+tag+'.gz'),all_log)
    save_np(D/('cards/'+tag+'.npz'),orders=idx,both=np.array(bs))
if __name__=='__main__':
    seed_all(273471)
    for kind in sys.argv[1:]:
        key,seed,step,width,dev=kind.split(',')
        with job('cards-'+key+'-'+seed+'-'+step+'-'+width):run_one(key,int(seed),int(step),int(width),dev)
