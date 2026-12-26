"""Restricted whole-expression recognizer. Never eval or compile matched text."""
from origin3s import *
from functools import lru_cache
class Unsupported(Exception):pass
def need(ok,where):
    if not ok:raise Unsupported(where)
def one(rx,s,reason):
    z=list(re.finditer(rx,s,re.S));need(len(z)==1,reason);return z[0]
@lru_cache(None)
def text(p):
    data=p.read_bytes();h=sha(data)
    need(h==catalog()[p.relative_to(CR).as_posix()],'source pin')
    return data.decode('utf8').replace('\r','')
@lru_cache(1)
def catalog():return pinned()['files']
def clean(s):
    # Pinned subset contains no block comments or quoted delimiters in identifiers.
    return re.sub(r'//[^\n]*','',s)
def small(s):return re.sub(r'\s+','',clean(s))
def block(p,fn):
    s=clean(text(p));m=one(r'\bfn\s+'+fn+r'\s*\([^{;]*\)\s*->\s*[^{;]+\{',s,'signature '+fn)
    level=1
    for j in range(m.end(),len(s)):
        level+=int(s[j]=='{')-int(s[j]=='}')
        if not level:return s[m.end():j],s.count('\n',0,m.start())+1
    raise Unsupported('unbalanced')
def location(p,line):
    name=p.relative_to(CR).as_posix()
    return [name,line,catalog()[name]]
@lru_cache(1)
def registry():
    out={}
    for p in [CORE/'card_effects.rs',*sorted(CC.glob('*/mod.rs'))]:
        for m in re.finditer(r'\(\s*CardId::(\w+),\s*(?:(\w+)::)?(play_\w+)\s+as\s+PlayCardFn\s*,?\s*\)',clean(text(p))):
            k,mod,fn=m.groups()
            handler=p.with_name(mod+'.rs')if mod else p
            row=(handler,fn,location(p,clean(text(p)).count('\n',0,m.start())+1))
            if k in out and out[k][:2]!=row[:2]:out[k]=None
            else:out[k]=row
    return out
def delta(k,p):
    pg=CC/'card_upgrades_generated.rs';s=clean(text(pg))
    m=re.search(r'\bCardId::'+k+r'\s*=>\s*',s)
    if m:
        z=s[m.end():]
        if z.startswith('crate::cards::'):
            ref=re.match(r'crate::cards::(\w+)::(\w+)::upgrade\(\),',z)
            need(ref and p==CC/ref[1]/(ref[2]+'.rs'),'upgrade path')
            b,l=block(p,'upgrade');a=small(b);source=location(p,l)
        else:
            a=small(z.split('}),',1)[0]+'})');source=location(pg,s.count('\n',0,m.start())+1)
    else:
        need('CardId::'+k+' 'not in text(CC/'fool/specs.rs'),'fallback')
        a='None';source=location(pg,s.count('\n',0,s.index('_ => super::fool::specs::upgrade_delta'))+1)
    if a=='None':return [None]*3,source
    d=r'(None|Some\(\d+(?:i8)?\))'
    z=re.fullmatch(r'Some\(CardUpgradeDelta\{cost:'+d+',base_damage:'+d+',base_block:'+d+r',keywords:None,?\}\)',a)
    need(z,'delta')
    return [None if t=='None'else int(re.search(r'\d+',t)[0])for t in z.groups()],source
def meta(k):
    need(k in registry()and registry()[k],'registration')
    p,fn,reg=registry()[k]
    src=CC/'ironclad'/(fn[5:]+'.rs')if p==CORE/'card_effects.rs'else p
    body,l=block(p,fn)
    if 'fn spec('not in text(src):src=CC/'status_specs_generated.rs'
    s=clean(text(src));m=one(r'CardSpec\s*\{\s*id:\s*CardId::'+k+r',([^{}]+)\}',s,'spec')
    vals=small(m[1])
    f=re.fullmatch(r'name:"[A-Z0-9_]+",cost:(\d+),card_type:CardType::(\w+),target_type:TargetType::(\w+),rarity:CardRarity::(\w+),base_damage:(\d+),base_block:(\d+),keywords:CardKeywords::NONE,\.\.CardSpec::base\(\)',vals)
    need(f,'spec fields')
    for stage in ['v0111','v0113']:
        for part in ['_spec','_upgrade_delta']:
            v=block(CC/'v0111.rs',stage+part)[0]
            need(not re.search(r'CardId::'+k+r'\b',v),'version override')
    typ,target=f[2],f[3];base=list(map(int,[f[1],f[5],f[6]]))
    d,u=delta(k,src);plus=[y if y is not None else x for x,y in zip(base,d)]
    return body,dict(name=k,registration=reg,handler=location(p,l),spec=location(src,s.count('\n',0,m.start())+1),
        delta=u,values=[base,plus],type=typ,target=target,rarity=f[4])
def parse(k,body,m):
    b=small(body);fin='EffectResult::Resolved'
    need(b.endswith(fin),'not resolved')
    b=b[:-len(fin)]
    aim=m['target'];typ=m['type'];effects=[]
    target=r'lett=target\.expect\("[A-Za-z0-9:,\-]+"\);'
    if aim=='Enemy':
        v=re.match(target,b);need(v,'target')
        b=b[v.end():]
    guard=r'gain_block_player\(state,current_(?:card_)?block\(state\)\);'
    v=re.match(guard,b)
    if v:effects.append(['guard']);b=b[v.end():]
    hit=r'let_=deal_damage_player_to_enemy\(state,t,'
    if aim=='Enemy' and typ=='Attack':
        v=re.match(r'letbase=current_card_damage\(state\);'+hit+r'base\);|'+hit+r'current_(?:card_)?damage\(state\)\);',b)
        if v:effects.append(['hit',1]);b=b[v.end():]
        grow=re.fullmatch(r'letincrease=ifcurrent_card_upgraded\(state\)\{(\d+)\}else\{(\d+)\};forcin&mutstate.cards\{ifc.card_id==CardId::(\w+)\{c.base_damage=c.base_damage.saturating_add\(increase\);\}\}',b)
        if grow:
            need(grow[3]==k and effects==[['hit',1]],'growth scope')
            effects.append(['grow_all',int(grow[2]),int(grow[1])]);b=''
    times=r'sts2_core::card_effects::resolving_card_attack_hits\(state,'
    if typ=='Attack'and b:
        v=re.fullmatch(r'letdmg=current_damage\(state\);(?:lethits='+times+r'ifcurrent_upgraded\(state\)\{(\d+)\}else\{(\d+)\},?\);for_in0\.\.hits|for_in0\.\.'+times+r'(\d+)\))\{(letSome\(t\)=state.get_random_enemy\(\)else\{break;\};)?'+hit+r'dmg\);\}',b)
        need(v and not effects,'unrecognized attack tail')
        need((aim=='Random'and v[4])or(aim=='Enemy'and not v[4]),'target scope')
        effects.append(['random'if v[4]else'multi',int(v[3]or v[2]),int(v[3]or v[1])]);b=''
    if typ=='Power'and aim=='Self_':
        val=r'ifcurrent_upgraded\(state\)\{(\d+)\}else\{(\d+)\}'
        v=re.fullmatch(r'let(\w+)='+val+r';apply_power_to_player\(state,PowerKind::(\w+),\1\);',b)
        y=re.fullmatch(r'ifletSome\(player_uid\)=state.player.creature_uid\{apply_power_to_creature\(state,player_uid,PowerKind::(\w+),'+val+r',?\);\}',b)
        need((v or y) and not effects,'power form')
        name=v[4]if v else y[1]
        need(name in ('Plating','Strength','Rupture','Thorns','Pyre'),'unmodeled listener')
        effects.append(['add',name,int((v or y)[3]),int((v or y)[2])]);b=''
    if typ=='Skill' and aim=='Self_' and b:
        v=re.fullmatch(r'letblock=resolving_preview\(state,(\w+),None\);gain_block_player\(state,block\);',b)
        need(v and not effects,'preview')
        helper,l=block(registry()[k][0],v[1])
        need(small(helper)=='letdiscard_count=i32::try_from(state.player.discard.len()).unwrap_or(i32::MAX);card.base_block.saturating_add(discard_count)','preview body')
        effects.append(['discard_guard']);b=''
    need(not b and effects and typ in ('Attack','Power','Skill'),'unknown residue')
    shape=tuple(op[0] for op in effects)
    need((typ=='Attack' and shape in (('hit',),('guard','hit'),('hit','grow_all'),('multi',),('random',)))
         or (typ=='Skill' and aim=='Self_' and shape in (('guard',),('discard_guard',)))
         or (typ=='Power' and shape==('add',)),'operation order')
    need(all(0<n<=20 for op,*tail in effects for n in tail if isinstance(n,int)),'literal range')
    for fee,power,block_value in m['values']:
        need((power>0)==(typ=='Attack')and 0<=fee<=4 and 0<=block_value<=50,'printed')
        if block_value:need(effects[0][0]in ('guard','discard_guard'),'block')
    return effects
def extract(k):
    body,m=meta(k)
    m['ops']=parse(k,body,m)
    m['family']='+'.join(x[0]for x in m['ops'])
    return m
def probe(keys):
    for k in keys:
        try:
            row=extract(k);print(k,row['values'],row['ops'])
        except Unsupported as err:print(k,'DENY',err)
if __name__=='__main__':probe(LEARN+REJECT)
