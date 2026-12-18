"""Stand-alone readback. Reconstruct raw labels, local transitions and identities without using Writer."""
from night import *
import gc
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from itertools import pairwise
from act2_c_inventory import partition
from library import split,public_fields
def key(x):return sha256(packed(x)).hexdigest()
def authority(v,spec,ct):
    name=v['kind'];ex=v['extra'];peers=spec['parents'];tapes={}
    if name in ('legacy','routes','diverse'):
        assert len(peers)==ex['n']
        for j,(s,route,rhash,phash,status,tsig) in enumerate(peers):
            root=OS1/'panels'/route
            # Bind actual physical packet to immutable hashes, not just the preserved path.
            prior=root/f'{s}.receipt.json'
            assert sha(prior)==rhash
            receipt=read(prior)
            assert receipt['file']['sha256']==phash and receipt['status']==status
            source=open_pin(receipt['file'])
            assert source==root/f'{s}.json.gz'
            if tsig is not None:
                assert receipt['full'] and receipt['effective']
                w,=obj(source)['worlds']
                assert key(w['tape'])==tsig and w['verified']['digest']==receipt['digest']
                tapes[j]=s,w['tape']
                for k in ('b','c'):
                    n=sum(len(q[2]) for q in w['verified']['tapes'][k+'_receipts'])
                    assert n==w['verified']['counts'][k+'_passed']==w['metrics_search'].get(k+'_verified',0)
                    ct[k]+=n
            else:ct['unresolved']+=1
        ct['packets']+=len(peers)
        ct['same_tape']+=sum(r[1]=='same-tape' for r in ex['excluded'])
    elif name=='act':
        source=ex['part']
        for k in ('tensors','public','source'):open_pin(source[k])
        original={w['seed']:w['arms'] for w in obj(open_pin(source['source']))}
        for i,(s,a,h) in enumerate(peers):
            base=original[s][a];assert base['verified'] and base['proof']['actual']
            tape=base['world']['tape'];assert key(tape)==h
            tapes[i]=s,tape
    elif name=='paired' or name.startswith('third-'):
        for i,ref in enumerate(peers):
            if name=='paired':
                record=obj(open_pin(ref))
                if 'problem' in record:continue
                d=record['data'];s=d['seed']
                if d['status'] not in ('Boss2Clear','Death'):continue
                assert d['verification']=='FULL' and d['proof']['outside']
            else:
                (s,ref0,link,j,h),ref1=ref
                donor=obj(open_pin(link));open_pin(ref0)
                t=(donor['worlds'][0] if j is None else donor[j])['tape']
                d=obj(open_pin(ref1))
                assert key(t)==h and d['world']['tape'][:d['prefix']]==t and d['seed']==s
                assert d['status'] in ('Victory','Death') and d['identity']=='O96' and not d['finish_guard']
                assert d['proof']['boundary']['end']==d['world']['ov_end']
                assert d['proof']['extra']['end']==d['world']['ov_end']
            assert d['verified'] and d['proof']['actual'] and d['result']['arm']=='B2-NBC'
            tapes[i]=s,d['world']['tape']
            for k in ('b','c'):
                n=sum(bool(r.get('verified')) for q in d['result'][k+'_receipts'] for r in q['samples'])
                assert n==d['proof']['counts'][k+'_passed']
                ct[k]+=n
        ct['assigned']+=len(peers) if name=='paired' else ex['assigned']
        ct['unresolved']+=len(ex['issues'])
        for r in ex['issues']:
            if len(r)>2:open_pin(r[2])
    elif name=='fresh':
        bundle=obj(open_pin(ex['bundle']))
        assert len(bundle)==len(peers)
        assert set(ex['seeds'])=={v['seed'] for v in bundle}|{v[0] for v in ex['issues']}
        for q in ex['issues']:open_pin(q[2])
        ct['assigned']+=len(ex['seeds']);ct['unresolved']+=len(ex['issues'])
        for i,p in enumerate(bundle):
            assert p['status'] in ('Death','Boss2Clear') and p['verification']=='FULL'
            s=p['seed'];t=p['tape']
            assert [s,i,key(t)]==peers[i]
            tapes[i]=s,t
            for k in ('b','c'):
                samples=p['queries'][k]
                n=sum(len(r[3]) for r in samples)
                assert n==p['counts'].get(k+'_passed',0)==p['search'].get(k+'_verified',0)
                assert all(0<=r[0]<len(t) for r in samples)
                ct[k]+=n
                for step,chosen,applied,group,quote in samples:
                    for latent,actions,value,_,status in group:
                        assert np.isfinite(value) and all(type(x)==int and x>=0 for x in actions)
            assert all(0<=step<len(t) for step,*_ in p['summaries'])
    elif name=='pairtrials':
        for i,ref in enumerate(peers):
            d=obj(open_pin(ref));meta=d['item'];s=meta['seed']
            for k,r in d['answers'].items():
                assert r['certified'] and r['version']==k
                ct['b']+=r['conditional']['submitted']
                tapes[i,k]=s,[None]*meta['start']+r['world']['tape']
    else:raise RuntimeError(name)
    return tapes
def expand(cards,b):
    return dict(b,**{k:[cards[i] for i in b[k]] for k in ['discard','play','hand','top','bottom','exhaust']},
                bag=[[cards[i],n] for i,n in b['bag']])
def audit(ref):
    v=read(open_pin(ref));kind=v['kind'];ct=Counter(shards=1)
    ix=obj(open_pin(v['index']));parents=authority(v,ix,ct)
    raw=obj(open_pin(v['public']));cards=raw['cards']
    with np.load(open_pin(v['cache']),allow_pickle=False) as a:
        next_id=a['to'];loss=a['loss'];meta=a['meta'];ptr=a['ptr'];ids=a['values']
        assert np.isfinite(a['table']).all() and (ids>0).all() and (ids<len(a['table'])).all()
        assert np.array_equal(loss,meta[:,2]-meta[:,3]) and ptr[0]==0 and ptr[-1]==len(ids)
    assert len(meta)==len(loss)==len(next_id)==len(ptr)-1
    assert np.all(np.diff(ptr)>0)
    row=0
    for fi,(f,r) in enumerate(zip(raw['fights'],ix['fights'],strict=True)):
        i=r['receipt'];s=r['seed'];start=r['entry_step'];deck=[cards[z] for z in f['permanent']['deck']]
        owner,tape=parents[(i,r['policy']) if kind=='pairtrials' else i]
        assert s==owner and tape[start:r['last']+1]==[k for k,txt in f['actions']]
        assert r['partition']==(('retired-dev' if partition(s)=='dev' else 'train') if kind=='act' else split(s))
        assert r['first']==row and r['C']==len(f['cs']) and r['win']==(r['Y']>0)
        assert len(f['actions'])==r['last']-start+1 and r['entry']==f['opening']['hp']
        assert r['used']==sum(txt.startswith('DrinkPotion') for _,txt in f['actions'])
        e=dict(f['permanent'],deck=deck)
        assert key([e,r['enc'],r['room'],expand(cards,f['opening']),f['before'],r['entry']])==r['entrance']
        assert r['build']==key([sorted(deck,key=packed),sorted(e['relics'],key=packed),e['max'],e['belt']])
        series=[]
        for j,(k,board,slots) in enumerate(f['cs']):
            assert board['phase']=='PlayerTurnStart' and board['terminal'] is None and board['hp']>0
            assert public_fields(board) and start<=k<=r['last']
            if j:assert k>f['cs'][j-1][0]
            assert slots is None or len(slots)==len(board['enemies'])==len(set(slots))
            assert list(meta[row,:6])==[fi,k,board['hp'],r['Y'],1+len(board['enemies']),j]
            assert next_id[row]==(-2 if not r['TD'] else row+1 if j+1<len(f['cs']) else -1)
            b=expand(cards,board);assert key([b,deck])==r['obs'][j]
            series.append([k-start,b]);row+=1
        assert r['trace']==key([s,r['policy'],r['entrance'],f['actions'],series,r['Y'],r['win'],f['after']])
        turns=[b['turn'] for _,b in series]
        assert r['TD']==(bool(series) and turns[0]==2 and all(y-x==1 for x,y in pairwise(turns)))
    assert row==len(meta)==v['counts'].get('C',0)
    assert len(ix['same'])+len(ix['fights'])==v['counts'].get('physical',0)
    ct.update(C=row,physical=v['counts'].get('physical',0),negative=int((loss<0).sum()))
    return ct
def group(work):
    name,block,files=work
    gate(1200000000,True)
    refs=[pin(f) for f in files]
    dest=X/'validation'/name/f'{block}-{len(files)}.json'
    if dest.exists():
        v=read(dest)
        assert v['parts']==refs
        return v['counts']
    c=Counter();gc.collect();gc.disable()
    for ref in refs:c.update(audit(ref))
    put(dest,dict(parts=refs,counts=c,code=sha(HERE/'rp_audit.py'),at=now().isoformat()))
    return c
def run(names,n):
    todo=[];at=time.perf_counter();c=Counter()
    for name in names:
        files=sorted((X/'shards'/name).glob('*/ready.json'))
        # Audit only immutable numbered blocks or a final tail after producers drain.
        mode=name in ('fresh','third-legacy') or name.startswith('third-fresh')
        if mode and not (X/'production-end.json').exists():
            filemap={int(p.parent.name):p for p in files};files=[]
            for j in range(len(filemap)):
                if j not in filemap:break
                files.append(filemap[j])
            files=files[:len(files)//32*32]
        todo.extend((name,i//32,files[i:i+32]) for i in range(0,len(files),32))
    with ProcessPoolExecutor(n) as pool:
        for i,counts in enumerate(pool.map(group,todo),1):
            c.update(counts)
            if i%8==0 or i in (1,len(todo)):print(i,len(todo),c,time.perf_counter()-at,flush=True)
if __name__=='__main__':run(sys.argv[2:],int(sys.argv[1]))
