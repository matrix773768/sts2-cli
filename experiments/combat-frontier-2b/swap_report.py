"""Marginal draw diagnostics, without conditioning the sample on later fight length."""
from swap import *
def describe(a,payload):
    head,pos=loadq(a)
    raw=inputs(a)['rows']
    assert not inputs(a)['issues']
    chrono=sorted(head['events'],key=lambda z:(z[0],z[1],z[2]))
    records={(r['s'],r['m'],r['idx']):r['metrics']for r in raw}
    roles={};mem={};acts={}
    side='R'if CELLS.index(a)%2==0 else 'P'
    examples={}
    if payload:
        fn=DEST/f'm-{a}.gz';mk=read(fn.with_suffix('.ok'))
        assert mk['sha']==digest(fn)and mk['Q']==digest(result(a))
        with gzip.open(fn)as fp:content=orjson.loads(fp.read())
        assert content['a']==a and len(content['rows'])==mk['cases']
        for i,t,ctx,scores,entries in content['rows']:
            c00,c01,c10,c11=map(F,scores)
            direct=(c00-c10+c01-c11)/2;draw=(c00-c01+c10-c11)/2
            assert c00-c11==direct+draw
            for s,m,idx,key in entries:
                assert (s,m,idx)not in acts
                acts[s,m,idx]=[i,t,ctx,scores,c11,direct,draw,c10-c11,c00-c01,c10-c11-c00+c01]
    payoff={r['master']:r for j in range(6)for _,_,r in unpack(path('pass',j,a))}
    for s,m,idx,z,off,key,u,c,dead,options,f in chrono:
        item=roles.setdefault((s,m),Counter())
        t,st,horizon,V,opt,menu=pos[key]
        if key not in mem:
            q={w:op.word(w)for w in menu}
            classes={w:category(a,*st,v)for w,v in q.items()}
            best0=min(value for w,(cost,value) in menu.items()if q[w][-1][0]!=side)
            best1=min((value for w,(cost,value) in menu.items()if q[w][-1][0]==side),default=INF)
            best2=min(value for w,(cost,value) in menu.items()if classes[w]not in ('P','R'))
            best3=min((value for w,(cost,value) in menu.items()if classes[w]in ('P','R')),default=INF)
            assert V==min(best0,best1)==min(best2,best3)
            mem[key]=(q,classes,best0,best1,best2,best3)
        q,classes,b0,b1,b2,b3=mem[key]
        g,h,b,e,d=st
        assert t==z and menu[u][0]==c and item['decisions']==idx
        w=q[u];tag=classes[u]
        actual=w[-1][0]==side;drawn=tag in ('P','R')
        schedule='two' if g[1]>0 and g[2]>0 else 'one'
        when='first'if z<2 else 'mid'if z<5 else 'late'
        charge=float(menu[u][1]-V)
        if item['turns']<z+1:
            assert item['turns']==z
            item['turns']+=1;item['turns_'+schedule]+=1;item['turns_'+when]+=1
            item['hit_'+when]=1
        item['decisions']+=1
        paid=min(c,64-item['damage_paid'])
        item['damage_paid']+=paid
        item['overkill']+=c-paid
        item['final']=payoff[s][m+'_hp']
        item['survived']=payoff[s][m+'_win']
        met=records[s,m,idx]
        for f0 in ('regret','event','target','other','delay','exchange','helps','failed','wrong_if_early'):
            item[f0]+=met[f0]
        assert abs(met['regret']-charge)<E
        def feat(prefix,x,yes,no,used):
            if yes!=INF:
                item[prefix+'legal']+=1
                item[prefix+'essential']+=int(no>V)
                item[prefix+'available']+=float(no-V)
                item[prefix+'missed']+=float(no-V)if not used else 0.
                item[prefix+'forced']+=float(yes-V)if used else 0.
            item[prefix+'used']+=used
            item[prefix+'inside']+=float(x-(yes if used else no))
        feat('key_',menu[u][1],b1,b0,actual)
        feat('all_',menu[u][1],b3,b2,drawn)
        if actual:
            item['first_use']+=int(len(w)==1);item['late_use']+=int(len(w)>1)
            item['kill_use']+=int(tag=='kill')
            item['shuffle']+=int(not sum(b)and drawn)
            item['time_use']+=t+1;item['key_delay']+=met['delay']
        for sub in [when,schedule]:
            item['paid_'+sub]+=paid;item['loss_'+sub]+=charge
            item['use_'+sub]+=actual
        if m=='T':
            for k0 in ('miss','rank','fix','harm','proven_better'):item[k0]+=met[k0]
            fee,qa=menu[f];now=fee-c;benefit=float(menu[u][1]-qa)
            item['pay_more']+=max(now,0);item['pay_less']+=max(-now,0)
            item['saving_more']+=benefit if now>0 else 0.
            item['saving_less']+=benefit if now<0 else 0.
            item['saving_same']+=benefit if now==0 else 0.
            for sub in (when,schedule):
                item['fix_'+sub]+=met['fix'];item['harm_'+sub]+=met['harm']
            if f!=u and benefit:
                label='correct'if benefit>0 else 'damage'
                k0=(a,label)
                if k0 not in examples or abs(benefit)>abs(examples[k0]['gain']):
                    examples[k0]=dict(a=a,master=s,label=label,turn=z+1,key=key,player=m,hand=op.hand(h),bag=op.hand(b),g=g,
                        energy=e,block=d,word=op.show(w),alternative=op.show(q[f]),immediate=c,new_fee=fee,
                        future=float(menu[u][1])-c,new_future=float(qa)-fee,gain=benefit)
        if payload and w[-1][0]in ('P','R'):
            note=acts.pop((s,m,idx))
            i,t0,ctx,scores,c11,direct,draw,conditional,without,inter=note
            assert t0==horizon and c11==menu[u][1]
            assert orjson.dumps(ctx)==orjson.dumps(point_of_use(a,st,w))
            terms0=dict(casts=1,direct=float(direct),draw=float(draw),with_payload=float(conditional),without_payload=float(without),
                interaction=float(inter),adverse=int(draw<0),adverse_hp=float(min(0,draw)),positive=float(max(0,draw)))
            for prefix in ['active_',w[-1][0]+'_']+(['used_']if actual else []):
                for k0,y in terms0.items():item[prefix+k0]+=y
            if m in ('T','D21')and actual:
                for label,value in [('direct',float(direct)),('draw',float(draw)),('negative',float(-draw))]:
                    if value<=0:continue
                    k0=(a,label)
                    if k0 not in examples or value>examples[k0]['value']:
                        examples[k0]=dict(a=a,master=s,label=label,turn=z+1,key=key,player=m,hand=op.hand(h),bag=op.hand(b),g=g,
                            energy=e,block=d,word=op.show(w),discount=i,value=value,prices=scores,effect=float(direct),reveal=float(draw))
    assert not acts
    for (s,m),v in roles.items():
        for f in ('key_','all_'):assert abs(v[f+'missed']+v[f+'forced']+v[f+'inside']-v['regret'])<E
        assert v['decisions']==payoff[s][m+'_segments']and v['damage_paid']==payoff[s][m+'_loss']
        if payload:assert v['used_casts']==v['key_used']
    return roles,list(examples.values())
def report(payload):
    safe();masters=sorted(validate()['seeds'])
    cx={};examples=[];fields=set()
    for a in CELLS:
        v,x=describe(a,payload);cx[a]=v;examples.extend(x)
        assert len(v)==5*360
        fields.update(*[set(y)for y in v.values()])
        print(a,len(fields),flush=True)
    fields=sorted(fields)
    name='SWAP' if payload else 'SWAP-PLAN'
    def uniform(t):
        keys=list(dict.fromkeys(k for u in t for k in u))
        return [{k:u.get(k,'')for k in keys}for u in t]
    cells=[];contrasts=[];totals=[];stats={}
    for a in CELLS:
        for m in M:
            mat=np.stack([[cx[a][s,m][k]for k in fields]for s in masters])
            stats[a,m]=mat
            cells.append(dict(a=a,deck=draw(a),actor=m,side='R'if a in CELLS[::2]else 'P',**dict(zip(fields,mat.mean(axis=0)))))
    def save_group(i,sel,score,role):
        row=dict(i=i,role=role,actor=sel)
        for k,j in enumerate(fields):
            col=score[:,k]
            row[j]=col.mean()
            if j in ('final','survived','regret','turns','key_missed','key_forced','all_missed','all_forced','delay',
                     'target','loss_two','loss_one','loss_first','loss_late','key_used','active_draw','used_direct','used_draw'):
                row[j+'_lo'],row[j+'_hi']=np.quantile(weights@col,[.025,.975])
        return row
    weights=np.random.default_rng(698383).multinomial(360,np.ones(360)/360,size=B)/360
    for k,subset in enumerate([PAIRS]+[[u]for u in PAIRS]):
        for tag,x,y in [('DT','D21','T'),('AT','A21','T'),('TP','T','P'),('DA','D21','A21')]:
            z=[np.mean([stats[p[j],x]-stats[p[j],y]for p in subset],axis=0) for j in (0,1)]
            for m,u in zip(('R','P','R-P'),z+[z[0]-z[1]]):contrasts.append(save_group(k,tag,u,m))
        if k==0:
            for m in M:
                for j,role in enumerate(('R','P')):
                    z=np.mean([stats[p[j],m]for p in subset],axis=0)
                    totals.append(save_group(k,m,z,role))
    for tag,u in [('CELLS',cells),('EXAMPLES',uniform(examples)),('DIFF',contrasts),('MEANS',totals)]:
        save(DOC/f'{name}-{tag}.csv',u)
    for row in contrasts[:3]:
        print(row['role'],*[round(row[x],4) for x in ('final','final_lo','final_hi','regret','key_missed','key_forced','delay','turns','loss_two','loss_late')])
if __name__=='__main__':report('payload'in sys.argv)
