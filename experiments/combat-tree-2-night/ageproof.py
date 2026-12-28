"""Post-selected counterexamples to treating a better priced edge as a stronger policy."""
import islands,isleproof
from islands import *
from rungs import measures
import payage
LIST={'Steam2':('57_7',10),'Attack':('18_5',0),'Skill':('15_6',12),'NoBomb':('48_7',11),'Tonic':('35_7',4),'Armor':('60_6',3)}
origcase=case
def pair(key):
    k,j=LIST[key];src='age6'if k=='57_7'else'age55'
    return src,k,'cf6'if k=='57_7'else'cf55',j,'Open'
def localcase(key):
    src,k,tag,index,b=pair(key)
    files={a:get(f'{src}/{k}-{a}.gz')for a in ['Close','Open']}
    v=files['Open'];s=tuple(v['steps'][index]['s'])
    assert all(tuple(q['steps'][index]['s'])==s and q['initial']==v['initial']for q in files.values())
    posts={a:next(c for c in q['calls']if c['index']==index)for a,q in files.items()}
    return v['initial'],s,posts,{a:Setup(**v['cfg'])for a,v in files.items()}
def link():
    original=external
    def mapped(tag):return original('w6'if tag=='cf6'else 'v55c')
    for base in (islands,isleproof):
        base.LOCS={key:pair(key)for key in LIST}
        base.case=localcase
        base.external=mapped
def plan(dst='creek',n='64',offset='0',keys=','.join(LIST)):
    cases={};settings={}
    for key in keys.split(','):
        src,k,tag,index,b=pair(key);initial,s,posts,arm=localcase(key)
        law='w6'if tag=='cf6'else'v55c'
        assert get(tag+'/host.json')['lib']==get('lot/'+law+'/build.json')['lib']
        cases[key]=dict(tag=tag,law=law,exe=pin(executable(tag)),external=pin(OUT/'lot'/law/'check.exe'),
           state=sha(raw([initial,s])),first={a:pick(q)for a,q in posts.items()},policies={a:asdict(c)for a,c in arm.items()})
        assert len({tuple(p)for p in cases[key]['first'].values()})==2
        settings[key]=[number('priceage-second',key,j)for j in range(int(offset),int(offset)+int(n))]
    keep(dst+'/spec.json',dict(cases=cases,settings=settings,code=pin(HOME/'islands.py'),adapter=pin(HOME/'ageproof.py'),n=int(n),
         scope='Post-selected divergences. Compare Close x Open at one decision and the remaining policy. Same mortality, ticket and cap rules as isle. No sample replacement.'))
def run(dst='creek',threads='6',parts='5',serial=''):
    link();assert pin(HOME/'ageproof.py')==get(dst+'/spec.json')['adapter']
    islands.run(dst,threads,parts,serial)
def audit(dst='creek',label='CREEK'):
    link()
    isleproof.report(dst,label)
    isleproof.prove(dst,label)
def details(label='STEAM-VALUES'):
    tag='cf6';k='57_7';v=get('rapids3/57_7-Press.gz')
    init,s,posts,arms=origcase('Steam');rows=[]
    with service(tag)as h:
        for idx in (10,15):
            s=v['steps'][idx]['s'];ref=None
            for a in ['Open','Expiry','Credit','Close','Joint','Rotate']:
                cfg=payage.approaches('Boss')[a]
                q=quote2(h,init,cfg,1,s);d=decode(q)
                if a=='Open':assert q['F']==next(x['offers']for x in v['calls']if x['index']==idx)
                if idx==10 and a=='Rotate':assert q['F']==posts[a]['offers']
                if ref is None:ref=q['F']
                assert [x[:8]for x in q['F'][:12]]==[x[:8]for x in ref[:12]]
                tracks={t[0]:t for t in q.get("T",[])}
                for j,t in enumerate(q['F']):
                    f=measures(q,j);assert abs(t[-1]/1e9-f['paid']-f['future'])<1e-6
                    rows.append(dict(step=idx,arm=a,j=j,chosen=d['j'],path=' '.join(map(str,t[2].to_bytes(t[3],'little'))),
                      direct=t[8]/1e9,final=t[-1]/1e9,paid=t[4],rollbacks=d['failed'],raw=d['raw'],
                      pops=tracks[j][2]if j in tracks else '',work=tracks[j][4]if j in tracks else '',D2=f['D2'],D3=f['D3'],turns=f['turns'],group=f['group']))
    table(label+'.csv',rows)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
