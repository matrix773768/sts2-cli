"""Offline decision replay. Feed only setup and actions strictly before the current decision.
Do not use the cut timer as warm in-fight latency: it includes restoring the prefix.
"""
from host5 import *
from contrast_f5 import clean,group
def cut(h,b,word):
    live=h.live
    h.cfg=PC|dict(ncut=True,reserve=0,frontier=False)
    h.offline=dict(audit_force=word)
    h.lab.pc=h.cfg
    e=h.engine
    live.paired.select(live.W)
    e.co=('RL',192,live.TAG)
    e.extract={};e.arm='L';e.od_inputs=[];e.od_cost=0
    q=live.nv.fight_job(b['seed'],b['prefix'],b['expected'])
    del q['prefix']
    q.update(act=b['act'],task='A',outer_query=dict(tp8_natural=True,prefix=b['prefix']),por_entry=True,
             act2_run=True,act2_chance=True,record=True,extended=True,audit_root_public=True,ov_record=True)
    start=tick()
    w,r=e.run(q,'B2-NBC')
    return dict(world=w,result=r,wall=(tick()-start)/1e9)
def worker(side,name):
    ref=side=='r'
    if ref:setup()
    with closing(pv.Verify()if ref else Host('cold1'))as p:
        print('ready',flush=True)
        for command in sys.stdin:
            if command.strip()=='done':break
            b,words=json.loads(command)
            receipts=[]
            for word in words:
                if ref:
                    p.ref.last=None
                    t=p.c.eng.cut(b,dict(PC,tx_force=word))
                else:t=cut(p,b,word)
                w=t['world']
                assert w['status']=='NightRoot'and w['tape']==word
                l,=w['search_log']
                assert l['step']==len(word)
                receipts.append(dict(log=l,extra=group(dict(result=t))[len(word)],elapsed=round(t['wall']*1e9)))
            print('@'+gzip.compress(encode(receipts),compresslevel=1).hex(),flush=True)
        if not ref:record(HOST/f'{name}-cut.json',p.identity())
def trial(name,num):
    guard(True)
    rows=[]
    with ExitStack()as ctx:
        workers={}
        for side in 'rc':
            p=ctx.enter_context(subprocess.Popen([sys.executable,'-B','-X','utf8',str(X/'cuts_f5.py'),'worker',side,name],
                cwd=X,stdin=-1,stdout=-1))
            ctx.callback(p.stdin.close)
            assert p.stdout.readline().strip()==b'ready'
            workers[side]=p
        def ask(mode,b,words):
            p=workers[mode]
            p.stdin.write(encode([b,words])+b'\n');p.stdin.flush()
            data=p.stdout.readline()
            assert data.startswith(b'@'),data[:140]
            return orjson.loads(gzip.decompress(bytes.fromhex(data[1:].decode())))
        jobs=get(HOST/'locked.gz')[:num]
        for m in 'rc':ask(m,jobs[0][1],[[]])
        for i,(case,b)in enumerate(jobs):
            guard()
            id=case['id'];z=get(W/f'paired/c/{id}.gz');w=z['result']['world']
            words=[w['tape'][:l['step']]for l in w['search_log']]
            order='rc'if i%2==0 else 'cr'
            result={side:ask(side,b,words)for side in order}
            record(W/name/(id+'.gz'),result)
            frames=get(W/f'review/c/{id}.gz')['frames']
            expected=group(z)
            for original,r,c in zip(w['search_log'],result['r'],result['c'],strict=True):
                step=original['step']
                source=r['log'];target=c['log']
                assert clean(source)==clean(target)and clean(r['extra'])==clean(c['extra'])==clean(expected[step])
                assert clean({k:v for k,v in source.items()if k!='submission'})==clean(original)
                u=source['submission'];word=original['f5']['commit']
                assert (u['committed']or [u['lead']])==word==target['f5']['commit']
                assert u['public']['board']==frames[step]['board']and u['public']['legal']==frames[step]['detail']
                rows.append(dict(id=id,step=step,order=order,mask=u['public']['masked'],menu=sig(u['public']),
                    commitment='.'.join(map(str,word)),queued=len(u['committed']),r=r['elapsed'],c=c['elapsed']))
            print(id,len(rows),flush=True)
        for p in workers.values():p.stdin.write(b'done\n');p.stdin.flush()
        for p in workers.values():assert p.wait()==0
    if num==32:table('CUTS',rows)
if __name__=='__main__':
    if sys.argv[1]=='worker':worker(*sys.argv[2:])
    else:trial(sys.argv[1],int(sys.argv[2]))
