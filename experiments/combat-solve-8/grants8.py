"""Attack catalogue against interacting rosters. All original pool outcomes kept."""
from scope8 import *
import risk7,copy
ROSTERS=['LIVING_FOG_NORMAL','FOGMOG_NORMAL','INKLETS_NORMAL','TOADPOLES_WEAK','GREMLIN_MERC_NORMAL','OVERGROWTH_CRAWLERS','CORPSE_SLUGS_NORMAL']
def cases(batch):
    inputs=read(L/'combat-solve-6/run01/lead.gz')['arms']
    for v in inputs:
        if v['source']!='potion':continue
        if batch in ('guest','price'):
            for item in (['Feed','HandOfGreed','BeamCell','SuckerPunch','WahKi']if batch=='guest' else ['ExpectAFight','Rampage','SetupStrikeCard']):
                x=copy.deepcopy(v['inp']);ctrl=x['control'];ctrl['enc']='MAWLER_NORMAL'
                ctrl['add']=[[item,0]]*6
                yield v,x,item
            continue
        if batch in ('relic','health'):
            for item in (['Wuppy','PenNib','Kunai','Kusarigama']if batch=='relic'else ['RegenPotion','FruitJuice','BloodPotion','RedSkull']):
                x=copy.deepcopy(v['inp']);ctrl=x['control'];ctrl['enc']='MAWLER_NORMAL'
                passive=batch=='relic' or item=='RedSkull'
                if passive:ctrl['relics']=[item]
                else:ctrl['potions']=[item,ATT]
                yield v,x,'bare'if passive else 'heal'
            continue
        for e in ROSTERS:
            x=copy.deepcopy(v['inp']);ctrl=x['control'];ctrl['enc']=e
            mode='pair'
            if batch=='fire':
                if e not in ROSTERS[:2]+ROSTERS[5:]:continue
                ctrl['add']=[['InfernoCard',1]]*7;mode='inferno'
            elif batch=='summon':
                if e not in ROSTERS[:2]:continue
                mode='delayed'
            elif batch=='combo':
                if e not in ROSTERS[2:5]:continue
            else:raise ValueError(batch)
            yield v,x,mode
def test(p,u,v,x,mode):
    f,=p(**x);tape=[];events=[];name=v['name']
    if 'Wuppy'in x['control'].get('relics',[]):f['wuppy']=f['pet']
    g=Game8(f);s=g.init;fullpool(u,g)
    def act(a):
        nonlocal f,s
        i=compare8(g,s,u,f)[a];tape.append(i)
        nf,=p(actions=[i]);y,c,w,d=edge8(g,s,a,u,f['board']['hp'],nf)
        if y:compare8(g,y,u,nf)
        events.append([sha(raw(f)),a,i,c,w,d,sha(raw(nf))]);f,s=nf,y
    def play(name):
        menu=compare8(g,s,u,f);ix=risk7.playcard(f,name)
        if not ix:return False
        act(next(a for a,i in menu.items()if i in ix))
        return True
    if mode not in ('heal','delayed','inferno','pair','bare')and not play(mode):return None
    if mode=='heal':act(82)
    if mode=='delayed':
        act(0);act(0)
    if mode=='inferno'and not play('InfernoCard'):return None
    enemies=[e['hp']for e in f['board']['enemies']]
    act(82)
    opts=[q[0]for q in f['board']['choice']['options']]
    assert opts[v['pick']]==name,(opts,name)
    act(98+v['pick']);played=play(name)
    for _ in range(3):
        if not s:break
        if f['board']['choice']:act(next(iter(compare8(g,s,u,f))))
        else:act(0)
    return dict(name=name,inp=x,tape=tape,events=events,played=played,roster=enemies)
def run(tag,label,batch):
    preflight();bind8()
    p=Visible()if batch=='relic'else Probe('g3');out=[];fail=[]
    try:
        with worker8(tag)as u:
            for v,x,mode in cases(batch):
                try:
                    rec=test(p,u,v,x,mode)
                    if rec:out.append(rec)
                except Exception:
                    cur=sys.exc_info()[2];bag={}
                    while cur:
                        if cur.tb_frame.f_code.co_name in ('test','act'):bag.update(cur.tb_frame.f_locals)
                        cur=cur.tb_next
                    fail.append(dict(name=v['name'],inp=x,error=traceback.format_exc()[-1650:],**{a:bag[a]for a in ['f','nf','tape','events']if a in bag}))
                    if len(fail)<=4:print(v['name'],x['control']['enc'],fail[-1]['error'].splitlines()[-1][:125])
                    if u.p.poll()is not None:u.__init__(tag)
    finally:p.close()
    save('fixture/'+label+'.gz',dict(tag=tag,ok=out,failed=fail))
    print('checked',len(out),'played',sum(o['played']for o in out),'fail',len(fail))
if __name__=='__main__':run(*sys.argv[1:])
