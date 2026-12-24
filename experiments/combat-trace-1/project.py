"""Publish the public subgraph. No seed, hidden zones, native UIDs, condition keys or weights."""
from trbase import *
from decision import stages
import re

class Table:
    def __init__(self):self.keys={};self.rows=[]
    def index(self,x):
        k=raw(x)
        if k not in self.keys:
            self.keys[k]=len(self.rows);self.rows.append(x)
        return self.keys[k]
def language():
    maps={}
    for k,suffix in [('cards','.title'),('potions','.title'),('monsters','.name'),('powers','_POWER.title'),('relics','.title')]:
        d=json.loads((R/'localization_zhs'/(k+'.json')).read_text('utf-8-sig'))
        maps[k]={i[:-len(suffix)]:x for i,x in d.items() if i.endswith(suffix)}
    return maps
def snake(name):return re.sub(r'(?<!^)(?=[A-Z])','_',name).upper()
def parse_action(x):
    def number(k):
        z=re.search(k+r': (?:Some\()?(\d+)',x)
        return None if z is None else int(z[1])
    kind=x.split()[0]
    code={'PlayCard':'card','EndTurn':'end','DrinkPotion':'drink','DiscardPotion':'discard','CombatResolveChoice':'choice'}[kind]
    i=number({'card':'hand_idx','choice':'option'}.get(code,'potion_slot'))
    return [code,i,number('target')]
def publish(key,q,maps):
    w=q['world'];r=w['search_log'][0]
    names={};cards=Table();actions=Table();frames=Table()
    hand={};foes={}
    def name(k,s):
        z=re.sub(r'^MonsterId\("(.+)"\)$',r'\1',s)
        names[z]=maps[k].get(snake(z),z)
        return z
    def instance(db,v):
        assert v!='None'
        return db.setdefault(v,len(db)+1)
    def card(c):
        if c is None:return None
        return cards.index(dict(id=name('cards',c['kind']),cost=c['cost'],level=c['level'],base=c['base_cost'],
            dmg=c['damage'],block=c['block'],kind=c['card_type'],target=c['target'],mods=c['cost_modifiers'],
            ench=c['enchantments'],affliction=c['affliction'],variables=c['variables'],keywords=c['keywords']))
    def powers(ls):return [[name('powers',x),v] for x,v in ls]
    def board(b,f=None):
        enemies=[dict(id=name('monsters',e['kind']),hp=e['hp'],max=e['max_hp'],block=e['block'],attack=e['attack'],
            powers=powers(e['powers']),intent=e['intent'],visible=e['visible_intents']) for e in b['enemies']]
        assert len(enemies)==1 and enemies[0]['hp']>0
        out=dict(hp=b['hp'],max=b['max_hp'],block=b['block'],energy=b['energy'],phase=b['phase'],turn=b['turn'],round=b['round'],
            powers=powers(b['powers']),enemy=enemies[0],potions=[name('potions',x) for x in b['potions']],slots=b['potion_slots'],
            relics=[[name('relics',x),n]for x,n in b['relics']],hand=[card(c) for c in b['hand']],
            discarded=[card(c) for c in b['discard']],exhausted=[card(c) for c in b['exhaust']],choice=None,menu=[])
        if b['choice']:
            c=b['choice'];out['choice']=dict(c,options=[[name('cards',i),t,card(v),extra]for i,t,v,extra in c['options']])
        if f:
            out.update(mask=f['mask'],menu=[actions.index(parse_action(x)) for x in f['menu']],
                instances=[instance(hand,f['instances'][j])for j in range(len(b['hand']))])
            assert instance(foes,f['enemies'][0])==1
        return frames.index(out)
    def frame(f):return board(f['board'],f)
    at=0;events=[];nodes={():0};seen={};order=None;post={};prev={};root=None
    def emit(e):
        events.append(dict(event_id=len(events)+1,at=at,**e))
    for event in r['trace1']:
        x=dict(event);t=x['type']
        if t=='offers':
            assert order is None;order=x;continue
        if t=='combo':
            x.update({k:v for k,v in order.items() if k!='type'});order=None
        if t=='init':
            f=x.pop('frame');root=frame(f);post[0]=root;prev[0]=sig(f)
            x.update(state=root)
        if t=='pop':
            prefix=tuple(x.pop('prefix'))
            x.update(parent=nodes[prefix])
        if t=='step':
            at+=1;path=tuple(x['path']);parent=nodes[path[:-1]];f=x.pop('frame')
            assert at==x.pop('i') and path not in nodes and prev[parent]==sig(f),(key,at,parent)
            assert post[parent]==frame(f)
            nodes[path]=at
            x.update(parent=parent,pre=post[parent],depth=len(path),first=path[0])
        if t=='draw':
            assert x['known']==0
            continue
        if t=='after':
            f=x.pop('frame');prev[at]=sig(f);post[at]=frame(f)
            x.update(state=post[at])
        if t=='stop':
            b=x.pop('board');end=x.pop('end')
            if x['why']=='C':
                post[at]=board(b);x.update(state=post[at]);seen[at]=b
            elif x['why']=='terminal':
                assert end['terminal']
                x.update(hp=end['hp']);seen[at]=end
            else:assert end is None and b is None
        if t=='admit':
            o=r['options'][x['id']]
            assert x['path']==o['actions'] and o['end']==seen[at],(key,at,x['id'])
        if t=='finish':x['queue']=[[nodes[tuple(p)],i,j,ref]for p,i,j,ref in x['queue']]
        emit(x)
    assert at==r['stats']['steps'] and events[-1]['type']=='finish' and order is None
    for e in stages(q):emit(e)
    panel,i,j,step=CASES[key[0]]
    settled,=w['settled']
    hindsight={k:settled[k] for k in ['win','hp','potions','enc']}
    hindsight['fightActions']=len(settled['actions'])
    if key=='CW48':
        second=w['search_log'][1]
        assert second['step']==5
        hindsight['later']=dict(step=5,path=w['tape'][5:])
        assert second['options'][second['chance_override']]['actions']==hindsight['later']['path']
    return dict(origin=dict(panel=panel,i=i,j=j,step=step,fight={'A':2,'B':15,'C':11,'D':5}[key[0]],
        commit='9a5f505a' if panel=='deep' else 'd27458e3'),key=key,events=events,stats=r['stats'],root=root,
        retrospective=hindsight,names=names,cards=cards.rows,actions=actions.rows,states=frames.rows)
def generate(tag):
    source=T/'runs'/tag
    maps=language()
    data={}
    for k in RUNS:
        q=read(source/(k+'.gz'))
        d=publish(k,q,maps)
        data[k]=d
    return dict(schema='COMBAT-TRACE-1/1',runs=data)
if __name__=='__main__':
    data=generate(sys.argv[1])
    for key,d in data['runs'].items():
        print(key,len(raw(d)),len(d['states']),len(d['events']),[k for k,v in d['names'].items()if k==v])
    print(put(PUBLIC,data,9))
