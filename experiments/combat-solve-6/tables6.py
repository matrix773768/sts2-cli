from scope6 import *
from statistics import median
def combat(r,passed):
    k=r['case'];z=read(Z/'final/b1'/(k+'.gz'))['D'];cold=read(Z/'cold/b1'/(k+'.gz'))
    assert 'failed'not in cold
    ref=cold['refs']['D'];tape=z['states'];counts=Counter()
    seen=[];picked=[];cards=list(catalog())
    fields='edges nodes hits fast roots generated menus expanded support options reused sources truncated open'.split()
    rows=[];j=0
    for i,v in enumerate(z['quotes']):
        before=j;j+=len(v['path'])
        t=tape[j-1];s=list(map(int,t['state']));act=t['action']
        direct=t['label'].startswith(BL);potion=isdrink(s,act)
        reveal=direct or potion
        if reveal:
            assert t['den']==(33 if direct else 32736)
            y=tape[j]['state']
            counts['use']+=1;counts['outside']+=v['real_outside']
            seen.extend(cards[int(x)-1]for x in y[139:140 if direct else 142])
            if direct:picked.extend(seen[-1:])
        rows.append(dict(case=k,quote=i,offset=before,path='-'.join(map(str,v['path'])),reveal=int(reveal),**{n:v[n]for n in fields+['ns','den','unseen','real_outside','value']}))
        for n in fields:counts[n]+=v[n]
    assert j==len(tape)
    for t in tape:
        s=list(map(int,t['state']));a=t['action']
        if s[27]==18:
            if a==101:counts['skip']+=1
            else:
                assert 98<=a<=100
                counts['take']+=1;picked.append(cards[s[139+a-98]-1])
        if r['role']!='reg'and s[139]and s[27]!=18 and (a in (88,89,90,93)and s[41]or t['label'].startswith('generated:')):
            counts['play']+=1
    assert counts['support']==33*(counts['generated']-counts['menus'])+32736*counts['menus']
    return dict(case=k,role=r['role'],source=r['target'],id=r['key'][:16],room=r['room'],enemy=r['enc'],pair=int(len(r['pots'])==2),
        credit=int(passed),steps=j,sides=len(cold['sides']),loss=z['loss'],dead=z['dead'],drink=ref['drink'],discard=ref['discard'],self_cost=ref['card_loss'],
        shown='|'.join(seen),got='|'.join(picked),quotes=len(rows),wall=z['wall'],cpu=z['cpu'],**{n:counts[n]for n in ['use','outside','take','skip','play']+fields}),rows
def costs():
    out=[]
    for v in read(Z/'perf.gz'):
        data=v['micro'];t=v['quote']
        out.append(dict(case=v['case'],version=v['tag'],rep=v['run'],copy=data[0],menu=data[1],step=data[2],cache=data[3],expand=data[4],
            quote=t['wall']/5,cpu_quote=t['cpu']/5,wall=v['wall'],cpu=v['cpu'],cap=v['cap']))
    csv5(D/'COST.csv',out)
    rows=[];micro=[]
    for k,r in read(Z/'integration/r2.gz').items():
        for z,t in zip(r['real'],r['approx'],strict=True):
            assert z[0]==t[0]
            rows.append(dict(case=k,source='B'if r['direct']else 'P',offset=z[0],tickets='|'.join(map(str,t[1])),exact=r['value'],sample=t[2],error=t[3],
                path='-'.join(map(str,z[1])),changed=int(z[1][0]!=r['real'][0][1][0]),value=z[2],edges=z[3],forks=z[4],cpu=z[5],wall=z[6]))
        for act,vals in r['micro']:
            micro.append(dict(case=k,act=act,source='ordinary'if act!=r['action']else 'B'if r['direct']else 'P',**dict(zip(['copy','menu','step','cache','expand'],vals,strict=True))))
    csv5(D/'INTEGRATION.csv',rows);csv5(D/'MICRO.csv',micro)
def run():
    locked();sub=cases()
    v=read(Z/'release.gz');scan=read(Z/'scan.gz')
    ok={t['key']for t in v if t['passed']}
    b=[];q=[]
    for r in sub:
        z,rows=combat(r,r['key']in ok);b.append(z);q+=rows
    csv5(D/'BATTLES.csv',b);csv5(D/'QUOTES.csv',q)
    ids={r['rank']:r['case']for r in sub}
    rows=[];keys={};blocked=Counter();primary=Counter()
    arms={t['rank']:len(t.get('arms',[]))for t in read(Z/'breadth2.gz')}
    for r,x,y,t in zip(parent6(),read(Z5/'quotes/b1-all.gz'),scan,v,strict=True):
        assert x['key']==y['key']==t['key'];key=x['key'][:16]
        keys[key]=r['donor'];old=x['domain']['blocks'];prev='quote'in x;credit=int(t['passed'])
        why=t['blocks'];group=y['scope']
        if group=='target':
            group='joint'if BL in r['extra'] and ATT in r['pots']else 'blade'if BL in r['extra']else 'potion'
            if 'pair.codec'in old:group+='-pair'
        k=ids.get(r['rank'],'')
        if why:
            blocked.update((group,n) for n in why)
            primary[group,why[0]]+=1
        rows.append(dict(id=key,room=r['room'],group=group,s5=int(prev),raw=int('quote'in y),s6=credit,static=credit,menu=credit,quote=credit,
                         full=int(bool(k)and credit),case=k,binds=arms.get(r['rank'],''),old='|'.join(old),blocks='|'.join(why)))
    csv5(D/'MOVEMENT.csv',rows)
    csv5(D/'BLOCKS.csv',[dict(group=g,block=w,any=n,first=primary[g,w])for (g,w),n in sorted(blocked.items())])
    s=[];old={keys[v['id']]for v in rows if v['s5']}
    for g in ['all','new',*sorted(set(v['group']for v in rows))]:
        for room in ['all','Weak','Normal']:
            t=[v for v in rows if room in ('all',v['room'])and (g in ('all',v['group'])or g=='new'and v['group']not in ('legacy','other'))]
            donors={keys[v['id']]for v in t if v['s6']}
            s.append(dict(group=g,room=room,count=len(t),donors=len(donors),first_donors=len(donors-old),**{j:sum(v[j]for v in t)for j in ['s5','raw','s6','full']}))
    csv5(D/'SCOPE.csv',s);costs()
    print(len(b),len(q),s[:4])
if __name__=='__main__':run()
