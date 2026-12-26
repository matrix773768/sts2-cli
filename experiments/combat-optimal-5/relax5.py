"""Explore the effect of dropping the costly lookahead order or shortening
the mandatory optimal prefix. Keep the previous (stronger) lower as arbiter."""
from rescue5 import *
import rescue5 as base,suffix5 as s,inspect
ROOT=J/'relaxed'
def build():
    src=inspect.getsource(s.build_sorted)
    src=src.replace("if h==0{self.floor.quote(m,1,r)?}else{ZERO}","ZERO").replace("'us16'","'fast16'")
    space=vars(s).copy()
    exec(src,space)
    space['build_sorted']()
def jobs():
    for x in read(FOLDER/'plan.json')['jobs']:
        if not x['depth']:continue
        if not any((p:=FOLDER/str(x['k'])/ver/'result.json').exists() and read(p)['status']=='equal'for ver in ('att16','us16')):yield x
def work(j,n):
    seq=list(jobs())[j::n]
    for tag,ver in [('direct','up16'),('rank','fast16'),('brief','fast16')]:
        base.FOLDER=ROOT/tag
        for x in seq:
            if tag=='brief'and x['h']==1:continue
            if any(read(y)['status']=='equal'for y in ROOT.glob(f"*/{x['k']}/*/result.json")):continue
            while ram()[1]<9000000000 and left()>2860:time.sleep(5)
            if left()<2860:return
            safe(10e9)
            base.trial(dict(x,h=1)if tag=='brief'else x,ver)
def report():
    out=[];work=[]
    for x in read(FOLDER/'plan.json')['jobs']:
        k=x['k']
        row=dict(k=k,h=x['h'],t=x['depth'],lower=x['lower'],direct='',rank='',brief='',original='',best='',source='',improved=0)
        for tag,d in [('original',FOLDER)]+[(v,ROOT/v)for v in ('direct','rank','brief')]:
            for p in sorted((d/str(k)).glob('*/result.json')):
                r=read(p);assert r['case']['frame']==x['frame']
                a=r.get('audit',{})
                work.append(dict(k=k,method=tag,ver=r['solver'],status=r['status'],cpu_ms=r['cpu']/1e6,price_ms=a.get('cpu',0)/1e6,keys=a.get('states',''),upper=a.get('value','')))
                if not a.get('value'):continue
                assert hashfile(p.parent/'policy.txt')==r['policy']
                u=a['value'];assert F(u)>=F(x['lower'])
                row[tag]=u
                if not row['best']or F(u)<F(row['best']):row.update(best=u,source=p.relative_to(J).as_posix(),improved=int(tag!='original'))
        out.append(row)
    sheet('RELAX',out);sheet('RELAX-WORK',work)
    print(Counter((r['best']!='',r['best']==r['lower'],r['improved'])for r in out),now())
if __name__=='__main__':
    if sys.argv[1]=='build':build()
    if sys.argv[1]=='go':work(*map(int,sys.argv[2:]))
    if sys.argv[1]=='report':report()
