"""Independent first-commitment and whole-fight audit of the W comparison.
Use the verification action trace, the time of the next decision and original
candidate records. No calls to switch_audit or width_choice. Read only.
"""
from nbase import *
import csv
from concurrent.futures import ProcessPoolExecutor
from compactread import lazy
def get_evidence(y,tape):
    packet=y['ticket'];assert packet['verification']=='FULL'and packet['verified']
    w=packet['world'];trace=packet['proof']['trace'];end=packet['proof']['settlement']
    pos=packet['offset']
    moves=tuple(a for step,a in trace['actions']if step>=pos)
    assert list(moves)==w['tape'] and sig(list(moves))==tape
    actions=end['actions'];assert len(actions)==len(moves)
    cuts={};last=len(moves)
    for log in reversed(w['search_log']):
        s=log['step'];assert 0<=s<last
        path=moves[s:last];terminal='direct'
        ids=[v.get('actions')for v in log['options']]
        chosen=log.get('chance_override',log.get('chosen'))
        if chosen is None:assert len(path)==1
        else:
            assert ids[chosen]==list(path)
            q=log['options'][chosen]['end']
            terminal=('victory'if q['hp']>0 else'death')if q.get('terminal')else'C'
        cuts[s]=(last,terminal,log['turn'],log['legal'],{tuple(x)for x in ids})
        last=s
    assert not last
    return moves,actions,cuts
def check_one(data):
    master,files,pairs=data
    rows={}
    for study,keys in files.items():
        p=T/'fixed'/study/'receipts'/master[:2]/(master+'.gz')
        assert fh(p)==keys[0]
        block=lazy(p);assert block['master']==master
        body=block['items'].data
        # Selecting a subset of receipts changes I/O only. Verify the final key coverage.
        remaining=set(keys[1])
        for lo,hi in block['items'].ranges:
            end=body.index(b',"ticket":',lo,hi)
            member=orjson.loads(memoryview(body)[lo+8:end])
            if member['key']not in remaining:continue
            remaining.remove(member['key'])
            n,a,tape=keys[1][member['key']]
            assert (n,a)==(member['rank'],member['arm'])
            rows[n,a]=get_evidence(orjson.loads(memoryview(body)[lo:hi]),tape)
        assert not remaining
    out=[]
    for n,a,b in pairs:
        l,lt,ld=rows[n,a];r,rt,rd=rows[n,b];z,zt,zd=rows[n,'W']
        diff=next(k for k,(x,y)in enumerate(zip(l,r))if x!=y)
        assert lt[:diff]==rt[:diff]
        # A difference of segmentation may be earlier than the first different
        # action. Compare ordered cut boundaries through that first action.
        bounds=[x for x in set(ld)^set(rd) if x<=diff]
        before=min(bounds)-1 if bounds else diff
        left=max(k for k in ld if k<=before);right=max(k for k in rd if k<=before)
        assert left==right
        s=left
        assert l[:s]==r[:s] and lt[:s]==rt[:s]
        assert ld[s][2:4]==rd[s][2:4]
        x=l[s:ld[s][0]];y=r[s:rd[s][0]]
        assert x!=y
        k='earlier';menu='na';path=()
        if z[:s]==l[:s] and zt[:s]==lt[:s]:
            if s not in zd:k='inside'
            else:
                assert zd[s][2:4]==ld[s][2:4]
                path=z[s:zd[s][0]]
                candidates={(x,ld[s][1]):'old',(y,rd[s][1]):'new'}
                k=candidates.get((path,zd[s][1]),'other')
                menu='direct'if rd[s][1]=='direct'else 'offered'if y in zd[s][4]else'missing'
        out.append((n,a,b,s,k,menu,x,y,path))
    return out
def audit(workers='3'):
    guard(800e6)
    p=read(D/'WIDTH-CHOICE.json');d=T/'fixed/f5'
    assert fh(d/'matrix.gz')==p['inputs']==read(d/'verified.json')['results']
    assert fh(H/'width_choice.py')==p['script'] and fh(H/'switch_audit.py')==p['crosscheck']
    def rows(key):
        f=D/(key+'.csv');assert fh(f)==p['outputs'][key]
        with f.open(encoding='utf-8-sig')as g:return list(csv.DictReader(g))
    totals=rows('WIDTH-CHOICE');examples=rows('WIDTH-CHOICE-CASES')
    expected={(r['base'],r['test'],r['group']):r for r in totals}
    assert len(expected)==len(totals)
    matrix={(t['rank'],t['arm']):t for t in read(d/'matrix.gz')}
    assert len(matrix)==81920
    todo=defaultdict(list);receipts=defaultdict(dict);targets={}
    for a,b,m,distinct in p['counts']:
        skip=third=0
        for n in range(1,8193):
            x=matrix[n,a];y=matrix[n,b];w=matrix[n,'W']
            assert x['entry']==y['entry']==w['entry']
            if x['tape']==y['tape']:
                skip+=1;third+=x['tape']!=w['tape'];continue
            key=x['master'];todo[key].append((n,a,b))
            for v in (x,y,w):
                digest,members=receipts[key].setdefault(v['origin_run'],(v['file'],{}))
                assert digest==v['file']
                members[v['key']]=(n,v['arm'],v['tape'])
        assert (skip,third)==(m,distinct)
    jobs=[(k,receipts[k],g)for k,g in sorted(todo.items())]
    assert len(jobs)==p['donors']
    print(now(),'checking',len(jobs),'donors',len(examples),'case rows',flush=True)
    cases={(int(v['rank']),v['base'],v['test']):v for v in examples}
    assert len(cases)==len(examples)
    groups=defaultdict(Counter);seen=defaultdict(set)
    with ProcessPoolExecutor(int(workers))as pool:
        for i,res in enumerate(pool.map(check_one,jobs)):
            if not i%300:print(now(),i,len(jobs),flush=True);guard()
            for n,a,b,s,k,menu,old,new,wpath in res:
                x=matrix[n,a];y=matrix[n,b];w=matrix[n,'W']
                case=cases.pop((n,a,b),None)
                if case:
                    assert (int(case['step']),case['alignment'],case['menu'])==(s,k,menu)
                    assert all(orjson.loads(case[t])==list(u)for t,u in [('a',old),('b',new),('w',wpath)])
                same='old' if w['tape']==x['tape']else'new'if w['tape']==y['tape']else'neither'
                delta=x['loss']-y['loss']
                entries=['all','first/'+k,'room/'+x['cell']+'/'+k,'tape/'+same,'menu/'+menu]
                if same=='neither':entries.append('neither/'+k)
                if new[0]==old[0]:entries.append('late/'+k)
                for label in entries:
                    key=(a,b,label)
                    seen[key].add(x['master'])
                    groups[key].update(n=1,saved=delta,high=int(delta>0),low=int(delta<0),rescue=int(y['win']>x['win']),
                        loss=int(y['win']<x['win']),potion=x['drink']-y['drink'],wide_saved=x['loss']-w['loss'],
                        wide_win=w['win']-x['win'],same_lead=int(old[0]==new[0]),all_tape=int(same=='new'))
    assert not cases
    for key,g in groups.items():
        g['worlds']=len(seen[key])
        for name,count in g.items():assert int(expected[key][name])==count,(key,name,count)
    subset={k for k in expected if k[2].split('/')[0]in ('all','first','room','tape','menu','neither','late')}
    assert set(groups)==subset
    print(now(),'validated',len(groups),'independent groups. physical comparisons',sum(g['n']for k,g in groups.items()if k[2]=='all'),
           'receipts',sum(len(v[1])for a in receipts.values()for v in a.values()),'examples',len(examples))
if __name__=='__main__':audit(*sys.argv[1:])
