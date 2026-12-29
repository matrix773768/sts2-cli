from lock import *
import trace9
# A history includes all commitments and individual conditional cylinders, never just a child value.
def follow(s,j,witness=None,original=None):
    t=s['trace'];seen={};hist=Counter();turn=t[0][0]
    features=['menu','conditions','prefix','transition','feature','other_node','other_branch']
    hits=dict.fromkeys(features,0.)
    def visit(i,j,m,level,cross,history):
        a=t[i][5][j]
        if not a[5]:hist['terminal'if a[1]=='terminal'else'unopened']+=m
        for l,r,*_ in a[6]:hist['rep']+=m*(r-l)
        for k,(l,p,u,_,_,way,*_) in enumerate(a[5]):
            y=m*p
            if u==trace9.NIL:hist['terminal']+=y;continue
            n=t[u];free=int(n[3]>1 and len(n[5])>1);event=free and n[0]>turn
            key=history+((tuple(a[0]),tuple(map(tuple,way))),)
            if free:hist['D'+str(level+1)]+=y
            if n[0]>=turn+2 and t[i][0]<turn+2:hist['secondturn']+=y
            if event and not cross:
                assert key not in seen;seen[key]=y;hist['cross']+=y
                if witness is not None:
                    nodes,events=witness;v=nodes[u][0]
                    for f,b in zip(features,[v[11]>v[10],v[7],v[14],events[i,j,k][-1],v[1],v[2],v[3]]):
                        if b:hits[f]+=y
            jj=n[4]
            if original is not None and u<len(original):
                assert original[u][0:4]==n[0:4]
                jj=original[u][4]
                assert n[5][jj][0]==original[u][5][jj][0]
            visit(u,jj,y,level+free,cross or event,key)
    visit(0,j,1.,0,False,())
    assert abs(sum(hist[k]for k in ('terminal','rep','unopened'))-1)<1e-9
    return hist,seen,hits
def order(s):
    return sorted(range(len(s['prices'])),key=lambda i:s['prices'][i][2])
def heads(s):
    return [s['win'],next(j for j in order(s)if j!=s['win'])]
def run():
    stamp=locked();data=[];factors=[];wdata=[];metrics=Counter();guard()
    for r,_ in roots('confirm'):
        k=r['key'];rawdata=get('held/'+k+'.gz')
        assert rawdata['lock']==stamp;metrics.update(rawdata['proof'])
        arms={key:q['s']for key,q in rawdata['arms'].items()}
        b=arms['archive']
        for key,s in arms.items():
            trace9.treeproof(s)
            for j,o in zip(order(s)[:2],s['mass'],strict=True):
                v=follow(s,j)[0]
                assert all(abs(o[i]-v[f])<1e-10 for i,f in enumerate('D1 D2 D3 D4 D5 D6 D7 cross terminal unopened rep'.split()))
        meta=dict(key=k,donor=r['donor'],cell=r['cell'],stage=r['stage'])
        orig=heads(b)
        for name in ['archive','fast','deep','suffix']:
            s=arms[name]
            for pos,j in enumerate(heads(s)):
                h,hits,_=follow(s,j);x=orig[pos]
                base,prev,_=follow(b,x)
                same,cur,_=follow(s,x)
                held={}
                if name!='suffix':
                    assert all(u[:2]==v[:2]for u,v in zip(s['prices'],b['prices'],strict=True))
                    fixed,tree,_=follow(s,x,original=b['trace'])
                    assert prev.items()<=tree.items()
                    held=dict(new_open=fixed['cross']-base['cross'],net_after_reselect=same['cross']-fixed['cross'],
                              root_switch=h['cross']-same['cross'])
                else:held=dict(new_open='',net_after_reselect='',root_switch='')
                common=sum(v for q,v in prev.items()if q in cur)
                data.append(dict(**meta,arm=name,rank=pos+1,j=j,old=x,flip=int(j!=x),tied=sum(abs(a[2]-s['prices'][j][2])<=1e-9 for a in s['prices']),
                    **{f:h[f]for f in 'D1 D2 D3 cross secondturn terminal rep unopened'.split()},batch=0,union=h['cross'],intersection=0,
                    old_path=same['cross'],same_hist=common,enter=same['cross']-common,leave=base['cross']-common,**held))
        h=arms['shared'];n=h['reuse'][0]
        names='card hit across_menu across_lane capacity eligible styles templates other_menu other_lane summed naive orders paths reused gas features random compare_ns chance_hit chance_cross event_ns hit_ns public public_hit refresh projection ask extra'.split()
        factors.append(dict(**meta,**dict(zip(names,n)),menus=h['work']['menus'],net=h['work']['net'],plans=h['reuse'][2],events=h['reuse'][3]))
        if (OUT/'witness'/f'{k}.gz').exists():
            z=get('witness/'+k+'.gz');assert z['lock']==stamp
            ns=[x for x in z['probes']if len(x)==3]
            ev={tuple(x[:3]):x for x in z['probes']if len(x)==8}
            assert len(ns)==h['work']['menus'] and len(ev)==n[17]
            for pos,j in enumerate(orig):
                hist,_,use=follow(b,j,(ns,ev))
                wdata.append(dict(**meta,rank=pos+1,cross=hist['cross'],**use))
    export('DEPTH.csv',data);export('SHARING.csv',factors)
    if len(wdata)==192:export('WITNESS.csv',wdata)
    info('independent totals',metrics)
    if not (OUT/'proof.json').exists():save('proof.json',dict(lock=stamp,metrics=metrics))
if __name__=='__main__':run()
