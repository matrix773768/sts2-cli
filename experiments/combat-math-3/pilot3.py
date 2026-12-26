from valid3 import *
CFG=dict(tag='x2',depthR=[6,5,5,5],depthB=[4,3,3,3],model=2,work=2000000)
def pilot():
    dev=read(Z3/'open.json')['development'];p=Probe('g3');u=X('x2')
    c=Solver('fast','big');q=pair.Candidate('q1');z=locked()['cpu_calibration_and_depth_schedule']
    try:
        for j,(i,kinds)in enumerate([(7,[7]),(7,[7,10]),(0,[10]),(7,[8,10]),(19,[28,7]),(4,[7,28,10])]):
            dest=f'pilot/{j}.gz'
            if (Z3/dest).exists():continue
            inp=opening(p,dev,i,[math5.KINDS[k]for k in kinds],[CODES[LANES.index(k)]for k in kinds])
            cfg=CFG if j<3 else dict(CFG,depthR=[3]*4,depthB=[3]*4)
            arms={'X':play(p,u,inp,cfg)}
            if j<2:
                arms['plus']=battles.play2(p,c,inp,'plus',z)
                if not j:arms['g6']=battles.play2(p,q,inp,'g6',z)
            item=dict(inp=inp,arms=arms,config=cfg)
            print(j,[(k,x.get('loss'),round(x['cpu']/1e6),x.get('error',''))for k,x in arms.items()])
            x=arms['X'];path=[e['code']for e in x['row']['edges']];print([WORDS[k]for k in path])
            if 'error'in x:put3(f'issues/{time.time_ns()}.gz',item);raise ValueError(j)
            row=witness(p,u,inp,path,False);assert row['tape']==x['row']['tape']
            item.update(validation=row);put3(dest,item)
    finally:p.close();u.close();q.close();c.close()
if __name__=='__main__':pilot()
