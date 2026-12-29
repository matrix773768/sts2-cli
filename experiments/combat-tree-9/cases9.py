"""Post-outcome explanations only. No use by a controller or optimizer."""
from cost9 import *
from tables9 import avg,role
def tax(x,i=0,j=None):
    r=x['rows'][i:j]
    return sum((3 if a['op'].startswith('DrinkPotion') else 12 if a['op'].startswith('DiscardPotion')else 0) for a in r)
def phase(x,views):
    obs={}
    def at(j,k):
        r=x['rows'][j];q=r['s'];op,v,w,t=q['prices'][q['win']]
        future=sum(x['fees'][j:]);target=future+tax(x,j)+155*int(not x['won'])
        return {k+a:b for a,b in dict(step=j,turn=r['t'],hp=r['hp'],boundary=t,static=round(v,5),
            tree=round(w,5),real_paid=future,real_target=target).items()}
    valid=lambda j:any('Wriggler'in u['kind']and u['hp']>0 for u in views[j]['board']['enemies'])
    live=next((j for j in range(len(views)) if valid(j)),None)
    when=live if live is not None else len(views)
    before=next((j for j in reversed(range(when)) if x['rows'][j]['s']),None)
    after=next((j for j in range(when,len(views)) if x['rows'][j]['s']and valid(j)),None)
    assert before is not None
    obs.update(at(before,'pre_'))
    keys=at(before,'post_')
    if after is None:
        obs.update({key:''for key in keys})
        obs.update(paid_between='',charge_between='',static_jump='',tree_jump='',error_change='')
    else:
        obs.update(at(after,'post_'))
        d=sum(x['fees'][before:after]);fees=tax(x,before,after)
        change=obs['post_tree']-obs['pre_tree']
        obs.update(paid_between=d,charge_between=fees,static_jump=round(obs['post_static']-obs['pre_static'],5),
                   tree_jump=round(change,5),error_change=round(change+d+fees,5))
    return dict(wriggler_frame=int(live is not None),paired=int(after is not None),won=int(x['won']),final=x['settled'],**obs)
def action_name(board,op):
    import re
    if op.startswith('PlayCard'):
        i=int(re.search('hand_idx: ([0-9]+)',op)[1]);u=board['hand'][i];name=u['kind']+'+'*u['level']
    elif op.startswith('DrinkPotion')or op.startswith('DiscardPotion'):
        i=int(re.search('potion_slot: ([0-9]+)',op)[1])
        name=op.split(' ')[0]+'-'+board['potions'][i]
    else:return op
    t=re.search(r'target: Some\((\d+)\)',op)
    return name+('->'+t[1] if t else '')
def context(view):
    b=view['board']
    return dict(turn=b['turn'],energy=b['energy'],hp=b['hp'],hand=[y['kind']+'+'*y['level']for y in b['hand']],
        foes=[[u['kind'].split('"')[1]if '"'in u['kind']else u['kind'],u['hp'],u['block'],u['intent'],u['attack']]for u in b['enemies']],
        choice=b['choice']and b['choice']['kind'],potions=b['potions'])
def detail(x,steps,j,is_tree):
    test=x['proof'].get('settlement',x['proof'].get('binding'))['actions']
    commands=[action_name(r['board'],u) for r,u in zip(steps,test,strict=True)]
    out=dict(step=j,first=commands[j],paid=x['paid'],drink=x['drink'],discard=x['discard'],hp=x['settled'],
        fees=x['fees'][j:],commands=commands[j:],remaining=sum(x['fees'][j:]),obs=context(steps[j]))
    if is_tree:
        a=next(i for i in reversed(range(j+1)) if x['rows'][i]['s'])
        s=x['rows'][a]['s'];out.update(start=a,start_view=context(steps[a]),first_static=s['first'],chosen=s['win'],prices=s['prices'],
           covered=s['mass'][0],seq=commands[a:a+len(s['prices'][s['win']][0])])
        out.update(segments=[dict(j=h,turn=t['t'],choice=t['s']['prices'][t['s']['win']],first=t['s']['first'],win=t['s']['win'])for h,t in enumerate(x['rows'])if t['s']])
        reveal=next((i for i,u in enumerate(x['rows'])if i>=j and u['reveal']and i+1<len(steps)),None)
        if reveal is not None:out.update(reveal=[reveal,commands[reveal],x['rows'][reveal]['reveal'],context(steps[reveal+1])])
    out.update(changes=[[i,commands[i],context(s)]for i,s in enumerate(steps)if i and i>j and s['board']['turn']!=steps[i-1]['board']['turn']])
    return out
def run(tag):
    f=locked(tag);names=get(f'review/{tag}/trees.json')['summary'];data={p['slot']:p for p in base(tag)}
    cases={};waves=[];changes=[];bun=bundle()
    with closing(Tree(tag))as h:
        for k,it in data.items():
            rec=read(review_path(tag,k))
            if not role(rec,'E'):continue
            frog=rec['enc']=='PHROG_PARASITE_ELITE'
            requested=[v for v in names.get(k,{}).get('reasons',[])if v.startswith(('best-','worst-'))]
            if not frog and not requested and it['rank']>12:continue
            q=request(it,bun);v=get(f'{tag}/fixed/E/{k}.gz')['result']
            def replay(x):
                y=h.ask(**q,ledger=x['tape'],views=True)
                assert y['keys']==x['ledger']['keys'] and y['fees']==x['fees']
                return y['views']
            if requested or frog:views=replay(v)
            if frog:waves.append(dict(slot=k,**phase(v,views)))
            for name in requested:
                a=name[-1];b=get(f'{tag}/fixed/{a}/{k}.gz')['result']
                j=next((j for j,(i,z)in enumerate(zip(v['tape'],b['tape'])) if i!=z),None)
                if j is None:continue
                other=replay(b)
                assert views[:j+1]==other[:j+1]
                cases[name]=dict(slot=k,cell=it['cell'],enc=rec['enc'],entry=v['rows'][0]['hp'],index=j,
                       E=detail(v,views,j,True),rival=detail(b,other,j,a in 'SD'))
            if it['rank']<=12:
                for a in 'DS':
                    if not role(rec,a):continue
                    b=get(f'{tag}/fixed/{a}/{k}.gz')['result']
                    diff=-1
                    for j,(x,y) in enumerate(zip(v['rows'],b['rows'])):
                        assert x['k']==y['k']
                        if x['s']and y['s']:
                            p,r=x['s'],y['s']
                            assert [(o[0],o[1])for o in p['prices']]==[(o[0],o[1])for o in r['prices']]
                            if p['win']!=r['win']:
                                diff=j;break
                    diverged=v['tape']!=b['tape']
                    assert diverged==(diff>=0)
                    if diff<0:
                        assert v['settled']==b['settled'];cost=static=mass=''
                    else:
                        cost=round(p['prices'][r['win']][2]-p['prices'][p['win']][2],6)
                        static=round(r['prices'][p['win']][2]-r['prices'][r['win']][2],6)
                        mass=round(p['mass'][0][1],7)
                    changes.append(dict(slot=k,cell=rec['cell'],versus=a,diff=diff,changed_open=int(diff==0),margin=cost,rival_margin=static,
                       d2=mass,delta_hp=v['settled']-b['settled'],delta_win=int(v['won'])-int(b['won']),paid_diff=v['paid']-b['paid']))
    exclusive(OUT/f'review/{tag}/cases.json',cases)
    assert len(waves)==64
    exclusive(DOC/'PHASE.csv',csvbytes(waves));exclusive(DOC/'DECISIONS.csv',csvbytes(changes))
    info('first divergence',[(k,x['slot']) for k,x in cases.items()])
    info('waves',len(waves),sum(y['paired'] for y in waves),{k:avg(v[k]for v in waves if v['paired'])for k in ('tree_jump','error_change','static_jump')})
if __name__=='__main__':run(sys.argv[1])
