"""A complete menu or a whole rejection. Allocate by world before recovering any descendant."""
from rp_query7 import *
from rp_late7 import EXTRA
from rp_source6 import donors
import zlib,math

def fast(path):
    b=path.read_bytes()
    return orjson.loads(zlib.decompress(b,31) if path.suffix=='.gz' else b)

def assignments():
    d=read(PLAN)
    jobs=[(r,s,False) for r in ('train','dev','held') for s in d['order'][r]]
    jobs+=[(r,s,True) for r in ('train','dev') for s in d['old'][r]]
    jobs+=[('late',x['seed'],False) for x in read(EXTRA)['canon']]
    assert len(jobs)==len({s for r,s,h in jobs})
    return jobs

def archived(seed):
    roles=read(SIXTH/'design/worlds.json')['roles']
    prev=next(k for k,v in roles.items() if seed in v)
    p=fast(SIXTH/f'design/pool/{seed}.json.gz')['problem']
    if p:
        return p['ref'],dict(attempt=p['attempt'],regression=p['regression'],rp6=True)
    if prev=='held':
        c=read(FIFTH/f'study/supplement/H/{seed}/complete.json')
        for ref in sorted(c['receipts'],key=lambda f:sig(['seven',f['sha256']])):
            t=read(open_pin(ref))
            if t['inside'] and t['marks'] and t['status'] in ('Death','Victory'):
                break
        else:
            raise ValueError('no archive')
    else:
        ind=read(FIFTH/'population/index.json')
        part=next(v for v in ind['parts'] if v['path'].endswith(f'/{seed}.json.gz'))
        t=min(fast(open_pin(part))['rows'],key=lambda z:sig(['seven',seed,z['index']]))
    return t['file'],dict(attempt=t['index'],regression=bool((t.get('lineage') or {}).get('regress')),rp6=False)

def register(job):
    role,s,old=job
    fn=LIB/f'{s}.json.gz'
    if fn.exists():
        return fast(fn)['summary']
    gate(500000000)
    problems=[]
    invalid=[]
    summary=dict(role=role,seed=s,origin='H' if old else 'natural',root=[],eligible=[],rejected=invalid)
    line=None
    if old:
        ref,line=archived(s)
    else:
        record=read(SOURCE/role/f'{s}.json')
        assert record['split']==sha(PLAN)
        ref=record.get('file')
        if not ref:
            summary['technical']=True
            put5(fn,dict(summary=summary,problems=[]))
            return summary
    d=fast(open_pin(ref))
    d=d.get('record',d)
    assert d['verified'] and d['identity']==FIX and d['seed']==s
    w=d['world']
    summary.update(status=d['status'],lineage=line,ref=ref)
    def add(row,kind,seq=(),count=1):
        u=source(s,role,ref,w,row,seq,summary['origin'],line)
        u.update(kind=kind,id=f"{s}-{u['act']}-{kind}",eligible_count=count)
        reason=qualify(u)
        if reason:
            invalid.append((u['id'],reason))
        else:
            problems.append(u)
            summary['eligible'].append(u['id'])
    for act in ([3] if role=='late' else [1,2,3]):
        rows=[v for v in w['rows'] if v['ov_pre']['act']==act]
        if not rows:
            continue
        m=menu_windows(w,act)
        summary['root'].append([act,len(m),region(rows[0]['ov_pre'])])
        def order(j):
            return sig(['menu7',s,act,j])
        if m:
            i=min(range(len(m)),key=order)
            add(m[i][0],'one',[m[i][1]],len(m))
            if len(m)>=2:
                j=min(range(len(m)-1),key=lambda v:sig(['multi7',s,act,v]))
                add(m[j][0],'multi',[m[j][1],m[j+1][1]],len(m)-1)
            if role=='train':
                # Order the remaining menu roots in rotating early, middle, late bins.
                unused=[k for k in range(len(m)) if k!=i]
                chosen=[]
                for part in range(3):
                    g=[k for k in unused if k*3//len(m)==part]
                    if g:
                        j=min(g,key=order)
                        chosen.append(j)
                        add(m[j][0],f'bin{part}',[m[j][1]],len(g))
                if len(m)>=4 and act==3 and old and line['rp6']:
                    oldm=fast(SIXTH/f'design/pool/{s}.json.gz')['problem']['menus']
                    m4=[r for r in m if r[1]['step'] in {v['step'] for v in oldm}]
                    if len(m4)==4:
                        add(m4[0][0],'four',[v[1] for v in m4])
        if role in ('held','late'):
            continue
        # Real recorded snapshots, not isolated pickups. No change to H.
        phases=[t['ov_pre']['phase'] for t in rows]
        for phase in ('Shop','RestSite'):
            a=[i for i,r in enumerate(rows) if phases[i]==phase]
            if not a:
                continue
            j=min(a)
            add(rows[j],phase+'Before')
            done=next((t for t in rows[j+1:] if t['ov_pre']['phase']=='MapChoice'),None)
            if done:
                add(done,phase+'After')
        for room in ('Boss','Elite'):
            target={r['step']-1 for r in w['ov_fights'] if r['room']==room}
            t=next((r for r in rows if r['step'] in target and r['ov_pre']['phase']=='MapChoice'),None)
            if t:
                add(t,room+'Before')
    put5(fn,dict(summary=summary,problems=problems))
    return summary

def run_library(n,roles):
    start=time.time()
    jobs=[j for j in assignments() if j[0] in roles]
    rows=[]
    with ProcessPoolExecutor(n) as ex:
        for i,r in enumerate(ex.map(register,jobs),1):
            rows.append(r)
            if i%16==0:
                print(i,len(jobs),round(time.time()-start,2),flush=True)
    print('by type',Counter(k.split('-')[-1] for r in rows for k in r['eligible']))
    print('rejected',Counter(msg for r in rows for _,msg in r['rejected']))
    for t in roles:
        print(t,Counter(k.split('-')[1] for r in rows if r['role']==t for k in r['eligible'] if k.endswith('-one')))
if __name__=='__main__':
    run_library(int(sys.argv[1]),sys.argv[2:])
