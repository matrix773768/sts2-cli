"""Reprice the frozen reference's actual first commitment with a common continuation."""
from local10 import *
def versus(h,t,batch,i,meta):
    k=meta['rank']
    dest=f'wide/{batch}/{i}.gz'
    if (OUT/dest).exists():return load(dest)
    poses=OUT/f'observed/{k}/C-0.gz'
    if not poses.exists():return dict(status='no_request')
    sample=load(poses)
    g,s=SimpleNamespace(code=sample['code']),sample['state']
    records=load(batch+'/'+str(i)+'.gz')['results']
    z={a:records[a]['quotes'][0]for a in 'rBC'}
    swept=solve(h,'narrow',g,s,METHODS['C'])
    variants=[[[a,b] for a,b in zip(v[5::2],v[6::2],strict=True)]for tag,v in swept if tag=='P']
    assert variants[:2]==[menu(z['B']),menu(z['C'])]
    flat=variants[2]
    path=z['r']['path']
    tag,cut=solve(h,'stop',g,s,[int.from_bytes(bytes(path),'little'),len(path)])[0]
    if tag=='X':return dict(status='short')
    ref=list(cut[:2]);pool=menu(z['B'],z['C'])
    if ref not in pool:pool.append(ref)
    common=len(pool)
    for f in flat:
        if f not in pool:pool.append(f)
    assert check(query(t,g,s,METHODS['C']))==check(z['C'])
    shifts=[]
    for salt in (0x23ac48,0x73cad):
        q,stats=rescore(t,g,s,config(2,n=48,salt=salt),pool)
        assert not stats['cuts']
        shifts.append(q)
    data=dict(status='ok',ref=ref,pool=pool,flat=flat,common=common,values=shifts,clipped=int(cut[1]<len(path)),key=cut[3],fee=cut[2])
    store(dest,data)
    return data
def assess(h,t):
    rows=[]
    for folder in ('trial','matched','curve'):
        lock=load(folder+'/lock.json')
        for i,meta in enumerate(lock['sample'][1:],1):
            k=meta['rank']
            if meta['room']!='Normal':continue
            unit=versus(h,t,folder,i,meta)
            head=dict(batch=folder,rank=k,status=unit['status'])
            if unit['status']!='ok':
                rows.append(head);continue
            paths=unit['pool'];r=unit['ref'];idx=paths.index(r)
            price=[sum(t)/96000 for t in zip(*unit['values'])]
            records=load(folder+'/'+str(i)+'.gz')['results']
            for a in 'BC':
                q=records[a]['quotes'][0]
                ix=[paths.index(p)for p in menu(q)]
                w=ix[q['winner']];opt=min(price[j]for j in ix)
                best=min(price[:unit['common']]);flat=unit['flat']
                rec=dict(**head,arm=a,clipped=unit['clipped'],r=word(r),chosen=word(paths[w]),size=len(ix),
                     nonflat=int(paths[w]not in flat),offers_not_flat=sum(paths[j]not in flat for j in ix),
                     flat_gain=rnd(min(price[paths.index(f)]for f in flat)-opt),
                     exact_path=int(idx in ix),same_state=int(any(x[8]==unit['key'] and x[2]==unit['fee'] for x in q['pool'])),
                     ref_price=rnd(price[idx]),chosen_price=rnd(price[w]),best=rnd(best),cover=rnd(opt-best),select=rnd(price[w]-opt),
                     gain=rnd(price[idx]-price[w]),one=rnd((unit['values'][0][idx]-unit['values'][0][w])/48000),
                     two=rnd((unit['values'][1][idx]-unit['values'][1][w])/48000),paid_gain=records['r']['loss']-records[a]['loss'])
                rows.append(rec)
            print(folder,i,k,rows[-1]['gain'],rows[-1]['paid_gain'])
    return rows
