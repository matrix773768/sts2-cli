"""No winner-max as a value reference. Same choices retain paired zeros."""
from measure11 import *
ARMS=['Plan','KB','KA','K0']
def ci(t,g):
    return balanced([(r['donor'],'all',[r[k]for k in g]) for r in t],['all'])
def fixed(stage,out):
    locked=read(H/'fixedunion.gz')['info'];n={'Plan16':96,'Plus32':8,'Tree4':16}[stage]
    source=defaultdict(list);book=[];cases=[];compare=[];gates=[]
    for row in locked[:n]:
        k=row['root'];p=row['picks'];x=read(W/'fixed'/(k+'.gz'))
        fr=row['freeze'];z=read(W/'checks'/stage/(k+'.gz'))
        assert z['info']==row
        u=defaultdict(list)
        for r in sorted(z['rows'],key=lambda y:y['u']):u[r['a']].append(r)
        meta=dict(root=k,cell=row['cell'],donor=row['donor'])
        b=x['q']['board'];tags=dict(turn=b['turn'],step=x['t']['step'],hp0=b['hp'],enemies=sum(e['hp']>0 and e['hp']<1000000 for e in b['enemies']),
             intent=sum((e['attack'][0]*e['attack'][1])if e['attack']else 0 for e in b['enemies']),low=int(b['hp']<=30),
             anyReveal=int(any(o.get('event')is not None for o in x['arms']['Plan']['log']['prefixes'])),growth=int(any(dict(e['powers']).get('Strength',0)>0 for e in b['enemies'])),
             exhausted=len(b['exhaust']),transition=int(any(e['hp']>=1000000 for e in b['enemies'])))
        o=p['Plan'];ids=row['take'];mean=lambda i,col:st.fmean(v[col]for v in u[i])
        for i in ids:
            book.append(dict(**meta,index=i,word=str(x['t']['words'][i]),tickets=len(u[i]),hp=mean(i,'hp'),win=mean(i,'win'),
                immediate=mean(i,'immediate'),paid=mean(i,'paid'),drinks=mean(i,'drinks'),seconds=sum(t['s']for t in u[i]),**{m:fr[m]['c'][i] for m in ARMS}))
        cases.append(dict(**meta,**tags,n=len(x['t']['words']),tested=len(ids),**p,**{m+'HP':mean(i,'hp')for m,i in p.items()}))
        for m in fr:
            same=fr[m];c=same['c'];a=x['arms'].get(m);rule=a['log']['f6']['result7']if a else None
            pair=[(i,j)for i,j in itertools.combinations(ids,2) if None not in (c[i],c[j])]
            if pair:
                d=[mean(i,'hp')-mean(j,'hp') for i,j in pair];q=[c[i]-c[j] for i,j in pair]
                ma=[abs(o-y)for o,y in zip(d,q)]
                source[m].append(dict(**meta,mae=st.fmean(ma),bias=st.fmean(c[i]-mean(i,'hp')for i in ids if c[i]!=None),
                    price=st.fmean(abs(c[i]-mean(i,'hp'))for i in ids if c[i]!=None),
                    order=st.fmean(1. if y*v>0 else (.5 if not y*v else 0.) for y,v in zip(d,q))))
            if not a:continue
            pick=p[m];orig=x['arms']['Plan']['log']['f6']['result7']
            gates.append(dict(**meta,arm=m,initial=same['first'],pass2=same['provisional'],frozen=same['pick'],adaptive=pick,
                firstChange=int(same['first']!=fr['Plan']['first']),provisionalChange=int(same['provisional']!=fr['Plan']['provisional']),
                fixedChange=int(same['pick']!=o),focusChange=int(rule.get('focus')!=orig['focus'] or len(rule['steps'])!=len(orig['steps'])),
                adaptiveChange=int(pick!=o),accepted=int(a['log']['f6']['commit']==x['t']['words'][pick]),
                improved=int(mean(pick,'hp')>mean(o,'hp')),worse=int(mean(pick,'hp')<mean(o,'hp'))))
        for m,b0 in [('KB','Plan'),('KA','Plan'),('K0','Plan'),('KB','KA'),('KA','K0')]:
            a,b=p[m],p[b0];d=np.array([v['hp']-w['hp'] for v,w in zip(u[a],u[b],strict=True)])
            assert [v['key']for v in u[a]]==[v['key']for v in u[b]]
            compare.append(dict(**meta,a=m,b=b0,changed=int(a!=b),gain=d.mean(),se=d.std(ddof=1)/len(d)**.5,
                pp=100*(mean(a,'win')-mean(b,'win')),potion=mean(a,'drinks')-mean(b,'drinks'),
                saved=sum(v['win']>w['win']for v,w in zip(u[a],u[b])),lost=sum(v['win']<w['win']for v,w in zip(u[a],u[b]))))
    table(out+'_CANDIDATES',book);table(out+'_ROOTS',cases);table(out+'_GATES',gates);table(out+'_DELTA',compare)
    summary=[];pred=[]
    for m,b in dict.fromkeys((r['a'],r['b'])for r in compare):
        group=[r for r in compare if r['a']==m and r['b']==b]
        h,l,v,_,nd,_=ci(group,['gain','pp','potion']);g=[r['gain']for r in group]
        summary.append(dict(a=m,b=b,n=len(g),donors=nd,hp=np.mean(g),equalDonor=h[0],low=l[0],high=v[0],
                           pp=h[1],potion=h[2],changes=sum(r['changed']for r in group),wins=sum(r['saved']for r in group),
                           losses=sum(r['lost']for r in group),better=sum(j>0 for j in g),worse=sum(j<0 for j in g),
                           harm=sum(min(i,0)for i in g)/max(1,sum(i<0 for i in g))))
    for m,vals in source.items():
        agree=np.mean([r['freeze'][m]['pick']==r['freeze']['KB'if m.startswith('KB')else m[:2]if m[:2]in ARMS else 'Plan']['pick']for r in locked[:n]])
        a,l,v,*_=ci(vals,['mae','price','bias','order'])
        pred.append(dict(arm=m,n=len(vals),price=a[1],bias=a[2],difference=a[0],lo=l[0],hi=v[0],order=a[3],branchAgreement=agree))
    table(out+'_PRICES',pred);table(out+'_SUMMARY',summary)
    print(stage,round(sum(r['seconds']for r in book),2),sum(r['tickets']for r in book),[(r['a'],r['b'],r['changes'],round(r['hp'],3))for r in summary])
if __name__=='__main__':
    for stage,label in zip(['Plan16','Tree4','Plus32'],['FIX','TREE','DENSE']):fixed(stage,label)
