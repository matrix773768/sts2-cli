"""Six locked-out hand reviews only after final fit. No demonstrations used as labels."""
from rp_cold_co import *
import rp_cold_co as cold
import live_co
TARGETS=[(2016300297,'Boss'),(2016301091,'Boss'),(2016300958,'Boss'),
         (2016300543,'Elite'),(2016301647,'Elite'),(2016300714,'Elite')]
def prepare(refs):
    original=live_co.install
    live_co.install=lambda:original(True)
    init(refs)
def detail(l):
    i=l.get('chosen',l.get('chance_override'));opts=l['options']
    e=opts[i]['end'] if i!=None else None
    return dict(step=l['step'],turn=l['turn'],legal=l['stats']['legal'],tested=l['stats']['root_tried'],
         offered=len(opts),chance=len(l['prefixes']),chosen=i,quote='score_only' in l and i==None,
         hp=e and e['hp'],enemies=[u['hp'] for u in e['enemies']] if e and 'enemies' in e else None,
         potions=len(e['potions']) if e and 'potions' in e else None)
def prism(a):
    w=a['world'];logs=[l for l in w['search_log'] if 'scores' in l]
    l=next(l for l in logs if l['turn']==3 and l['step']==10)
    ok,x=nv.LAB.features[logs.index(l)]
    opts=l['options'];values=l['scores'];i=l.get('chosen',l.get('chance_override'))
    both=[3,9]
    ends=[opts[j]['end'] for j in both]
    signed=orient(token(ends[1]),token(ends[0]))
    f={};picks={}
    for s,(_,head) in nv.LAB.co_model.items():
        def score(ids,ends):return local_eval(x[[ok.index(j) for j in ids]],head).tolist()
        f[str(s)]=score(both,ends)
        for arm in ('R','L','RL'):
            v,meta=select(arm,opts,values,i,False,score)
            picks[arm+str(s)]=v
    return dict(chosen=i,actions=[opts[k]['actions'] for k in both],hp=[b['hp'] for b in ends],
        enemy=[[e['hp'] for e in b['enemies']] for b in ends],
        changed=[k for k in ends[0] if ends[0][k]!=ends[1][k]],w=[values[k] for k in both],gap=values[9]-values[3],
        grade=signed,f=f,same_menu=picks)
def one(t):
    s,room=t;source=SI/'confirm/arena'/f'{s}-{room}.json.gz'
    dest=Z/'cases'/f'{s}.gz'
    if dest.exists():
        meta=obj(dest)['meta'];assert meta['parent']==pin(source) and meta['seed']==s
        return dict(ref=pin(dest),**meta)
    parent=obj(source);item=parent['item'];q=arena.load_entry(item);base=parent['answers'][W]
    arms={k:v for k,v in variants('confirm').items() if v[1]==96}
    store={};counts={};case=None
    for k,v in arms.items():
        a=play(q,v)
        if k=='W96':
            same_w(base,a)
            if s==2016301647:case=prism(a)
        store[k]=a
    tape=base['world']['tape'];w=base['world']
    for k in reversed(arms):
        a=store[k];z=compare(q,a,play(q,arms[k]),arms[k]);u=a['world']['tape']
        n=next((j for j,(x,y) in enumerate(zip(tape,u)) if x!=y),min(len(tape),len(u)))
        counts[k]=dict(hp=z['hp'],win=z['win'],drinks=z['drinks'],trash=z['trash'],overrides=z['B_used'],
            first_different=None if u==tape else n,changes=z['changes'],steps=[detail(l) for l in a['world']['search_log']])
    job=q['job']
    tr=cold.witness.ask(dict(seed=s,prefix=job['prefix'],tape=tape,paths={str(l['step']):paths(l) for l in w['search_log']}))
    full={}
    for l in w['search_log']:
        z=tr['rows'][l['step']]['paths']
        full[str(l['step'])]=[[(c[1] if len(c)>1 else None) for c in (row or [])] for row in z[:len(l['options'])]]
    meta=dict(parent=pin(source),original=w['settled'][0]['actions'],enc=q['enc'] if 'enc' in q else item['enc'],
        seed=s,prism=case,versions=counts,menus=full)
    ref=stable(Z/'cases'/f'{s}.gz',dict(meta=meta,raw=store,witness=tr))
    return dict(ref=ref,**meta)
def main():
    safe();assert read(Z/'final.json')['training']==pin(Z/'train/frozen.json')
    records,t=runpool(TARGETS,one,prepare,(models('confirm'),),workers=3,batch=6,late=True)
    print(put(Z/'cases.json.gz',dict(rows=records,**t)))
    emit('cases.json.gz',records)
if __name__=='__main__':main()
