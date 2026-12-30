
"""Descriptive first-intervention decomposition on the original physical entrance."""
from lockbudget import *
from budgetreader import checkfight
def cases():
    f=locked();cold=get('read/cold/native.gz')['rows']
    paths=[];ctr=Counter()
    with closing(Connection('b3'))as h,closing(Paired())as obs:
        for r in f['rows']:
            ident=r['id'];scores=cold[ident]
            t=scores['T'];z=scores['R']
            if not z['changes']:continue
            cells={'T':t,'R':z}
            if len(z['changes'])>1:
                assert z['changes'][0]['at']==0
                y=h.run(r,active('match2',8,1))
                a=y['result'];seq=obs(**req(r),actions=a['tape'],init=True)
                moves=checkfight(a,seq,0,ctr,live=True)
                assert a['log'][0][-1]==get(f'native/full/main/{ident}.gz')['runs']['R']['result']['log'][0][-1]
                assert a['proof']['binding']['status']=='verified'
                save('isolate/'+ident+'.gz',orjson.dumps(y))
                cells['first']=dict(h=a['settled'],paid=a['paid'],pot=a['drink'],moves=moves,changes=z['changes'][:1])
                info(ident,[x['h']for x in cells.values()])
            for key,u in cells.items():
                paths.append(dict(id=ident,arm=key,hp=u['h'],paid=u['paid'],drink=u['pot'],
                    steps=orjson.dumps([p['at']for p in u['changes']]).decode(),moves=' | '.join(u['moves'])))
    export('TRACES.csv',paths)
    info(save('isolate.json',dict(lines=len(paths),checks=ctr)))
if __name__=='__main__':cases()
