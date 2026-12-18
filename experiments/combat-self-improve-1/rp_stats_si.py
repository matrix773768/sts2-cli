"""Equal-room estimates. One cluster per original start. Pair eligibility is contrast specific."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1')
from si import *
from inference1 import boot
import csv,io
from statistics import fmean
def csvout(name,rows):
    assert rows
    text=io.StringIO(newline='')
    w=csv.DictWriter(text,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    raw=text.getvalue().encode()
    assert b'Users\\' not in raw
    f=L/name
    if f.exists():assert f.read_bytes()==raw
    else:
        f.parent.mkdir(parents=True,exist_ok=True)
        temp=f.with_suffix('.tmp-'+str(time.time_ns()))
        temp.write_bytes(raw);temp.rename(f)
def flat(rows):
    return {(r['key'][0],r['key'][1]):{v['name']:v for v in r['answers']} for r in rows}
def grid(db):
    ids=sorted({s for s,r in db});raw=[]
    for (s,r),ans in sorted(db.items()):
        for n,q in sorted(ans.items()):
            raw.append(dict(id=ids.index(s),**{k:q[k] for k in ('room','enc','name','maximum','entry','hp','win','drinks','fairy','tail','low','C','first','tape','det','inner','cpu')},
                block=int('block' in q['offered']),exhaust=int('exhaust' in q['offered'])))
    return raw
def versions(g,seeds):
    def name(t,s):
        if t=='W':return W
        if t=='U':return tag('S',1,s)
        return tag(t[0],g//2 if t.endswith('m') else g,s)
    return {t:[name(t,s) for s in seeds] for t in ['W','U','F','S','Fm','Sm']}
METRICS=['hp','win','rescue','loss','both','gain','cost','drinks','tail','fairy','first','tape','low']
def delta(x,y):
    w=x['win'];v=y['win'];hp=x['hp']-y['hp']
    assert x['entry']==y['entry'] and x['root']==y['root']
    return [hp,w-v,int(w>v),int(w<v),hp*w*v,hp*w*(1-v),hp*v*(1-w),x['drinks']-y['drinks'],
            x['tail']-y['tail'],x['fairy']-y['fairy'],int(x['first']!=y['first']),int(x['tape']!=y['tape']),x['low']-y['low']]
def pair(db,names,label,common=False):
    terms=label.split('-')
    pairs=list(zip(*[names[l] for l in terms]))
    obs=[];swaps=Counter();missing=[]
    for (s,r),ans in sorted(db.items()):
        if (common and not set(sum(names.values(),[]))<=ans.keys()) or any(n not in ans for p in pairs for n in p):
            missing.append((s,r));continue
        vals=[]
        for j,p in enumerate(pairs):
            a,b,*old=[ans[l] for l in p];v=np.array(delta(a,b),dtype='f8')
            if old:v-=delta(*old)
            vals.append(v)
            for k in ('rescue','loss','tape','first'):
                swaps[(r,k,j)]+=int(v[METRICS.index(k)])
        group=np.stack(vals)
        obs.append((s,r,[*group.mean(0),*group[:,0],*group[:,1]]))
    keys=METRICS+[k+str(i+1) for k in ['hp','win'] for i in range(len(pairs))]
    clusters=sorted({s for s,room in db})
    tab=boot(obs,TIERS,clusters,26121991)
    data={g:dict(zip(keys,v)) for g,v in tab.items()}
    for g,t in data.items():
        assert abs(t['hp']['mean']-sum(t[h]['mean'] for h in ('both','gain','cost')))<1e-9
    info=dict(n=len(obs),ancestors=len({s for s,_,_ in obs}),requested=len(db),clusters=len(clusters),missing=len(missing),
          per_room={r:sum(q==r for s,q,x in obs) for r in TIERS},intervals=data)
    if len(terms)==2:info.update(transitions={r:{k:[swaps[r,k,j] for j in range(len(pairs))] for k in ('rescue','loss','first','tape')} for r in TIERS})
    return info
def subgroups(db,names):
    by=defaultdict(list)
    for (s,r),d in db.items():
        if not set(names['S']+names['F'])<=d.keys():continue
        x=d[names['S'][0]];hp=x['entry']/x['maximum']
        band=sum(hp>v for v in (.25,.50,.75))
        terms=[('enc',x['enc']),('entry_quartile',str(band+1))]
        if W in d:terms.extend(('W_'+k,str(int(k in d[W]['offered']))) for k in ('block','exhaust'))
        for group,val in terms:
            by[r,group,val].append(np.mean([delta(d[a],d[b]) for a,b in zip(names['S'],names['F'])],axis=0))
    return [dict(room=r,by=g,value=k,n=len(v),**dict(zip(METRICS,np.mean(v,axis=0)))) for (r,g,k),v in sorted(by.items())]
def rawmeans(db):
    by=defaultdict(list)
    for (s,r),d in db.items():
        for n,z in d.items():by[n,r].append(z)
    return [dict(name=n,room=r,n=len(v),**{k:fmean(z[k] for z in v) for k in ('hp','win','drinks','tail','fairy','low','C')},
             **{k:sum(z[k] for z in v) for k in ('inner','det','cpu')}) for (n,r),v in sorted(by.items())]
def trends(db,g,seeds):
    out=[]
    for h in range(1,g+1):
        for a,b in ['SF','SW','FW']:
            for r in TIERS:
                obs=[];sl=[]
                for (s,room),d in db.items():
                    if room!=r:continue
                    pairs=[(tag(a,h,i),W if b=='W' else tag(b,h,i)) for i in seeds]
                    if any(i not in d or j not in d for i,j in pairs):continue
                    vs=[delta(d[i],d[j]) for i,j in pairs]
                    obs.append(np.mean(vs,axis=0));sl.extend(vs)
                out.append(dict(gen=h,room=r,contrast=a+'-'+b,n=len(obs),**dict(zip(METRICS,np.mean(obs,axis=0))),
                    **{k+'_count':int(np.sum(sl,axis=0)[METRICS.index(k)]) for k in ('rescue','loss','first','tape')}))
    return out
TRANSFER=['act1','ready','reached','boss','clear','hp','max','gold','deck','potions','drinks','battles']
def transfer(x,names):
    table=[];db=[];issues=[]
    for i,row in enumerate(sorted(x['rows'],key=lambda a:a['seed'])):
        if 'issue' in row:
            issues.append(i);continue
        db.append({v['name']:v for v in row['bundle']})
        for v in row['bundle']:
            table.append(dict(id=i,name=v['name'],**{q:v[q] for q in TRANSFER}))
    pairs={};raw={}
    for name in ('W','F','S'):
        n=names[name][0]
        raw[name]={k:sum(r[n][k] for r in db) for k in TRANSFER}
    for contrast in ['SF','SW','FW']:
        a,b=[names[v][0] for v in contrast]
        values=[(j,'all',[r[a][q]-r[b][q] for q in TRANSFER]) for j,r in enumerate(db)]
        tab=dict(zip(TRANSFER,boot(values,['all'],range(len(db)),26121992)['all']))
        flips={k:[sum(r[a][k]>r[b][k] for r in db),sum(r[a][k]<r[b][k] for r in db)] for k in TRANSFER[:5]}
        pairs[contrast]=dict(intervals=tab,flips=flips)
    return dict(n=len(db),starts=len(x['rows']),unresolved=issues,totals=raw,pairs=pairs),table
def evaluate(pilot=False):
    safe(True);g=2 if pilot else plan()['g'];seeds0=seeds('pilot' if pilot else 'main')
    names=versions(g,seeds0);p=Z/('pilot' if pilot else 'confirm')
    x=obj(p/'audit.json.gz')
    assert x['source']==pin(p/'arena.json') and set(x['hashes'])==set(sum(names.values(),[]))
    db=flat(x['rows']);anc=sorted({s for s,_ in db})
    issues=[dict(id=anc.index(v['key'][0]),room=v['key'][1],issues=v['issues']) for v in x['rows'] if v['issues']]
    d={}
    for label in ['S-F','F-W','S-W','U-W','S-U','F-U','Sm-Fm','S-Sm','F-Fm','Sm-W','Fm-W','S-F-Sm-Fm']:
        d[label]=pair(db,names,label)
    d['common']=pair(db,names,'S-F',True)
    xtr=Z/('demo' if pilot else 'whole')/'verified.json.gz'
    tr,table=transfer(obj(xtr),names)
    data=dict(g=g,seeds=list(seeds0),solo=pin(p/'audit.json.gz'),transfer=pin(xtr),paired=d,whole=tr,issues=issues,
        panel=len(db),ancestors=len(anc),names=names,missing_bound='complete' if d['S-F']['missing']==0 else 'unknown post-combat maximum')
    if pilot:
        print('passed',len(table),len(grid(db)),flush=True)
        return
    dev=defaultdict(dict)
    for h in range(1,g+1):
        q=path('dev',h);v=obj(q/'audit.json.gz')
        assert v['source']==pin(q/'arena.json')
        y=flat(v['rows'])
        if h>1:assert set(y)==set(dev)
        for k,z in y.items():
            assert not set(dev[k])&z.keys()
            dev[k].update(z)
            assert len({r['root'] for r in dev[k].values()})<=1
    assert not set(anc)&{s for s,t in dev}
    rp_table12.RES=L
    csvout('paired.csv',[dict(contrast=k,room=r,metric=m,n=t['n'] if r=='balanced' else t['per_room'][r],**v)
        for k,t in d.items() for r,u in t['intervals'].items() for m,v in u.items()])
    csvout('strata.csv',subgroups(db,names))
    csvout('confirm.csv',rawmeans(db));csvout('whole.csv',table)
    csvout('dev.csv',rawmeans(dev));csvout('curves.csv',trends(dev,g,seeds0))
    emit('anon.json.gz',grid(db));emit('dev-anon.json.gz',grid(dev))
    emit('scores.json',data)
    print(d['S-F']['intervals']['balanced']['hp'],tr['totals'])
if __name__=='__main__':evaluate('pilot' in sys.argv)
