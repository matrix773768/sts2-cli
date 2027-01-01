"""Deterministic single-state feature packs, phase-separated supervision."""
from lab121 import *
from net121 import net,torch,np,SCALE,encode,WIDTH
from labels121 import eligible,margin
from native12 import INDEX,battle
from functools import lru_cache
BASE=W/'v4'
@lru_cache(None)
def ctx(k):return net.static(battle(k)['public']['deck'])
def norm(q):
    t=SCALE[q['unit']]
    return np.array([1,t,t*t])
def panels(g):
    for p in sorted((BASE/f'panel/{g}').glob('*')):
        data=read(p);k=data['id']
        assert INDEX[k]['split']==g
        tr=read(BASE/f'events/{g}/{p.name}')['full']['trail']
        for a in ('rows','extra'):
            for rec in data[a]:
                i=rec['i'];phase=rec['phase'];b=tr[i]['b']if phase!='C'else tr[i-1]['cuts'][-1][0]
                assert sig(b)==rec['key']
                qs=[];values=[]
                for q,y in rec['labels']:
                    if g=='train'and q['window']==4 and q['other']is not None:assert q['other']>q['target']
                    if g=='train'and q['window']==2:assert q['op']!='joint'
                    v=y['value'] or 0
                    qs.append(q);values.append([int(y['hit']),v,v*v]/norm(q))
                if a=='rows':
                    from time121 import datebook,window,power,joint
                    from panel121 import livequery
                    doc=datebook(dict(trail=tr,end=None),i)
                    mark=window(doc,1)
                    if mark and (tab:=data['local'].get(str(mark['step']))):
                        for effect in ('Vigor','DemonForm'):
                            flag=int(bool(joint(tab,effect,5,1)))
                            qs.append(livequery(effect,1));values.append([flag]*3)
                    if mark and phase=='C':
                        from net121 import PUBLIC
                        for q in PUBLIC[3:6]:
                            if q['task']=='R3':
                                from time121 import target
                                from panel121 import alive_targets
                                ids=alive_targets(b)
                                if len(ids)<2:continue
                                q=dict(q,target=ids[0],other=ids[1])
                                v=target(doc,1,*ids[:2])
                                if v['status']!='observed':continue
                                flag=int(v['success']);val=v['amount']*flag
                            else:
                                v=power(doc,1,q['subject'])
                                flag=int(v['stock']>0 if q['op']=='paymentIfActive'else v['start']>0 and v['reason']=='expired')
                                val=(v['cost'][0]+sum(max(0,e[1]-e[2])for e in tr[i-1]['events']if e[0]=='rep9d_hp'))*flag
                            qs.append(q);values.append([flag,val,val**2]/norm(q))
                yield [k,phase,rec['key'],data['donor'],i,a],b,qs,values
    if g=='train':
        for p in sorted((BASE/'labels/train').glob('*')):
            v=read(p);r=v['r']
            if r['task'] not in ('R1','R2')or not eligible(v):continue
            # Auxiliary supervision after the next boundary is separately
            # conditional on that public C. No data from the other side.
            for j in (0,1):
                strata=defaultdict(list)
                for row in v['rows']:
                    u=row['sides'][j]
                    if u['data'].get('reason'):continue
                    b=u['data']['cuts'][0][0]
                    key=sig(b)
                    a=u['answer']
                    flag=int(a['hit']);val=a['value']or 0
                    strata[key].append((b,[flag,val,val**2]))
                for key,z in strata.items():
                    q=dict(r['query'],window=r['query']['window']-1)
                    yield [r['id'],'C',key,r['donor'],j,'boundary'],z[0][0],[q],[np.mean([a for b,a in z],0)/norm(q)]
def pairs(g):
    for p in sorted((BASE/f'labels/{g}').glob('*')):
        v=read(p);r=v['r']
        if not eligible(v):continue
        assert INDEX[r['id']]['split']==r['split']
        for i,a in enumerate(v['rows'][0]['sides']):
            yield [r['id'],'M',r['root'],r['donor'],i,r['source'],r['task']],a['m'],[r['query']],[v['est']['means'][i]/norm(r['query'])]
def pack(g,kind):
    guard()
    path=BASE/f'tensors/{g}/{kind}'
    src=panels(g)if kind=='time'else pairs(g)
    bs=[];c=[];labels=[];qs=[];keys=[];maxq=0;data=[]
    def flush():
        if not bs:return
        x,z,q=net.pack(bs,c)
        data.append((x,z,q))
        bs.clear();c.clear()
    for key,b,ask,target in src:
        keys.append(key);bs.append(b);c.append(ctx(key[0]));labels.append(target);qs.append(ask);maxq=max(maxq,len(ask))
        if len(bs)==128:flush()
    flush()
    cap=max(a.shape[1]for a,b,c in data)
    x=np.concatenate([np.pad(a,((0,0),(0,cap-a.shape[1]),(0,0)))for a,b,c in data])
    z=np.concatenate([b for a,b,c in data]);q=np.concatenate([c for a,b,c in data])
    ask=np.zeros((len(x),maxq,WIDTH),np.float32);y=np.zeros((len(x),maxq,3),np.float32)
    for i,t in enumerate(qs):
        ask[i,:len(t)]=[encode(u,keys[i][1])for u in t]
        y[i,:len(t)]=labels[i]
    for name,d in zip(['x','z','q','ask','y'],(x,z,q,ask,y)):
        assert np.all(np.isfinite(d))
        stream=io.BytesIO();np.save(stream,d,allow_pickle=False)
        put(path/f'{name}.npy',stream.getvalue())
    save(path/'keys.gz',keys);save(path/'queries.gz',qs)
    print(g,kind,len(keys),int(ask[:,:,2].sum()),x.shape,flush=True)
class New:
    def __init__(self,g,kind):
        path=BASE/f'tensors/{g}/{kind}'
        self.keys=read(path/'keys.gz')
        self.qs=read(path/'queries.gz')
        self.arr={p.stem:torch.from_numpy(np.load(p,mmap_mode='c',allow_pickle=False))for p in path.glob('*.npy')}
        self.size=len(self.keys)
        self.by=defaultdict(list)
        if kind=='pairs':
            for i,k in enumerate(self.keys[::2]):self.by[k[-1]].append(i)
        else:
            for i,(k,qs) in enumerate(zip(self.keys,self.qs)):
                self.by['natural'if k[5]=='rows'else 'extra'].append(i)
                for task in set(q['task']for q in qs):self.by[task].append(i)
                for op in ('growth','expiry','used','returning','entry','joint','launch'):
                    if any(q['op']==op and self.arr['y'][i,j,0]>0 for j,q in enumerate(qs)):self.by[op].append(i)
    def predict(self,m,index):
        x,z,q,ask=[self.arr[k][index]for k in ('x','z','q','ask')]
        maxrow=max(net.MAXT,int((x[:,:,0]!=0).sum(1).max()))
        return m(x[:,:maxrow],z,q,query=ask)
def characterize():
    for g in ('dev','train'):
        for kind in ('pairs','time'):
            n=New(g,kind);print(g,kind,{k:len(a)for k,a in n.by.items()})
    tests={}
    for p in sorted((BASE/'labels/replicate').glob('*')):
        v=read(p);r=v['r'];u=read(BASE/'labels/dev'/p.name)
        a=margin(v)*margin(u)
        tests[p.stem]=dict(task=r['task'],replicate=a,old=margin(u),new=margin(v))
    save(BASE/'challenge.gz',tests)
    print('joint',Counter(r['task'] for r in tests.values()if any(r['replicate']>0)))
if __name__=='__main__':
    if len(sys.argv)==1:characterize()
    else:
        for g in sys.argv[1:]:
            for kind in ('pairs','time'):pack(g,kind)
