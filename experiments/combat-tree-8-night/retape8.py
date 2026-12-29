"""Reproduce only the already committed physical moves, without consulting any scoring policy."""
from blind8 import *
from natural8 import tickets,ticket
def retrace(v,z,x,extra=False):
    w=x['world'];seq=w['tape'];seed=z['seed']
    assert x['valid']and w['world']==seed and w['steps']==len(seq)
    a,=v.lab.act_proof.check([dict(seed=seed,native_tape=seq)])
    b,=v.lab.boundary_proof.check([dict(seed=seed,act2_replay=seq)])
    assert a['world']==seed and a['hash']==w['hash']
    assert b==x['proof']['boundary']and b['steps']==len(seq)and b['death']==(w['status']=='Death')
    assert b['milestones']==w['act2_milestones']and b['end']==w['ov_end']
    assert a['settlements']==[[s['actions'][-1][0],s['hp']]for s in w['settled']]
    assert a['drinks'][0]==sum(s['potions']for s in w['settled'])
    assert a['actions']==[row[:2]for s in w['settled']for row in s['actions']]
    assert len(w['settled'])==len(a['entries'])==len(w['ov_fights'])
    check=Counter(steps=len(seq),moves=len(a['actions']),fights=len(a['entries']),worlds=1)
    for j,(r,e,s)in enumerate(zip(a['entries'],w['ov_fights'],w['settled'],strict=True)):
        assert r==[e['step'],e['floor'],e['enc'],e['room'],s['boss'],s['entry']]
        if s['entry']!=e['entry']['hp']:check['pre_hook_difference']+=1
        if 'fights'in x:
            y=x['fights'][j]['result'];rows=y['rows']
            assert [p['a']for p in rows]==[q[1]for q in s['actions']]
            assert all(t['op']==q[2]for t,q in zip(rows,s['actions'],strict=True))
            assert 'gap'not in y and y['hp']==s['hp']
        if extra or s['entry']!=e['entry']['hp']:
            moves=[q[1]for q in s['actions']]
            frames=v.probe(seed=seed,prefix=seq[:r[0]],init=True,actions=moves)
            assert len(frames)==1+len(moves)and frames[-1]['settled']==s['hp']
            assert frames[0]['board']['hp']==s['entry']
            for k,(before,after,u)in enumerate(zip(frames[:-1],frames[1:],s['actions'],strict=True)):
                assert u[1]==after['index']and before['detail'][u[1]]==u[2]
                if 'fights'in x:assert after['paid']==rows[k]['paid']
            check['g3']+=1
    return check
def demo(key):
    roster=registry('dev')
    with closing(Verify())as v:
        for f in sorted((OUT/'live_check'/key).glob('*/*.gz')):
            x=read(f)
            info(x['arm'],x['i'],retrace(v,roster[x['i']],x['result'],x['i']==1))
def run(reserve=900):
    f=locked();roster=registry('natural');counts=defaultdict(Counter)
    chosen={(a,int(row['i']))for a in 'TK'if (DOC/f'REPLAY_{a}.csv').exists()for row in table(DOC/f'REPLAY_{a}.csv')}
    with closing(Verify())as v:
        for i in range(f['natural']):
            if remain()<reserve:info('reserve',i);break
            path=f'checkpoints/natural/{i:04}.json'
            if (OUT/path).is_file():continue
            batch={}
            for a in tickets(f,i):
                loc=OUT/ticket(a,i)
                if not loc.is_file():batch[a]=dict(state='missing');continue
                x=read(loc)
                assert x['i']==i and x['arm']==a
                z=batch[a]=dict(sha=digest(loc),state='partial')
                if not x.get('result',{}).get('valid'):continue
                c=retrace(v,roster[i],x['result'],(a,i)in chosen or i%16==0)
                counts[a].update(c);z.update(state='verified',**c)
            save(path,dict(at=now(),world=i,records=batch))
            if i%32==31:info('retaped',i+1,{a:c['fights']for a,c in counts.items()})
    info('natural',dict(counts))
if __name__=='__main__':
    if sys.argv[1]=='dev':demo(sys.argv[2])
    elif sys.argv[1]=='run':run(*map(int,sys.argv[2:]))
    else:raise ValueError('stage')
