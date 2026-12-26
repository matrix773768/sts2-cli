from convert3s import *
def controls(lab,u,k):
    for seed in domain('diagnostic')[:40]:
        inp=case(seed,7,[k,'Inflame','Bludgeon','Bash'])
        f,=lab(**inp);g=Extended(f);s=g.init
        menu=check.compare(g,s,u,f)
        acts=[a for a in menu if g.label(a).split(':')[0]==k]
        if not acts:continue
        q,_=u.plan(g,s,2)
        if not q.get('path')or q['path'][0]in acts:continue
        a=acts[0];idx=menu[a];nf,=lab(actions=[idx])
        y,c,w,d=check.audit_edge(g,s,a,u,f['board']['hp'],nf)
        audit_vars(nf,y);check.compare(g,y,u,nf)
        return dict(inp=inp,path=q['path'],a=a,idx=idx,weight=w,den=d,public=sha(raw(nf)))
    raise ValueError(k)
def empty(lab,u):
    for seed in domain('diagnostic')[:40]:
        inp=case(seed,7,['Bludgeon','Leap'])
        f,=lab(**inp);g=Extended(f);s=g.init
        menu=check.compare(g,s,u,f)
        labels={g.label(a).split(':')[0]:a for a in menu}
        if not {'Bludgeon','Leap'}<=labels.keys():continue
        a=labels['Bludgeon'];nf,=lab(actions=[menu[a]])
        y,c,w,d=check.audit_edge(g,s,a,u,f['board']['hp'],nf)
        assert y[21]==0 and labels['Leap']not in check.compare(g,y,u,nf)
        assert any(c['kind']=='Leap'for c in nf['board']['hand'])
        return dict(inp=inp,idx=menu[a],disabled=labels['Leap'],public=sha(raw(nf)))
    raise ValueError('missing')
def proof():
    lab=Probe('g3');out={}
    try:
        for tag,keys in [('prod',['Leap','Claw']),('dev',['TwinStrike','IronWave'])]:
            u=U3(tag)
            try:
                for k in keys:
                    out[k]=controls(lab,u,k);print(k,out[k]['a'],out[k]['path'])
                if tag=='prod':out['energy']=empty(lab,u)
            finally:u.close()
    finally:lab.close()
    assert extract('Clash')['family']=='hit'
    for k in ['Clash','Slice','KinglyKick',*REJECT]:
        try:convert(k)
        except Unsupported as e:out['deny.'+k]=str(e)
        else:raise ValueError(k)
    put3s('tests/other.gz',out)
if __name__=='__main__':proof()
