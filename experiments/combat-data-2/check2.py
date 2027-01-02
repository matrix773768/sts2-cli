"""Independent batch reader. Count real native bindings, replay MC/TD and cross-check packet arithmetic."""
from library2 import *
from collections import Counter
import importlib.util
def external():
    path=W/'brief/audit_chains.py'
    assert digest(path)=='4871704afc22922e17fa171341f86a5989c6e26aac26477dcb6271d762fbb202'
    spec=importlib.util.spec_from_file_location('audit_chains',path)
    tool=importlib.util.module_from_spec(spec);spec.loader.exec_module(tool)
    return tool
def auditrow(v):
    data={k:v[k]for k in ('ancestor','battle','entry','cell','source','split','proof','plan','full','native_count','result','hp_T')}
    data['cuts']=[]
    for i,c in enumerate(v['cuts']):
        d=dict(i=i,event=c['event'],public=obs(v,i),hp=c['state']['hp'],next=c['next'],y=c['y'],delta=c['delta'])
        d['d']=str(c['d'])if c['d']is not None else None
        if d['d'] is None:d['no_d_reason']=c['kind']
        data['cuts'].append(d)
    return data
def inspect(v):
    a=Counter(battles=1,C=len(v['cuts']),zero=int(not v['cuts']),actions=len(v['actions']),
        pending=sum(b[0]['choice'] is not None for b in v['states']),wins=int(v['result']=='win'),
        potions=v['drink'],death=int(v['result']=='death'),gross=v['loss'],heal=v['heal'])
    for c in v['cuts']:
        a['D'if c['d']is not None else 'noD']+=1
        a[c['kind']]+=1
        a['extra']+=int(c.get('round_offset',c['extra']));a['negative']+=int(c['y']<0)
    return a
def cold(folder):
    db=Dataset(verify=True,only=[folder])
    count=Counter();rows=[];mapped=[];seen=set()
    for key in db.keys():
        v=db.battle(key)
        count.update(inspect(v))
        rows.append(auditrow(v))
        mapped.append([v['parent']['id'],key,v['proof']])
        for c in rows[-1]['cuts']:seen.add(c['public'])
    totals=external().audit(rows,db.plan)
    assert totals['train_C']==db.n==count['C'] and totals['train_battles']==len(rows)
    assert totals['train_ancestors_with_C']==len(db.pool)
    if db.n:
        ids=db.draw(min(8,len(db.pool)),139)
        assert ids==db.draw(len(ids),139)
        assert len(set(db.bykey[u][1][0][2] for u,i in ids))==len(ids)
        for (key,i),(x,y) in zip(ids,db.batch(ids,'both'),strict=True):
            chain=db.chain(key)
            assert x==chain[i]['public']and y==chain[i]['label']
            assert y['y']==sum(q['label']['delta']for q in chain[i:])
    return dict(subset=totals,counts=count,public=len(seen),links=sig(mapped))
if __name__=='__main__':
    assert sys.argv[1]=='cold'
    print(raw(cold(Path(sys.argv[2]))).decode())


def gates(names):
    from copy import deepcopy
    ready=read(W/'plan.json');plan=ready['plan']
    exp=read(W/'reference/normal.gz')['items']
    samples=[Dataset(only=[W/'validation'/x],verify=True)for x in names]
    seq={}
    errors={};tool=external()
    for db in samples:
        for k in db.keys():
            a=db.battle(k);hid=str(a['parent']['id'])
            if hid in exp:
                b=exp[hid]['base']
                assert a['witnesses']['issued']==sig(b)
            assert seq.setdefault(hid,a['proof'])==a['proof']
    assert set(exp)<=set(seq)
    def reject(name,func):
        try:func()
        except (AssertionError,ValueError,KeyError,FileNotFoundError)as e:
            errors[name]=[type(e).__name__,str(e)[:200]]
        else:raise AssertionError('accepted '+name)
    db=samples[0];v=next(db.battle(k)for k in db.keys()if any(x['y']<0 for x in db.battle(k)['cuts']))
    v=encoded(v)
    j=next(i for i,x in enumerate(v['cuts'])if x['y']<0)
    for name in ('missing','next','death','heal','plan','binding','future','proof'):
        a=deepcopy(v)
        if name=='missing':a['cuts'].pop()
        if name=='next':a['cuts'][0]['next']=0
        if name=='death':a['hp_T']=0;a['status']='Death';a['result']='death'
        if name=='heal':a['cuts'][j]['y']=0
        if name=='plan':a['plan']='other'
        if name=='binding':a['actions'][0][1]='EndTurn!bad'
        if name=='future':
            a['cuts'][0]['state']['future_hand']=d_info(a,0).get('hand')
            a['witnesses']['nativeC']=sig([[q['step'],q['state']] for q in a['cuts']])
        if name=='proof':a['witnesses']['binding']='tampered'
        else:a['proof']=sig({k:x for k,x in a.items()if k!='proof'})
        reject(name,lambda:check(a,plan))
    a=auditrow(v);b=dict(a,ancestor=a['ancestor'],battle='other',entry='other',split='dev')
    reject('alias',lambda:tool.audit([a,b],plan))
    reject('duplicate',lambda:tool.audit([a,a],plan))
    assert check(v,plan)
    dest=W/'fixtures'/str(time.time_ns());dest.mkdir(parents=True)
    put(dest/'data.bin',b'unpublished')
    reject('partial',lambda:index(dest,plan))
    import produce2
    dest=dest/'new';produce2.rawfile(dest,[v],plan)
    assert encoded(Dataset(only=[dest],verify=True).battle(v['battle']))==v
    for field in ('index.gz','closed.json'):
        folder=dest.parent/('fault-'+field);folder.mkdir()
        for piece in ('data.bin','index.gz','closed.json'):
            d=(dest/piece).read_bytes()
            if field==piece:
                d=raw(dict(read(dest/piece),plan='invalid')) if piece=='closed.json'else d[:-1]+bytes([d[-1]^1])
            put(folder/piece,d)
        reject(field,lambda:index(folder,plan))
    reject('twice',lambda:Dataset(only=[dest,dest]))
    print('guarded',len(errors),len(seq))
    return dict(negative=errors,fixtures=str(dest.relative_to(W)),cases=seq)
def run(*names):
    guard(100_000_000)
    repeat=names==('repeat',)
    if repeat:names=('swarmA_00000','spairB_00000','squadC_00000')
    evidence=gates(names)
    if repeat:
        assert evidence['cases']==read(W/'permit.json')['proof']['cases']
        publish(W/'fixtures'/f'negative-{time.time_ns()}.json',evidence)
        return
    publish(W/'permit.json',dict(plan=read(W/'plan.json')['plan'],proof=evidence,at=stamp(),files={n.name:digest(n)for n in E.glob('*.py')}))
