"""Same-root comparison. Withheld worlds price choices selected on distinct tickets."""
from lab_f6 import *
def fmt(a):return '.'.join(map(str,a))
def tot(x):return sum(x)/len(x)
def run(write):
    menu=[];pool=[];split=[];check=Counter();raw=[]
    for folder in ['roots','deep']:
        for path in sorted((W/folder/'J').glob('*.gz')):
            z=get(path);id=path.stem;w=z['result']['world']
            ref=get(ROOT/('paired'if (ROOT/'paired/c'/path.name).is_file()else'bench1')/'c'/path.name)['result']['world']
            assert w['tape']==ref['tape']and w['settled']==ref['settled']
            for l,t in zip(w['search_log'],ref['search_log'],strict=True):
                assert all(l.get(k)==t.get(k)for k in ['actor','stats','scores','prefixes','step','options','co','f5']if k!='f5')
                j=l['step'];f=l['f6'];s=l['stats'];a=f.get('offer')
                n=l['count'];group='forced'if not a else ('0'if n==0 else '1'if n==1 else 'many')+('-full'if s['steps']==192 else '-free')
                if folder=='roots':check[group]+=1
                info=dict(dataset=folder,id=id,j=j,group=group)
                if not a:
                    menu.append(dict(**info,actions=l['legal'],complete=n,prefixes=len(l['prefixes']),work=s['steps'],pending=s['budget_frontiers'],old=1,new=1,kept=1,added=0,displaced=0,notRepriced=0,query=0,choice='forced',previous=fmt(f['commit']),now=fmt(f['commit']),kind='',late=0))
                    continue
                plan=a['offline'];joint=plan['joint'];values=f['price']['values']
                old=[joint.index(p)for p in plan['old']if p in joint]
                new=[joint.index(p)for i,p in enumerate(a['words'])if values[i]!=None or i==0]
                allidx=list(dict.fromkeys(old+new))
                assert old[0]==new[0]==0 and len(plan['keys'])==len(set(plan['keys']))==24
                past=set(map(tuple,plan['old']));present={tuple(joint[i])for i in new}
                k=f['shadow'];pick=joint.index(a['words'][k]);lines=f['offline']
                late=sum(r['c']!=None and r['terminal']!=None for u in f['price']['evidence']for r in u)
                menu.append(dict(**info,actions=l['legal'],complete=n,prefixes=len(l['prefixes']),work=s['steps'],pending=s['budget_frontiers'],
                    old=len(past),new=len(present),kept=len(past&present),added=len(present-past),displaced=len(past-present),notRepriced=len(past)-len(old),query=a['active'],
                    choice=a['kinds'][k],previous=fmt(joint[0]),now=fmt(joint[pick]),kind='|'.join(a['kinds']),late=late))
                assert all('hp'in v and v['tape'][:len(word)]==word for word,row in zip(joint,lines,strict=True)for v in row)
                raw.append((folder,len(lines)*24,f['terminal_ns']))
                def scores(i,test):
                    seq=lines[i][8:]if test else lines[i][:8]
                    return [tot([v[p]for v in seq])for p in ('hp','won','potions')]
                choose=lambda x:max(x,key=lambda i:scores(i,False)[0])
                u,v,y=map(choose,[old,new,allidx])
                for i,row in enumerate(lines):
                    p=joint[i];aidx=a['words'].index(p)if p in a['words']else None
                    pool.append(dict(**info,word=fmt(p),O=int(i in old),N=int(i in new),extra=int(p in plan['extra']),
                        kind=''if aidx==None else a['kinds'][aidx],quote=''if aidx==None else values[aidx],
                        train=scores(i,False)[0],test=scores(i,True)[0],wins=sum(r['won']for r in row[8:]),potions=sum(r['potions']for r in row[8:])))
                for test in (False,True):
                    a0,b0,c0,x0,x1=[scores(i,test)[0]for i in (u,v,y,0,pick)]
                    gain,loss,cost0,cost1=c0-a0,c0-b0,a0-x0,b0-x1
                    assert x1-x0==gain-loss+cost0-cost1
                    if not test:assert min(gain,loss,cost0,cost1)>=0
                    pairs=list(zip(lines[0],lines[pick]));pairs=pairs[8:]if test else pairs[:8]
                    split.append(dict(**info,test=int(test),changed=int(k>0),winnerO=fmt(joint[u]),winnerN=fmt(joint[v]),winnerJ=fmt(joint[y]),
                        gain=gain,lost=loss,oldMiss=cost0,newMiss=cost1,delta=x1-x0,rescue=sum(a['won']<b['won']for a,b in pairs),
                        drop=sum(a['won']>b['won']for a,b in pairs),drinks=sum(b['potions']-a['potions']for a,b in pairs)))
    print('groups',dict(check))
    assert sum(check.values())==290
    for n in (0,1):
        for changed in (None,1):
            r=[x for x in split if x['dataset']=='roots'and x['test']==n and changed in (None,x['changed'])]
            print(n,changed,len(r),[round(tot([x[k]for x in r]),5)for k in ('gain','lost','oldMiss','newMiss','delta')],[sum(x[k]for x in r)for k in ('rescue','drop','drinks')])
    print('runs',sum(z[1]for z in raw if z[0]=='roots'),sum(z[2]for z in raw if z[0]=='roots')/1e9)
    if write:
        table('MENUS',menu);table('U',pool);table('LOSS',split)
if __name__=='__main__':run('write'in sys.argv)
