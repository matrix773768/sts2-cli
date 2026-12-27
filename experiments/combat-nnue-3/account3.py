"""Exact conditional decomposition on stored outer draws. No new draws,
selection or training. A counterfactual failure is explicitly unresolved."""
from series3 import *
def build_reader():
    import build1 as b
    d=OUT/'account'
    guard()
    d.mkdir()
    s=(OUT/'reader/reader.rs').read_text('utf8')
    s=b.replace(s,'pub(super) fn execute(){',(HOME/'src/decompose.rs').read_text('utf8')+'\npub(super) fn execute(){')
    s=b.replace(s,'"check"=>replay_whole','"ledger"=>decompose(&g,initial,&net,&mut x),\n            "check"=>replay_whole')
    save(d/'account.rs',s.encode())
    b.compile_one(d,'full',['--cfg','full','--extern','combat_math_engine=../reader/libcombat_math_engine.rlib','account.rs','-o','full.exe'])
def ledger():
    cfg=valid()
    result=[];events=[]
    for gen,older,new in [(2,'G1','G2a'),(3,'G2a','G3a')]:
        with service('account',older) as h:
            for r in sel('L',cfg):
                rank=r['rank']
                z=get(f'gaps{gen}/{rank}.gz')
                values={ (q['condition'],q['pos']):z['prices'][q['key']] for q in z['events']}
                for k,run in enumerate(load('L',r)):
                    b=run[new]
                    data=send(h,'ledger',r,b['salt'],len(b['steps']),*(v[2] for v in b['steps']))
                    assert data['B']==[[b['paid'],1,b['last']]]
                    rest=run[older]['paid']
                    count=0;price=0;missing=0
                    for pos,i,j,spent,before,after in data.get('V',[]):
                        q=values.pop((k,pos))
                        assert i==q['p'] and j==q['q']
                        price+=mean(q['delta'])
                        if before<0 or after<0:missing+=1
                        else:
                            if not missing:assert spent+before==rest
                            rest=spent+after
                            count+=before-after
                            events.append(dict(room=r['room'],gen=gen,rank=rank,condition=k,pos=pos,p=i,q=j,
                                already=spent,parent=before,switch=after,real=before-after,rescored=mean(q['delta']),
                                residual=before-after-mean(q['delta']),drink_difference=int(any(x in DRINK for x in q['menu'][j][1].to_bytes(q['menu'][j][2],'little')))-int(any(x in DRINK for x in q['menu'][i][1].to_bytes(q['menu'][i][2],'little')))))
                    net=run[older]['paid']-b['paid']
                    if not missing:assert rest==b['paid'] and count==net
                    result.append(dict(gen=gen,room=r['room'],rank=rank,condition=k,net=net,charge=count,price=price,unresolved=missing))
                assert not values
    table('REALIZED.csv',events)
    save('cold/conditional.gz',result)
    print('conditional',len(result),len(events),sum(v['unresolved'] for v in result))
if __name__=='__main__':
    if 'build' in sys.argv:build_reader()
    ledger()
