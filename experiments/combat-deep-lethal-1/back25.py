"""Independent reverse planner. Search a fresh expansion in reverse menu order.
No scores, paths, teacher labels, actual suffixes or reference trees enter the solver.
"""
from play25 import roll,replay
from lesson25 import *
def value(tree):
    assert not any(tree['fail'])
    s=tree['data'];i=0;menus=tree['menus'];scanned=0
    def iterbits(x):
        while x:
            j=x&-x;yield j.bit_length()-1;x^=j
    def visit():
        nonlocal i,scanned
        mask,n=s[i:i+2];i+=2
        if n==0:
            hp=s[i];i+=1
            assert hp>=0
            return mask,{h:((),hp)for h in iterbits(mask)}
        menu,turn,hp,left=s[i:i+4];i+=4
        moves=menus[menu];choices=[]
        for _ in range(n-1):
            a,y=s[i:i+2];i+=2;scanned+=mask.bit_count()
            match={};support=0
            for _ in range(y):
                z,group=visit();assert not z&support;support|=z;match.update(group)
            assert mask==support
            # Back up achievable terminal HP from the native descendants. One action for
            # the entire current information set; distinct observations may later split.
            alive=sum(v>0 for _,v in match.values());money=sum(v for _,v in match.values())
            depth=sum(len(line)for line,_ in match.values())
            if alive:choices.append(((alive,money,-depth,-a),a,match))
        if not choices:return mask,{h:((),0)for h in iterbits(mask)}
        _,action,best=max(choices)
        return mask,{h:((action,)+v,p)for h,(v,p)in best.items()}
    allbits,selected=visit()
    assert i==len(s) and allbits==(1<<tree['cases'])-1 and scanned==tree['steps']
    return [selected[h]for h in range(tree['cases'])]
def hist(rows,b):
    return sig([[e[2] for e in rows]+[b],[e[0]for e in rows]])
def make(b,s,c,limit):
    z=query(b,s,dict(c,oracle=True,backwards=True,limit=limit))
    tree=z.pop('enumeration')
    assert not any(tree['fail']),tree['fail']
    pub=z['submission']['public'];public_check(pub,s['pub'],c)
    proposed=value(tree);rules={};proof=[]
    for h,(moves,hp)in enumerate(proposed):
        v=replay(b,s,dict(c,world=h),list(moves))
        assert (v['end']==hp if hp>0 else v['end'] is None)
        seen=[]
        for a,label,board in v['rows']:
            key=hist(seen,board)
            assert rules.setdefault(key,a)==a
            seen.append([a,label,board])
        if not hp:assert rules.setdefault(hist(seen,v['board']),None)is None
        proof.append(v)
    return dict(visible=pub,work=tree['steps'],menu_count=len(tree['menus']),expansion=sig(tree),rules=rules,expect=proposed,trace=proof)
def compile_prefix(b,s,c,policy):
    # Advance until an observable split. No decision function receives the condition id.
    rules=policy['rules'];traces=policy['trace'];played=[];observed=policy['visible']['board'];events=[];previous=[]
    while True:
        key=hist(previous,observed);action=rules[key]
        if action is None:return played,events
        possible=[t for t in traces if len(t['rows'])>len(played)and t['rows'][:len(played)]==previous and t['rows'][len(played)][2]==observed]
        assert possible
        pos=len(played)
        # Continue only over an identical public prefix and stop before any response can diverge.
        while True:
            if any(len(t['rows'])<=pos for t in possible):break
            if any(t['rows'][pos]!=possible[0]['rows'][pos]for t in possible):break
            played.append(possible[0]['rows'][pos][0]);pos+=1
        assert pos>len(previous)and played[len(previous)]==action
        events.append([len(previous),pos,key])
        actual=replay(b,s,c,played)
        if actual.get('end')is not None:return played,events
        observed=actual['board'];previous=actual['rows']
def init(path,slots):
    global cfg,base,data
    cfg=read(path/'start.json');base=path;data=courses();boot(path,slots)
def job(task):
    m,x,rows=task;source=xp.getdata(x);out=[]
    for i,r in rows:
        spec=cfg['items'][i];s=data[spec['i']];assert s['row']==r
        b=bound(r,source,x);c=lesson(s,spec['k'],spec['deck'])
        key=spec['path'];f=base/'policy'/key
        ensure(6e9)
        if not f.exists():emit(f,make(b,s,c,cfg['limit']),3)
        frozen=fh(f);policy=read(f);v=base/'actual'/key
        if not v.exists():
            logs=[]
            for h in range(len(policy['expect'])):
                t=dict(c,world=h)
                line,events=compile_prefix(b,s,t,policy)
                a=roll(b,s,t,'P',line)
                assert a['world']['night'][t['at']]==policy['visible']
                logs.append(dict(line=line,events=events,raw=a))
            emit(v,dict(frozen=frozen,actual=logs),3)
        assert read(v)['frozen']==frozen
        out.append([i,dict(name=key,policy=frozen,receipt=fh(v))])
    return publish(base,task,out)
def do(tag,build,space,n,workers):
    require=DL/space/'space.json';meta=read(require);assert meta['data']==fh(DL/space/'baseline.gz')
    r=read(DL/space/'baseline.gz')[:int(n)];data=courses()
    items=[{k:v['case'][k]for k in ('i','deck','k','path')}for v in r]
    assert len({i['path']for i in items})==len(items)
    f=spec(tag,build,dict(space=space,gate=fh(require),items=items,code=fh(Path(__file__)),limit=200000))
    launch(f,job,jobs_for([data[i['i']]['row']for i in items]),int(workers),init,reserve=7e9)
    print('policies',len(items),elapsed_store(f))
if __name__=='__main__':do(*sys.argv[1:])
