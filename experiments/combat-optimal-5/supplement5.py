"""Join only offline supplemental certificates. The 07:18 lock, REAL and
REAL-BOUNDS are immutable. Keep all prior intervals and all failed attempts."""
from rescue5 import *
def summary(save=False):
    rows={int(r['rank']):r for r in csv.DictReader((DOC/'REAL-BOUNDS.csv').open())if r['domain']=='dev'and r['contract']=='fixed'}
    assert len(rows)==55
    best={k:dict(k=k,initial=r['proof'],lower=r['lower'],prior=r['upper'],upper=r['upper'],source=r['hi_source'],result=r['proof'])for k,r in rows.items()}
    out=[]
    def offer(k,y,d,h,t,tag,v,peak,cpu):
        x=best[k]
        assert F(y['value'])>=F(x['lower'])
        file=d/('native.gz'if (d/'native.gz').exists()else 'index-native.gz')
        a=read(file)
        assert a['run']==a['again']
        b=a['run']
        rel=d.relative_to(J).as_posix()
        if not x['upper']or F(y['value'])<F(x['upper']):
            x.update(upper=y['value'],source=rel,result='equal'if y['value']==x['lower']else 'interval')
        out.append(dict(k=k,h=h,t=t,label=tag,root=v,lower=x['lower'],value=y['value'],eq=int(x['lower']==y['value']),states=y['states'],
            solver_ms=cpu/1e6,peak=peak,check_ms=y['cpu']/1e6,read_peak=y['peak'],steps=len(b['tape']),dead=b['dead'],loss=b['loss'],directory=rel))
    for k,file in [(14170,'recheckB.json'),(15490,'../floor.json'),(32337,'recheckC.json')]:
        d=next((A/str(k)).glob('*/summary.json')).parent
        x=read(d/'summary.json')
        z=read(d.parent/'confirm.json')['value']
        assert x['lo']==best[k]['lower']==x['exact']['value']==z['value']==read(d/file)['value']
        assert x['root']==sha(raw(real(k)))and x['policy']==hashfile(d/'choice.txt')and z['states']==x['exact']['states']
        offer(k,z,d,x['h'],x['t'],'attain',x['root'],x['peak'],x['cpu'])
    for path in ['rescue/*/*','relaxed/*/*/*','rolling/*/*/*']:
        for p in sorted(J.glob(path+'/result.json')):
            q=read(p);v=q['case'];k=v['k'];d=p.parent
            if q['status']not in ('interval','equal','reader-cap'):continue
            a=q['audit']
            if (d/'review.json').exists():a=read(d/'review.json')
            if (d/'bulk.json').exists():
                z=read(d/'bulk.json')
                if 'value'in a:assert a['value']==z['price']['value']
                assert z['native']==hashfile(d/'index-native.gz')
                a=z['price']
            assert v['frame']==sha(raw(real(k)))and q['policy']==hashfile(d/'policy.txt')and a['states']==q['boolean']['proof']
            if a['value']==best[k]['lower']:assert read(d/'floor.json')['value']==a['value']
            offer(k,a,d,v['h'],v['depth'],path.split('/')[0],v['frame'],q['peak'],q['cpu'])
    for r in best.values():
        if r['upper']:assert F(r['upper'])>=F(r['lower'])
    print(Counter(r['initial']for r in best.values()),Counter(r['result']for r in best.values()),len(out),sum(r['dead']for r in out),now(),flush=True)
    if save:
        sheet('REPRICE',out);sheet('SUPPLEMENT',list(best.values()))
    return best,out
if __name__=='__main__':summary('publish'in sys.argv)
