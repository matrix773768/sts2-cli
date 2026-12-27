"""Development-only differential walks. No panel or policy output enters the selection."""
from scope8 import *
import re
def panel(run):
    preflight()
    census=read(Z/'census.gz');scan=read(Z/'scan'/f'{run}.gz')['rows']
    for r,v,a,b in zip(authorized(),census,scan,sources()[0],strict=True):
        assert v['id']==a['key']==key(r)==b['key']
        if not v['hold']and a['menu']:yield r,v,a,b
def choose(run,ref,count,style):
    pool=list(panel(run));before=set()
    if ref!='parent':before={v['rank']for r,v,a,b in panel(ref)}
    new=[t for t in pool if (not t[2]['previous'] if ref=='parent' else t[0]['rank']not in before)]
    def labels(t):
        r,v,_,_=t
        names=set(v['bars'])|{'area.'+v['area']}
        for k in v['pots']:names.add('potion.'+k)
        names.update('r.'+k for k,q in v['relics'])
        names.update('e.'+str(k)for c in v['eq']for k,q in c[-1])
        return names
    if style.startswith('!'):
        # Explicit DEV reproductions may exercise a withheld combination. Never counted as admission.
        ranks=style[1:].split(',')
        diag={r['rank']:(r,v,a,b)for r,v,a,b in zip(authorized(),read(Z/'census.gz'),read(Z/'scan'/f'{run}.gz')['rows'],sources()[0],strict=True)
              if not v['hold']and r['rank']in ranks and v['id']==a['key']==key(r)==b['key']}
        return [diag[a]for a in ranks]
    if style!='spread':
        if style=='all':return new[:int(count)]
        if style[0]=='@':
            ranks=style[1:].split(',')
            sel={t[0]['rank']:t for t in pool}
            return [sel[a]for a in ranks]
        new=[t for t in new if style in labels(t)]
    seen=Counter();tagged=[(labels(t),t)for t in new];out=[]
    while tagged and len(out)<int(count):
        i=max(range(len(tagged)),key=lambda j:(sum(16 if not seen[k]else 1 if seen[k]==1 else 0 for k in sorted(tagged[j][0])),tagged[j][1][1]['room']=='Normal',tagged[j][1][1]['prior']))
        tags,t=tagged.pop(i);seen.update(tags);out.append(t)
    return out
def initial(p,x,r):
    f,=p(**x['request'],history=True);past=f.pop('history');pet=f.pop('pet')
    check.history(f,x['request'])
    assert f==x['f'] and sha(raw(f))==r['public']
    facts,gaps=derive(set(r['rels']),past,pet)
    if 'LizardTail'in r['rels']:
        from life8 import Life,life_fact
        p2=Life()
        try:v,=p2(**x['request'],history=True)
        finally:p2.close()
        facts['tail_armed']=life_fact(v.pop('revivals'))
        assert v.pop('pet')==pet and v.pop('history')==past
        check.history(v,x['request']);assert v==f
    assert not gaps and dict(f,**facts)==restored(r,f)
    return dict(f,pet=pet,**facts)
def priority(f,i,mode,s):
    b=f['board'];tok=f['detail'][i]
    if tok.startswith('DiscardPotion'):return -80
    if tok.startswith('DrinkPotion'):return 120 if mode!=3 else -60
    if tok.startswith('CombatResolve'):return 49 if 'None'in tok else 90
    if tok=='EndTurn':
        return 105 if mode==1 and b['turn']<=3 else 110 if mode==2 and b['block']>=10 else 0
    c=b['hand'][int(re.search(r'\d+',tok).group())];kind=c['card_type']
    return ({'Attack':80,'Skill':45,'Power':85} if mode<2 else {'Attack':40,'Skill':85,'Power':80}).get(kind,20)-c['cost']+5*int(c['kind']not in ['StrikeIronclad','DefendIronclad'])
def eventlog(s,a,nf,y):
    if y is None:return []
    out=[]
    for i in [73,74,*range(168,KEYS)]:
        if s[3+i]!=y[3+i]:out.append([i,s[3+i],y[3+i]])
    if s[21]!=y[21]:out.append([18,s[21],y[21]])
    return out
def walk(p,u,t,x,mode,cap):
    r,v,_,b=t;result=dict(rank=r['rank'],key=key(r),bars=v['bars'],mode=mode,steps=[])
    steps=result['steps'];s=nf=f=None
    try:
        f=initial(p,x,r)
        g=Game8(f);g.maxhp=f['board']['max_hp'];s=g.init
        for n in range(cap):
            menu=compare8(g,s,u,f)
            a=max(sorted(menu),key=lambda a:(priority(f,menu[a],mode,s),-a))
            i=menu[a]
            it=dict(id=a,idx=i,detail=f['detail'][i],prev=sha(raw(list(map(str,s)))),turn=f['board']['turn'])
            if f['detail'][i].startswith('PlayCard'):it['kind']=f['board']['hand'][int(re.search(r'\d+',it['detail']).group())]['kind']
            steps.append(it)
            nf,=p(actions=[i]);it['after']=sha(raw(nf))
            y,c,w,d=edge8(g,s,a,u,f['board']['hp'],nf)
            it.update(cost=c,w=str(w),d=str(d),tr=eventlog(s,a,nf,y))
            if y is None:
                result.update(status='end',life=nf['settled'])
                return result
            s=y;f=nf
        compare8(g,s,u,f)
        result.update(status='limit')
    except Exception:
        result.update(status='fail',s=list(map(str,s))if s else None,f=f,nf=nf,error=traceback.format_exc()[-4000:])
    return result
def sweep(tag,label,run,ref,count,style='spread',modes='012',cap='14'):
    bind8();sub=choose(run,ref,int(count),style);assert sub
    data=actual([t[0]for t in sub]);print('roots',len(sub),timestamp())
    p=Visible();out=[];c=Counter();kind=Counter()
    try:
        with worker8(tag)as u:
            for j,t in enumerate(sub):
                for mode in map(int,modes):
                    v=walk(p,u,t,data[t[0]['entry']],mode,int(cap));out.append(v)
                    c[v['status']]+=1
                    if v['status']=='fail':
                        if c['fail']<16:
                            print(v['rank'],mode,len(v['steps']),','.join(v['bars'])[:90],v['error'].splitlines()[-1][:126])
                        if u.p.poll()is not None:u.__init__(tag)
                    else:
                        for a in v['steps']:kind.update(i for i,*_ in a['tr'])
                if (j+1)%40==0:print(j+1,c,timestamp())
    finally:p.close()
    print(c,'steps',sum(len(v['steps'])for v in out),'triggers',sorted(kind.items())[:40])
    save('walk/'+label+'.gz',dict(tag=tag,run=run,ref=ref,style=style,results=out))
if __name__=='__main__':sweep(*sys.argv[1:])
