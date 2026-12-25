from reader3 import *
import gc
def rows(name):
    with (D/(name+'.csv')).open('r',encoding='utf8',newline='')as f:return list(csv.DictReader(f))
def values():
    out=defaultdict(F)
    for x in rows('ROOTS'):
        out[int(x['i']),int(x['a'])]+=F(x['weight'])*F(x['lower'])
    return out
def base(i,a):return dict(i=i,a=a,enc=IDS[i],deck=DECKS[a])
def main():
    old=read(ONE/'results/reader/7-D0.json')['reader']['v']
    parent={ (r['root'],r['deck']):r['lower']for r in csv.DictReader((PAR/'ROOTS.csv').open())}
    rr=[];op=[];depth=[];perf=[];dups=[];eq=0;un=[];target=cases(True)
    for i,a in target:
        doc=read(file(i,a));rv=read(review(i,a));assert rv['sha']==hashfile(file(i,a))
        common=base(i,a);t=doc['t'];seq=doc['layers'];last=seq[-1];v=rv['reader']['v']
        assert (doc['stationary']if not t else last['v'])=={r:[y,y,'0']for r,y in v.items()}
        native={r['root']:r for r in read(OUT/f'witness/{cell(i,a)}.gz')}
        assert set(v)==set(native)=={rid(g)for g in roots(i)}
        groups=defaultdict(lambda:[F(0),F(0)])
        for g in roots(i):
            k=rid(g);w=native[k];assert w['c']['win']==1
            if i<5 and (a<7 or a==28)or i==7 and not a:
                assert parent[k,DECKS[a]]==v[k];eq+=1
            rr.append(dict(**common,root=k,weight=F(1,len(v)),lower=v[k],upper=v[k],status='EXACT',t=t,first_checked=doc['first'][k],method='finite'if t else 'stationary',proof=rv['sha'],reader=hashfile(review(i,a)),witness_seed=w['seed'],loss=w['loss'],digest=w['digest']))
            xs,n=draws(a,0,deck(a));total=F(0)
            for h,b,p in xs:
                y=doc['op'][k+'/'+hand(h)];val=F(y['value']);total+=val*F(p,n)
                proven=[show(act)for act,c,l,u in y['menu']if u==y['value']]
                possible=[show(act)for act,c,l,u in y['menu']if l==y['value']and u!=l]
                assert show(y['pick'])in proven
                if possible:un.append((i,a,k,hand(h),len(possible)))
                weight=F(p,n*len(v))
                op.append(dict(i=i,a=a,root=k,hand=hand(h),bag=hand(b),weight=F(p,n),joint=weight,t=t,value=val,pick=show(y['pick']),paid=y['c'],proven='|'.join(proven),possible='|'.join(possible)))
                if a and COMB[a] and len(set(COMB[a]))==1:
                    id=COMB[a][0];cnt=h[id+4];groups[cnt][0]+=weight;groups[cnt][1]+=weight*val
            assert total==F(v[k])
        for cnt,(w,cost)in sorted(groups.items()):
            assert w==F(math.comb(len(COMB[a]),cnt)*math.comb(11,5-cnt),math.comb(len(COMB[a])+11,5))
            dups.append(dict(**common,seen=cnt,prob=w,conditional=cost/w,contribution=cost,mean=float(cost/w)))
        for x in seq:
            m=max(math.inf if u=='inf'else F(u)-F(l)for l,u,r in x['v'].values())
            ext=dict(zip('templates_generated hits hands cuts legal merged evaluated reveals enemy states keys'.split(),x['stats'],strict=True))
            depth.append(dict(**common,t=x['t'],max_width=m,closed=ok(x),bits=x['bits'],**ext,cpu=x['cpu'],ns=x['ns'],wall=x['wall'],peak=x['peak'],hostPeak=x['hostPeak'],bounds=json.dumps(x['v'],separators=(',',':'))))
        assert seq[0]['t']==6
        d6=seq[0];st=d6['stats']
        perf.append(dict(**common,t=t,states6=st[9],hands6=st[2],evaluated6=st[6],reveals6=st[7],bits6=d6['bits'],kernel6_ms=d6['ns']/1e6,final_states=last['stats'][9],bits=last['bits'],through_ms=sum(y['ns']for y in seq)/1e6,cpu_ms=sum(y['cpu']for y in seq)/1e6,wall_ms=sum(y['wall']for y in seq)/1e6,peak=max(y['peak']for y in seq),graph_wall_ms=doc['build']['wall']/1e6,witness=rv['witness'],draw=rv['reveals'],reader_edges=rv['reader']['counts'][1 if t else 2],reader_wall_ms=rv['reader']['wall']/1e6,upper_check_ms=rv['wall']/1e6))
        del doc;gc.collect()
    assert eq==127
    print('verified',len(rr),len(op),len(depth),eq,'possible',len(un),un[:3],now(),flush=True)
    for name,data in [('ROOTS',rr),('OPENING',op),('PERF',perf),('DEPTH',depth),('COPIES',dups)]:table(name,data)
if __name__=='__main__':main()
