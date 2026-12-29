"""Public diagnostic and replicated P on development entries only."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from local10 import *
import panel9 as p
p.proof.ac.OUT=p.proof.h.OUT=OUT
from plan8 import cohort
from contextlib import closing
def main(n,work=None):
    verify()
    dev=cohort('dev',192)
    with closing(p.proof.Verify()) as v:
        for j in range(n) if work is None else work:
            for cell in (('2Boss','1Elite','1Boss','2Elite','1Normal','2Normal','1Weak','2Weak') if work is None else ('2Boss','1Boss','2Elite','1Elite')):
                key=f'scout/{cell}-{j}.gz'
                if (OUT/key).exists() or j>=len(dev[cell]):continue
                r=p.development(v,dev[cell][j]);b=r['prefix'];v.ref.last=None
                x=v.battle(b,v.cfg)
                assert x['verification']=='FULL' and x['verified']
                w=x['world']; log=w['search_log']
                z=dict(tape=w['tape'],won=w['status']!='Death',settled=w['settled'][0]['hp'])
                v.independent(r,z)
                fr=v.probe(**p.hdr(b),init=True,actions=z['tape'])
                z.update(start=b['entry'],cell=cell,j=j,enc=b['enc'],public=r['public'],belt=r['frame']['board']['potions'],ops=[a['detail'][i]for a,i in zip(fr,z['tape'])],time=x['wall'],detail=log if j<2 else None,stats=[(x['turn'],x['count'],x.get('chosen'),x['stats']['steps'])for x in log])
                save(key,orjson.dumps(z))
                if j==0:info(cell,b['enc'],z['start'],z['settled'],z['belt'],z['drink'],round(z['time'],3))
            if j%10==0:info('scout',j,guard())
if __name__=='__main__':main(int(sys.argv[1]))
