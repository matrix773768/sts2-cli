"""Fresh operating points after transfer. Shared independent receipts."""
from postnorth import *
from coldframe import audit,prior,receipt
def ledger(src='repaired',name='REPAIRED'):
    spec=get(src+'/plan.json')
    armset=spec.get('arm','Leaf Tree Rotate Long').split()
    fam=fresh(NAT)
    data=[]
    with closing(Life())as pr:
        for k in spec['keys']:
            assert k not in get('north/lock.json')['quarantine']
            for arm in armset:
                file=src+'/'+k+'-'+arm+'.gz';r=fam[k];v=get(file)
                meta=dict(key=k,arm=arm,room=r['prefix']['room'],enemy=r['prefix']['enc'],version=v['build'])
                if v['ok']:
                    d=pr(**receipt(r,v),actions=[q['index']for q in v['steps']],history=True)
                    prior(d[0]);proof=audit(v,r['frame']|v['facts'],d)
                    row=dict(meta,**proof)
                else:
                    row=dict(meta,achieved=0,error=v['error'][:100])
                data.append(row)
    print('verified',len(data),sum(r['achieved']for r in data),sum(r.get('commands',0)for r in data))
    table(name+'.csv',data)
def regression(tag='v38',dst='postcheck',src='north'):
    register()
    spec=get(src+'/lock.json')
    fam=fresh(NAT)if src=='north'else fresh()
    out=[]
    with service(tag)as h:
        for k in spec['keys']:
            if k in spec.get('quarantine',[]):continue
            for a in spec['arms']:
                r=fam[k];v=get(f'{src}/{k}-{a}.gz')
                if not v['ok']:continue
                if src=='across' and v['initial']['code'][0]not in(120,128,201,206):continue
                file=dst+'/'+k+'-'+a+'.gz'
                if not (OUT/file).exists():
                    guard();cfg=Setup(**v['cfg']);diff=Counter();changes=[]
                    for j,q in enumerate(v['calls']):
                        step=v['steps'][q['index']]
                        d=quote2(h,v['initial'],cfg,0,step['s'])
                        code=decode(d)
                        changed=[l for l in ('quote','j','word','length','fee','draw','turn','state','exact')if code[l]!=q['d'][l]]
                        if q['offers']!=d['F']:changed.append('menu')
                        diff.update(changed)
                        if changed:changes.append(dict(step=j,changed=changed,D=d['D'],F=d['F']))
                    rec=dict(src=src,key=k,arm=a,version=tag,n=len(v['calls']),changed=len(changes),price=diff['quote'],
                             act=diff['word'],menu=diff['menu'],identity=diff['state'])
                    if changes:print(k,a,rec,flush=True)
                    save(file,dict(rec=rec,changes=changes))
                out.append(get(file)['rec'])
    print(src,len(out),sum(t['n']for t in out),sum(t['changed']for t in out))
    table('RECHECK-'+src.upper()+'.csv',out)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
