"""Replay held deterministic controller actions through a fresh native probe only."""
from outpost import *
def cold(names='cut2,bundle-54,control55,rush2-test,hello-test',dest='LATE-CONTROLS'):
    report=[];seeds=set()
    with closing(gates8.Probe('g3'))as op:
        for loc in names.split(','):
            lock=get(loc+'/lock.json')
            n=0;active=0;random=0;hp=0
            for i,r in enumerate(lock['items']):
                if not i%64:guard()
                assert r['seed'] not in seeds;seeds.add(r['seed'])
                v=get(loc+'/'+str(i)+'.gz');assert v['ok']
                t,=op(**r);assert t==v['init']
                active+=bool(v['steps'])
                for line in v['steps']:
                    index=line['index']
                    assert 0<=index<len(t['detail'])
                    t,=op(actions=[index])
                    assert t==line['frame'],(loc,i,index)
                    cost=sum(max(0,b-e)for b,e in t['paid'])
                    assert cost==line['paid'] and 0<line['num']<=line['den']
                    random+=line['num']!=line['den'];n+=1;hp+=cost
            row=dict(ledger=loc,build=lock['tag'],trials=len(lock['items']),active=active,commands=n,random=random,paid=hp,sha=pin(OUT/loc/'lock.json'))
            print(row,flush=True);report.append(row)
    assert sum(r['trials']for r in report)==len(seeds)
    table(dest+'.csv',report)
if __name__=='__main__':cold(*sys.argv[1:])
