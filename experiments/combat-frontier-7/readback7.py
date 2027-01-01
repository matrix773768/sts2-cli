"""Post-lock, descriptive. Observe the first virtual boundaries delivered to
the frozen scheduling method. No changes to menus, keys, actions or scoring."""
from hub7 import *
import truth7,f7_projector as engine
def main(folder,stop='0'):
    plan=checkpins('FROZEN')
    assert folder.isidentifier()and folder.startswith('readPlan')
    assert not (W/folder).exists()
    setup();guard(True)
    a='Plan'
    saved=engine.PhaseAware.select
    data=[]
    def watch(self,v,records):
        result=saved(self,v,records)
        data.append(dict(j=self.q['step'],first=[dict(hp=z['hp'],boundary=z.get('bound')if z['hp']is None else None,
            player=z.get('c_hp'))for z in self.first],rank=result,chosen=self.provisional))
        return result
    engine.PhaseAware.select=watch
    rows=panel('safety')
    cfg=engine.version(a)
    assert cfg==plan['versions'][a]
    if int(stop):rows=rows[:int(stop)]
    pulse(folder,True)
    with closing(engine.launch('cold7'))as e:
        rootCount=0
        for i,(r,b)in enumerate(rows):
            data.clear()
            x=e.run(b,cfg)
            z=dict(case=r,b=b,result=x,mode=a,cfg=e.opts,offline=None)
            record=truth7.semantic(z)
            logs=x['world']['search_log']
            checkpoints=[l for l in logs if l.get('f6',{}).get('result7',{}).get('focus')is not None]
            for item,l in zip(data,checkpoints,strict=True):
                y=l['f6']['result7']
                assert l['step']==item['j'] and y['focus']==item['rank'] and y['base']==item['chosen']
                assert all(k['hp']is not None or k['boundary']is not None for k in item['first'])
            log(W/folder/(r['id']+'.gz'),dict(sha=sig(record),data=data))
            rootCount+=len(data)
            if i%20==0:
                print(i,rootCount,flush=True);pulse(folder)
        log(H/'jobs'/(folder+'.json'),dict(n=len(rows),roots=rootCount,hash=digest(X/'readback7.py'),identity=e.identity(),end=pulse(folder)))
    print(len(rows),rootCount)
def compare_all(folder):
    checkpins('FROZEN')
    memo=get(H/'jobs'/(folder+'.json'))
    verified=get(H/'jobs/nativeFinal_0_0.json')
    expected={r['id']:r['digest'] for r in verified['results']if r['mode']=='Plan'}
    total=0
    assert memo['hash']==digest(X/'readback7.py')
    for r,b in panel('safety')[:memo['n']]:
        rec=get(W/folder/(r['id']+'.gz'))
        assert rec['sha']==expected[r['id']],r['id']
        total+=len(rec['data'])
    assert total==memo['roots']
    print('identical',memo['n'],total)
if __name__=='__main__':dict(run=main,check=compare_all)[sys.argv[1]](*sys.argv[2:])
