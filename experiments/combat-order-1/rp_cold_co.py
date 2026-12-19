"""Independent native deployment and event witness. Reverse all versions on every root."""
from rp_arena_co import *
from rp_scan1 import check_quotes
from entry1 import frozen_rules
from trajectory import effects
from observe import paths
def init(refs):
    global witness
    natural(refs);rt.nv=nv
    witness=ent.ActivePipe('witness')
def compare(q,a,b,v):
    same_w(a,b);assert a['co_hash']==b['co_hash'] and list(v)==a['co_version']
    w=a['world'];f,=w['settled'];labels=[];playset=set();offered=set();used=[];changed=[]
    assert w['status'] in ('BattleVictory','Death') and (f['hp']>0)==f['win']
    assert a['proof']==b['proof'] and a['resource_proof']==b['resource_proof']
    assert w['ov_fights'][0]['entry']==q['public'] and a['resource_proof']['end']==w['ov_end']
    assert w['tape']==[i[1] for i in f['actions']]==a['info']['tape']
    job=dict(q['job'],record=True,extended=True,audit_root_public=True,ov_record=True)
    z=summary(a)
    assert check_quotes(job,a)==z['b']
    logs=w['search_log'];assert all('co' in l for l in logs)
    tr=witness.ask(dict(seed=q['seed'],prefix=job['prefix'],tape=w['tape'],paths={str(l['step']):paths(l) for l in logs}))
    root=tr['root']
    assert w['audit_root_public']==dict(board=root['opening'],deck=q['public']['deck'],menu=root['legal'],masked=root['mask'])
    assert tr['end']==w['ov_end']
    trace=tr['rows']
    assert [[i,r['raw'],r['name']] for i,r in enumerate(trace)]==f['actions']
    assert [[i,c] for i,r in enumerate(trace) for c in r['cs']]==f['cs']
    ev=effects.track(tr,frozen_rules())
    def kinds(cards):return {tag.split('/')[0] for c in cards for tag in tags(c)}
    for l in logs:
        i=l['step'];r=trace[i];x=l['co']
        assert x['actor']==(v[2] if v[0] in ('A','ALL') else 0) and x['limit']==v[1]
        assert x['root'][0]==l['actor'] and x['masked'] not in x['root']
        assert len(paths(l))==len(r['paths'])
        act=l.get('chosen',l.get('chance_override'))
        tape=[l['actor']] if act==None else l['options'][act]['actions']
        assert w['tape'][i:i+len(tape)]==tape
        for row in r['paths']:
            if row:offered.update(c[1] for c in row)
        if l['step']==0:
            labels=sorted({c[1] for row in r['paths'][:len(l['options'])] if row for c in row})
        if x.get('local'):
            orig,ans,detail=x['local'];opts=l['options'];ws=l['scores']
            n=len(ws);assert n==len(opts)
            live=[j for j,b in enumerate(opts) if not b['end'].get('terminal') or b['end']['hp']>0]
            assert orig%n==max(live or range(n),key=ws.__getitem__)
            assert ans==l.get('chosen',l.get('score_only'))
            if detail:
                old=detail['old'];new=detail['new']
                assert not l['pending_root'] and act==new and ws[old]-ws[new]<=.5
                assert not opts[new]['end'].get('terminal') and not opts[old]['end'].get('terminal')
                if new!=old:
                    left,right=[{c[1] for c in (r['paths'][k] or [])} for k in (old,new)]
                    changed.append([i,sorted(left),sorted(right),sorted(kinds(left)-kinds(right)),sorted(kinds(right)-kinds(left))])
    for r in trace:
        for e in r['events']:
            if e.startswith(('manual ','auto ')):playset.add(e.split()[1])
    strict={k:[e for e in ev['events'] if e['state']=='strict' and e['tag']==k] for k in ('block','exhaust')}
    attempted=sorted(kinds(playset));intents=sorted(kinds(offered))
    return dict(**z,strict={k:[int(bool(es)),int(any(e['post'] for e in es)),len({i for e in es for i in e['post']})] for k,es in strict.items()},
        tried=attempted,offered=intents,actions=sorted(playset),candidate=sorted(offered),opening=labels,changed=changed,
        trash=sum('DiscardPotion' in z[2] for z in f['actions']),focus=sum('target: Some(' in z[2] for z in f['actions']),
        enc=f['enc'],evidence=sig(tr))
def cold(args):
    t,ref,arms=args
    raw=load(ref);assert raw['item']==t
    q=arena.load_entry(t);rows=[]
    for name in t['order'][::-1]:
        if name in raw['issues']:continue
        try:
            v=arms[name];a=raw['answers'][name];b=play(q,v)
            rows.append(compare(q,a,b,v))
        except Exception:
            print('cold',t['seed'],name,traceback.format_exc()[-550:],flush=True);raise
    return dict(seed=t['seed'],room=t['room'],answers=rows,issues=raw['issues'],ref=ref)
def main(role):
    seq,ref,refs,arms=panel(role);p=Z/role
    y=read(p/'arena.json');assert ref==y['panel']
    records,t=runpool([(item,s,arms) for item,s in zip(seq,y['raw'],strict=True)],cold,init,(refs,),workers=8,batch=16)
    print(put(p/'audit.json.gz',dict(source=pin(p/'arena.json'),rows=records,n=sum(len(q['answers']) for q in records),**t)))
if __name__=='__main__':main(sys.argv[1])
