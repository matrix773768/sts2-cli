"""Versioned, world weighted, surviving joint distributions. Never open confirm here."""
from prepare_or import *
import subprocess
import numpy as np
def cell(k,h,p,g):
    return int(g>=100)+int(g>=180) if k=='Shop' else 2*(int(h>=.50)+int(h>=.8))+int(p>=1)
def family2(k,e):
    return ('Weak' if e.endswith('_WEAK') else 'Normal') if k=='Monster' else k
def index(records):
    groups=defaultdict(lambda:defaultdict(list))
    prog=defaultdict(lambda:defaultdict(list))
    for s,ls in records:
        for g,t,kind,e,h,p,c,y,l,q,d,w in ls:
            if kind=='progress':
                if e!='Boss':prog[g,t][s].append(w)
                continue
            if kind=='Special':continue
            k=family2(kind,e)
            for i in (t,2):
                for enemy in (e,'*'):
                    for j in (cell(k,h,p,c),-1):
                        groups[g,i,k,enemy,j][s].append((y,l,q,d,w))
    return groups,prog
def empirical(xs):
    if not xs:return None
    a=np.asarray([(*x,1/len(v)/len(xs)) for v in xs.values() for x in v])
    z=a[a[:,0]==1]
    if len(z)==0:return (1.,np.zeros((3,4)))
    mass=z[:,-1].sum()
    z=z[np.argsort(z[:,1],kind='stable')]
    b=np.cumsum(z[:,-1])/mass
    a=b-z[:,-1]/mass
    out=[]
    for l,r in ((0.,.5),(.5,.85),(.85,1.)):
        w=np.maximum(0.,np.minimum(b,r)-np.maximum(a,l))/(r-l)
        out.append(w@z[:,1:5])
    return (float(max(0.,1.-mass)),np.stack(out))
def blend(old,new,alpha):
    if new is None:return old
    if old is None:return new
    d,a=old;f,b=new
    s=(1.-d)*(1.-alpha);t=(1.-f)*alpha
    return (d*(1.-alpha)+f*alpha,(a*s+b*t)/max(s+t,1e-15))
def fit(raw,fresh):
    h,pr=index(raw)
    j,pj=index(fresh)
    out={};count=0
    for (g,t),values in pr.items():
        b=np.mean([np.mean(v) for v in values.values()])
        recent=pj[g,t]
        if len(recent)>=3:b+=(np.mean([np.mean(v) for v in recent.values()])-b)*len(recent)/(len(recent)+24)
        out[g+str(t)]=dict(center=float(b),laws={},progress=[len(values),len(recent)])
    keys=sorted((g,k,e) for g,i,k,e,c in h if i==2 and c==-1 and e!='*')
    cache={}
    def distribution(key):
        if key not in cache:cache[key]=empirical(h.get(key))
        return cache[key]
    for g,k,e in keys:
        for t in (0,1):
            if k=='Boss' and not t:continue
            table=out[g+str(t)]['laws'].setdefault(k,{})
            data=dict(n=len(h[g,t,k,e,-1]),all_n=len(h[g,2,k,e,-1]),cells=[])
            table[e]=data
            for c in range(3 if k=='Shop' else 6):
                # Family-resource prior plus adjacent-stage enemy and local stage observations.
                stages=[(2,'*',-1,0),(2,'*',c,3),(2,e,c,22),(t,e,c,14)]
                v=None;ns=[]
                for i,en,ci,tau in stages:
                    key=(g,i,k,en,ci)
                    n=len(h.get(key,{}));ns.append(n)
                    if n:v=blend(v,distribution(key),n/(n+tau))
                extra=j[g,t,k,e,c]
                if len(extra)>=2:
                    v=blend(v,empirical(extra),len(extra)/(16+len(extra)))
                    count+=1
                data['cells'].append([ns+[len(extra)],v[0],v[1].tolist()])
    return dict(tables=out,changed=count,levels=[3,22,14,16],update_min=2,growth_tau=24,tail=[.5,.35,.15])
class Observe:
    def __enter__(self):
        meta=load(U/'observer.json');p=A/meta['path']
        assert digest(p)==meta['sha256']
        self.proc=subprocess.Popen([p],stdin=subprocess.PIPE,stdout=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
        return self
    def __exit__(self,*args):
        self.proc.stdin.close()
        assert self.proc.wait(timeout=15)==0
    def get(self,a):
        w=a['world']
        self.proc.stdin.write(orjson.dumps(dict(seed=a['seed'],tape=w['tape']))+b'\n')
        self.proc.stdin.flush()
        row=orjson.loads(self.proc.stdout.readline())
        assert row['fp']==w['hash'] and row['end']==w['ov_end'] and row['death']==(a['status']=='Death')
        for f,z in zip(row['fights'],w['settled'],strict=True):
            assert [f[k] for k in ('enc','i','win','floor','room')]==[z[k] for k in ('enc','entry_step','win','floor','room')]
        row['end_region']=w['ov_end']['region']
        return row
def refresh():
    fresh=[]
    with Observe() as reader:
        for s,k,h,*_ in load(U/'pilot.json')['rows']:
            f=U/'pilot'/f'{s}-{k}.gz'
            assert digest(f)==h
            a=load(f);row=reader.get(a)
            vals,z=measure(row)
            assert not z
            fresh.append([s,vals])
    return fresh
def calibration(data,model):
    stat=defaultdict(lambda:np.zeros(4))
    for s,ls in data:
        for g,t,kind,e,h,p,c,y,*_ in ls:
            k=family2(kind,e)
            if k in ('progress','Special'):continue
            law=model['tables'][g+str(t)]['laws'][k].get(e)
            if not law:continue
            est=law['cells'][cell(k,h,p,c)][1]
            stat[g+'-'+k]+=np.asarray([1,1-y,est,((1-y)-est)**2])
    return {k:v.tolist() for k,v in stat.items()}
def main():
    guard()
    mode=sys.argv[1]
    assert mode in ('initial','updated')
    x=U/'observations.gz'
    assert digest(x)==load(U/'anchors.json')['records']
    src=load(x)
    fresh=[] if mode=='initial' else refresh()
    a=fit(src,fresh)
    a['prior']=digest(x)
    a['mode']=mode
    if fresh:
        a['engineering']=digest(U/'pilot.json')
        a['before']=calibration(fresh,load(U/'initial.json'))
        a['after']=calibration(fresh,a)
        save(U/'engineering.gz',fresh)
    a['historical']=calibration(src,a)
    put(U/(mode+'.json'),a)
    print(mode,a['changed'],len(src),len(fresh),elapsed())
if __name__=='__main__':main()
