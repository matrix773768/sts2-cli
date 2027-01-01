"""Post-hoc counterexamples and rescues, kept separate from the unbiased candidate-pair panel."""
from pairs7 import *
def make_panel():
    group='second'
    rows=[]
    pairs=[('w1122Boss','Push','Wave2_2_0_6'),('w1122Boss','Push','Wave0_2_0_6'),('w1392Boss','Push','Wave0_2_0_6'),
        ('w1392Boss','Push','Wave2_2_0_6'),('w0242Boss','Push','Wave2_2_0_6'),('w0032Boss','Push','Wave0_2_0_6')]
    for i,(name,a,b)in enumerate(pairs):
        u,v=[get(W/'tidal'/m/(name+'.gz'))['result']['world']for m in [a,b]]
        x,y=next((x,y)for x,y in zip(u['search_log'],v['search_log'])if x['f6']['commit']!=y['f6']['commit'])
        j=x['step']
        assert j==y['step'] and u['tape'][:j]==v['tape'][:j]
        diff=[x['f6']['commit'],y['f6']['commit']]
        assert all(h in y['f6']['offer']['words']for h in diff)
        rows.append(dict(id=name,index=i,j=j,turn=x['turn'],cell='2Boss',words=diff,prefix=u['tape'][:j],a=a,b=b,
            actual=[w['settled'][0]['hp']for w in (u,v)],tags=[t['f6']['offer']['kinds'][t['f6']['pick']]for t in (x,y)]))
        print(rows[-1])
    log(H/'diagnose.json',dict(rows=rows,group=group))
def pilot():
    import labor7
    from horizon7 import plus
    original=labor7.Offline.candidates
    original_menu=labor7.Reuse.candidates
    def menu(self):
        return plus(self.q,original_menu(self),2)
    labor7.Reuse.candidates=menu
    labor7.run('lossPricing','flow1','diagnose','30','0-0-192-0,2-0-192-0,6-0-192-0,0-1-16-0,0-2-16-0')
if __name__=='__main__':
    if 'pilot'in sys.argv:pilot()
    else:make_panel()
