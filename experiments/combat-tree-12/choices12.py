"""Shared public prefixes for T10, b7 and P. Never compare menus after divergence."""
from report12 import *
from resume10 import source
import hivepanel12 as runtime
def first_indices(lab,req,u,points):
    """Decode literal native indices without asking either solver to plan."""
    if not points or 'math' not in u:return {}
    f,=lab.p(**req,init=True,history=True)
    bars,g=runtime.live.opening(f,lab.u)
    assert not bars
    s=g.init
    m=u['math']
    rem=set(points)
    look={}
    start=0
    for q in m['quotes']:
        if start in rem:
            d=runtime.w.compare8(g,s,lab.u,f)
            options=q['report']['F']
            ids=[d[row[2]&255]for row in options]
            assert [row[1]for row in options]==list(range(q['m']))
            assert ids[q['j']]==u['tape'][start]and q['word']==options[q['j']][2]
            look[start]=(ids,q['report'].get('U12'))
        rem.difference_update(range(start,start+len(q['path'])))
        if not rem:break
        for code in q['path']:
            j=u['tape'][start]
            assert f['detail'][j]==m['moves'][start] and code==m['codes'][start]
            nf,=lab.p(actions=[j])
            s,fee,num,den=lab.advance(g,s,code,lab.u,f['board']['hp'],nf,[0]*3)
            assert s is not None and fee==m['paid'][start] and [num,den]==m['law'][start]
            f=nf;start+=1
    assert not rem and lab.proc is None and lab.large is None
    return look
def position(p,u):
    a,b=p['tape'],u['tape']
    i=next((j for j,(x,y)in enumerate(zip(a,b))if x!=y),min(len(a),len(b)))
    assert a[:i]==b[:i] and p['projection'][:i]==u['projection'][:i]
    if a==b:
        assert p['won']==u['won'] and p['settled']==u['settled']
        return None
    assert i<len(a)and i<len(b)and p['projection'][i]==u['projection'][i]
    return i
def reason(u,i,pact,mapping=None):
    if i is None:return 'identical'
    if 'math'in u:
        if i not in mapping:return 'prior_commit'
        actions,risk=mapping[i]
        if pact not in actions:return 'no_reference_index'
        if risk and actions[risk[0][0]]==pact:return 'changed_reference'
        return 'root_rank'
    if 'rows'in u:
        x=u['rows'][i]['s']
        if not x:return 'prior_commit'
        actions=[q[0][0]for q in x['menu']]
        assert u['tape'][i]==actions[x['j']]
        if pact not in actions:return 'no_reference_index'
        if x['risk']and actions[x['risk'][0][0]]==pact:return 'changed_reference'
        return 'root_rank'
    entries=[e for j,t,n,size,e in u['log']if j==i]
    if not entries:return 'prior_commit'
    e,=entries
    if 'options'in e:
        actions=[a[0][0]for a in e['options']]
        if pact not in actions:return 'no_reference_index'
        return 'changed_reference'if actions[0]==pact else 'root_rank'
    return 'direct_'+e['skip']
def collect(lab,probe,bun):
    verify()
    old={(r['group'],r['slot']):r for r in table(ten.DOC/'FIGHTS.csv')}
    plan={(g,a['slot']):a for g,items in ten.get('assignment.json').items() for a in items}
    rows=[];direct=[]
    for i,r in enumerate(table(DOC/'B7_SLOTS.csv')):
        if i%64==0:guard()
        g,k=r['group'],r['slot']
        prev=old[g,k]
        if 'Boss' not in r['cell'] and r['T_won']==prev['T_won']==prev['P_won']:continue
        def load(arm):
            file=(HIST/f'a4/fixed/P/{k}.gz'if arm=='P'and g=='legacy'else ten.OUT/f'result/{g}/{arm}/{k}.gz')
            assert digest(file)==prev[arm+'_receipt']
            u=read(file)['result']
            assert sha(raw(u['tape']))==prev[arm+'_tape_sha']
            return u
        path=OUT/'hive/physical'/g/(k+'.gz')
        assert digest(path)==r['hash']
        if r['status']!='complete':continue
        p,t,b=load('P'),load('T'),read(path)['result']
        assert p['projection'][0]==t['projection'][0]==b['projection'][0]
        jj=position(t,b)
        points={jj,position(p,b)}-{None}
        if points and 'math' in b:
            item=plan[g,k]
            req=runtime.api.hdr(source(item,probe,bun)['prefix'])
            assert sha(raw([req['seed'],req['prefix']]))==item['entry_sha256']
            mapping=first_indices(lab,req,b,points)
        else:mapping={}
        assert 'math' not in t or not points
        typ=reason(b,jj,None if jj is None else t['tape'][jj],mapping)
        mark=lambda x:'' if jj is None else x['proof']['binding']['actions'][jj]
        direct.append(dict(group=g,slot=k,cell=r['cell'],enc=r['enc'],form=r['codec'],
            dual=int(t['won']),unified=int(b['won']),p=int(p['won']),dual_hp=t['settled'],unified_hp=b['settled'],
            action=''if jj is None else jj+1,kind=typ,dual_move=mark(t),unified_move=mark(b),
            p_side=('same'if jj is None else 'earlier'if p['tape'][:jj]!=b['tape'][:jj] else
                    'dual' if p['tape'][jj]==t['tape'][jj]else 'unified' if p['tape'][jj]==b['tape'][jj]else 'third')))
        for variant,u in (('dual',t),('unified',b)):
            j=position(p,u)
            action=reason(u,j,None if j is None else p['tape'][j],mapping)
            rows.append(dict(group=g,slot=k,cell=r['cell'],enc=r['enc'],version=variant,
                form=r['codec'],p=int(p['won']),v=int(u['won']),first_different=int(j==0),
                same_tape=int(j is None),action_number=j+1 if j is not None else '',kind=action,
                p_hp=p['settled'],v_hp=u['settled']))
    assert sum(r['cell'].endswith('Boss')for r in direct)==1152
    groups=[]
    for scope in ['Boss','1Boss','2Boss','all_flips','other_flips']:
        part=[r for r in direct if (r['cell'].endswith(scope) or
               scope.endswith('_flips') and r['unified']!=r['dual'] and
               (scope=='all_flips' or not r['cell'].endswith('Boss')))]
        for change in ['all','save','loss']:
            sub=[r for r in part if change=='all' or
                   (r['unified']-r['dual'])==(1 if change=='save'else -1)]
            groups.append(dict(scope=scope,change=change,n=len(sub),
                 same_first=sum(a['action']!=1 for a in sub),
                 **{t:sum(a['kind']==t for a in sub)for t in
                       ('identical','prior_commit','no_reference_index','changed_reference','root_rank')},
                 **{'p_'+t:sum(a['p_side']==t for a in sub)for t in
                       ('same','earlier','unified','dual','third')}))
    export('FIRST_DUAL.csv',direct)
    export('PREFIX.csv',groups)
    export('CHOICES.csv',rows)
    summary=[]
    for scope in ['Boss','1Boss','2Boss','lost_to_P','won_vs_P']:
        for v in ['dual','unified']:
            selected=[r for r in rows if v==r['version']and
                 (scope==r['cell'] or scope=='Boss'and 'Boss'in r['cell'] or
                  scope=='lost_to_P'and r['p']>r['v'] or scope=='won_vs_P'and r['p']<r['v'])]
            summary.append(dict(scope=scope,variant=v,n=len(selected),first_agree=sum(1-r['first_different']for r in selected),
                same_tape=sum(r['same_tape']for r in selected),save=sum(r['v']>r['p']for r in selected),
                loss=sum(r['v']<r['p']for r in selected),
                **{name:sum(r['kind']==name for r in selected)for name in sorted({r['kind'] for r in rows})}))
    export('AGREEMENT.csv',summary)
    blocks=[]
    data=table(DOC/'B7_SLOTS.csv')
    for scope in ['A1','A2',*CELLS]:
        part=[r['constraints'].split('|')for r in data if r['codec']=='H'and
              scope in (r['cell'],'A'+r['cell'][0])]
        for label,n in Counter(k for r in part for k in set(r)).most_common():
            blocks.append(dict(scope=scope,extended=len(part),label=label,affected=n,
                first=sum(r[0]==label for r in part),single=sum(r==[label] for r in part)))
    export('BLOCKERS.csv',sorted(blocks,key=lambda a:(a['scope'],-a['affected'],a['label'])))
    for s in summary:
        if s['scope']in ('Boss','lost_to_P'):info(s)
def run():
    verify()
    with closing(runtime.Unified('b7'))as lab,closing(runtime.api.pv.g.Probe('g3'))as probe:
        collect(lab,probe,runtime.api.p.bundle())
        assert lab.proc is None and lab.large is None
if __name__=='__main__':run()
