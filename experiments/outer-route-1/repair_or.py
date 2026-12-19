"""Erratum 1. Resolve duplicated public map coordinates with the executed native move ID."""
from base_or import *
import watch_or,batch_or
def launch(role):
    import planner_or
    class Bound(planner_or.Planner):
        def begin(self):
            super().begin()
            self.arrived=None
        def decide(self,arm,q):
            d=q['decision'];p=q['public']
            if d['kind']=='rest' and arm[0] in 'PV':
                nodes=q['nodes']
                same=[i for i,z in enumerate(nodes) if z[0]==p['pos'] and z[1]=='RestSite']
                if len(same)>1:
                    live=[i for i in same if nodes[i][2]]
                    if self.arrived and self.arrived[0]==p['act'] and self.arrived[1] in same:
                        i=self.arrived[1]
                        assert i in live
                    else:
                        i,=live
                    # Disambiguate only coordinate matching. Adjacency, room kinds, and leaf values unchanged.
                    cp=nodes.copy()
                    for j in same:
                        if j!=i:cp[j]=[None,*nodes[j][1:]]
                    q=dict(q,nodes=cp)
            n,m=super().decide(arm,q)
            if d['kind']=='route':
                item,=[v for v in d['candidates'] if v['id']==n]
                self.arrived=(p['act'],item['node'])
            return n,m
    planner_or.Planner=Bound
    batch_or.launch(role)
if __name__=='__main__':
    if sys.argv[1:2]==['child']:
        assert sys.stdin.readline().strip()=='begin'
        sys.argv=sys.argv[2:]
        assert sys.argv==['batch_or','confirm','reverse']
        batch_or.launch=launch
        batch_or.main()
    else:
        stamp=U/'repair.json'
        if not stamp.exists():
            put(stamp,dict(t=elapsed(),lock=digest(U/'lock.json'),code=digest(Path(__file__)),
                incidents={x.name:digest(x) for x in sorted((U/'incidents').glob('*.json'))},
                preserved={x.name:digest(x) for x in sorted((U/'confirm').glob('*.gz'))}))
        assert load(stamp)['code']==digest(Path(__file__))
        watch_or.__file__=__file__
        sys.exit(watch_or.supervise(['batch_or','confirm','reverse']))
