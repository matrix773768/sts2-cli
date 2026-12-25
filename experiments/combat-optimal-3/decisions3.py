from tables3 import *
def metrics():
    v=values();out=[];turns=[];todo=[]
    for i,a in cases(True):
        data=read(bestfile(i,a))
        assert {s['master']for s in data}=={s for s,j,k,h in read(K/'design.json')['pairs']if j==i}
        for arm in 'PW':
            g=sorted((s for s in data if s['arm']==arm),key=lambda x:(x['root'],x['master']))
            x=np.array([r['loss']for r in g]);mean,l,u=contrast(x,draw(i));n=len(g);dead=n-sum(r['win']for r in g)
            ps=[p for row in g for p in row['log']]
            un=[p for p in ps if not p['resolved']]
            for r in g:
                for p in r['log']:
                    if not p['resolved']:todo.append(dict(i=i,a=a,arm=arm,master=r['master'],off=p['off'],lo=p['lo'],hi=p['hi']))
            cnt=Counter();cost=defaultdict(F)
            for p in ps:
                if p['hit']=='unknown' or not p['resolved']:lab='unresolved'
                elif p['hit']=='opt':lab='optimal'
                elif p['selection']is not None and not p['selection'][2]:lab='deviated'
                elif p['pool']=='opt':lab='available'
                elif p['pool']=='miss':lab='absent'
                else:lab='unclear'
                cnt[lab]+=1
                if p['resolved']:cost[lab]+=F(p['lo'])
            hit=cnt['optimal'];miss=len(ps)-hit-len(un)
            tot=sum(cost.values(),F(0));stats={}
            for k in ['available','absent','deviated','unclear','unresolved']:
                stats[k]=cnt[k];stats[k+'_rate']=cnt[k]/n;stats[k+'_hp']=float(cost[k]/n)if k!='unresolved'else ''
            picked=[p for p in ps if p['selection']and p['selection'][1]=='opt']
            out.append(dict(**base(i,a),arm=arm,n=n,deaths=dead,mean=mean,lo=l,hi=u,V=float(v[i,a]),gap=mean-float(v[i,a])if not dead else '',segments=len(ps),optimal=hit,miss=miss,miss_rate=miss/n,per_miss=float(tot/miss)if miss else '',per_fight=float(tot/n)if not un else '',pool_opt=sum(p['pool']=='opt'for p in ps),complete=sum(bool(p['complete'])for p in ps),prefix_only=sum(bool(p['prefix'])and not p['complete']for p in ps),selected_opt=len(picked),executed_opt=sum(p['hit']=='opt'for p in picked),no_options=sum(not p['n']for p in ps),same_hand=sum(p['same']>=2 for p in ps),same_miss=sum(p['same']>=2 and p['hit']=='miss'for p in ps),**stats))
            if i==0 and a in (0,1,7,10,28):
                for t in range(1,1+max(y['turn']for y in ps)):
                    m=[y for y in ps if y['turn']==t and y['hit']=='miss']
                    turns.append(dict(a=a,arm=arm,turn=t,n=n,miss=len(m),more_S=sum(p['act'].count('S0')>max(z.count('S0')for z in p['ties'])for p in m),higher_bid=sum(p['score']is not None and p['top']is not None and p['score']>p['top']for p in m),available=sum(y['pool']=='opt'for y in m),per_fight=float(sum(F(p['lo'])for p in m)/n)))
    print('uncertain',len(todo),'sum',sum(x['segments']for x in out),now(),flush=True)
    table('DECISIONS',out);table('TURNS',turns)
    if todo:table('UNRESOLVED',todo)
    else:(D/'UNRESOLVED.csv').open('x').write('i,a,arm,master,off,lo,hi\n')
def timing():
    data=read(K/'timing/rate/serial.json')
    out=[]
    def show_stats(a,group,arm,items):
        y=[r['wall']/1e6 for r in items]
        out.append(dict(a=a,deck=DECKS[a],scope=group,arm=arm,n=len(y),cpu_ms=sum(x['cpu']for x in items)/1e6,wall_ms=sum(y),median_ms=np.median(y),p95_ms=np.percentile(y,95),inner_median_ms=np.median([r['ns']for r in items])/1e6 if 'ns'in items[0]else ''))
    for a in sorted(set(x['a']for x in data)):
        for mode in (1,3):show_stats(a,'offline6','draw_first'if mode==1 else 'general',[x for x in data if (x['a'],x['mode'])==(a,mode)])
    data=read(K/'timing/rate/online.json')
    for a in sorted(set(x['a']for x in data)):
        for arm in ['P','W','Exact']:
            g=[x for x in data if x['arm']==arm and x['a']==a]
            show_stats(a,'battle',arm,g)
            if arm=='Exact':
                show_stats(a,'first',arm,[x['parts'][0]for x in g])
                show_stats(a,'reuse',arm,[p for x in g for p in x['parts'][1:]])
    table('ONLINE',out)
if __name__=='__main__':metrics();timing()
