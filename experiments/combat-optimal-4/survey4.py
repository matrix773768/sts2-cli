from plan4 import *
import re,statistics
from pool4 import pool
INFO=[
 ('蓄力→两次单击→双击→两次单击','神器与力量，首帧零格挡','已实现','固定 HP，检验神器和力量'),
 ('中史莱姆首动塞牌，Flyconid 初始脆弱或重击等权','孢子冷却 2/3 与禁止连用，Slimed','第一次塞牌后牌堆长度改变','需动态扩牌和冷却'),
 ('幻象→Swipe→随机 0.4/0.6 禁连','召唤 EyeWithTeeth 与力量','幻象后增加生物','需跟踪召唤生命周期'),
 ('边 Jab 中 Whirlwind，后续随机','Slippery 每回合首次受击限制','首击后同回合二击须区分受击标志','第三槽与逐击触发'),
 ('Claw→余下等权，Roar 一次','不连用，易伤按击取整','已实现','随机动作历史，D0 压力明显'),
 ('按种类依次为 Swing1、Killshot、Beat、Reload、Track','独立周期、格挡、Roar 和 Hounds','首次同时出现三种不同相位','60 个有序编队'),
 ('Shrink 和 First Acid Goop 开始独立周期','缩小、力量与伤害取整','Shrink 后普通打击需乘子','备选二，额外乘法规则'),
 ('Slice 和 Hiss 错相','顺序槽，力量与临时格挡','已实现','父版固定旧锚'),
 ('中型 Sticky Shot，小 Twig 固定，Leaf 随机禁连','Slimed 与 Twig 连用历史','首帧四槽及首轮塞牌','动态牌池和四槽'),
 ('Constrict→随机 Twack 或 Lash，交替','持续效果、格挡、同伴随机','首轮束缚及可变槽数','分支机制较多'),
 ('Energy Orb 循环，Flyconid 初始二选一','每击增力、孢子冷却、脆弱与易伤','首个孢子改变后续分布','需双冷却计数'),
 ('Swipe→Grasping Vines→Chomp','Tangled 使攻击加费','缠绕后同手合法集变化','需要动态费用'),
 ('三相错位随机轮转，后续循环','GLOMP 9、GOOP 脆弱 2、WHIP 3×2，Ravenous 5','首次击杀引发同伴反应与眩晕','第三槽及死亡触发，无法沿用支配'),
 ('双方 Incantation 后各自循环','异步 Ritual 和基础攻击差异','首回合后双 Ritual','备选三，与 O3 同源，少格挡'),
 ('LATCH、TACKLE、LASH 等权，最多连用两次','Suck 3、脆弱、连用记忆','首次 Suck 需单独核对','吸取与历史'),
 ('Gimme→Double Smash→Hehe','偷金与 Surprise，死后生成两只','原怪清零仍需展开下一阶段','金币和后继生物'),
 ('Haunt→Swipe 与 Stomp 交替','虚弱及五张 Dazed','首回合后牌堆扩大','动态牌池'),
 ('Advanced Gas→Bloat 与 Super Gas Blast 交替','Smoggy、Gas Bomb 与 Minion','Bloat 后爆炸与胜利条件','多召唤槽'),
 ('Defend→双击→重击','神器、10 格挡与脆弱','已做规则先导，未纳入确认','备选一，机制接近 Cubex，压力低'),
 ('Incantation 与 Sea Kick 起手，随后两套周期','Ritual 2、连击、力量与 8 格挡','已实现','异构双敌，另一地区压力靠前'),
 ('Jet 与 Pressurize 交替','Plating 9 和力量 +4','受击后镀层动态衰减','未编码镀层'),
 ('三相错位开局，随后条件随机','援军上限 3，计时、空槽、同伴意图','空槽形成后可用援军改变分布','全队历史与召唤')]
def roster(i,v):
    L,T='LeafSlime','TwigSlime'
    if i==1:return [([x+'M',v[1]],2)for x in (L,T)]
    if i==5:return [(list(x),60)for x in permutations([s+'RubyRaider'for s in ['Axe','Assassin','Brute','Crossbow','Tracker']],3)]
    if i==8:return [(v,2),(v[:2]+v[:1:-1],2)]
    if i==9:return [(v,3)]+[([x+'M',v[-1]],6)for x in (L,T)]+[([x+'S',y+'S',v[-1]],12)for x,y in product((L,T),repeat=2)]
    if i in (12,21):return [(v,3)]*3
    return [(v,1)]
def hp_table():
    f=CORE/'sts2-core/src/monsters.rs'
    return {m:range(int(a),int(b)+1)for m,a,b in re.findall(r'\(MonsterKind::(\w+), \d+, \d+, (\d+), (\d+)\)',f.read_text('utf8').split('fn hp_tough_enemies_scaling_matches_csharp()')[1].split('];')[0])}
def hp_rolls(v,hp,h=(),d=1):
    if not v:yield h,d;return
    r=hp[v[0]];q=[k for k in r if k not in h]or r
    for k in q:yield from hp_rolls(v[1:],hp,h+(k,),d*len(q))
def snapshot():
    hp=hp_table();survey=[];examples=[];cases0=[];pan=panel()
    assert pan==read(K/'screen/panel.json')
    for i,k in enumerate(IDS):
        a,v=pool()[k];intent,mech,block,why=INFO[i]
        meta=read(K/f'screen/{i}.gz');assert len(meta)==8 and all('loss'in x for x in meta)
        f=meta[0]['first'];r=roster(i,v);assert sum(F(1,d)for _,d in r)==1
        h0=tuple(q['hp']for q in f['board']['enemies']);valid=False
        for j,(ro,d)in enumerate(r):
            hs=list(hp_rolls(ro,hp));assert sum(F(1,t)for _,t in hs)==1
            if [q['kind'].split('"')[1]for q in f['board']['enemies']]==ro and h0 in dict(hs):valid=True
            cases0.append(dict(i=i,variant=j,spawn=' '.join(ro),rotation=j if i in (12,21)else '-',roster_prob=F(1,d),hp_ranges=' '.join(f'{min(hp[m])}..{max(hp[m])}'for m in ro),ordered_hp=len(hs),joint_probabilities=' '.join(str(F(1,d*t))for t in sorted(set(q for h,q in hs)))))
        assert valid
        for u in (0,1):
            b=[p for p in meta if p['a']==u];x=b[0]
            assert len(b)==4 and x['s']==1101
            samples=[p['loss']for p in b]
            seen=' '.join(f"{q['hp']}/{q['intent']}"for q in x['first']['board']['enemies'])
            survey.append(dict(i=i,area=a,pool='Normal',encounter_id=k,variant=len(r),source='act1_'+a+'.rs + run_room_gen.rs',eligibility='Monster !weak',monsters=' '.join(v),legal_entries=sum(z['ordered_hp']for z in cases0 if z['i']==i),weights='ROSTER.csv, sequential HP',intent_rng=intent,mechanisms=mech,hp_dependency='无限HP适用'if i in order else '未认证，保留原生HP',policy='P@192',sample_origin='V0_113_0 screen 1101-1104',donors=4,n=4,loss_mean=statistics.mean(samples),deaths=sum(p['death']for p in b),rounds=statistics.mean(p['rounds']for p in b),deck_context=DECKS[u],cards=11+u,entry_hp=64,pilot_kind='native one action',depth=1,states=x['states'],branches=x['branches'],reveals=x['reveals'],cpu_ms=x['cpu']/1e6,wall_ms=x['wall']/1e6,peak_mb=x['peak']/1e6,L='NA',U='NA',blocker=block,priority='selected'if i in order else 'reserve'if i in (18,6,13)else 'survey',role='O'+str(order.index(i))if i in order else '-',reason=why,panel=pan['n'][k],panel_donors=pan['worlds'][k],observed=seen,fixture=f'screen/{i}.gz@{u}'))
            examples.extend(dict(i=i,a=u,s=q['s'],loss=q['loss'],death=q['death'],rounds=q['rounds'],wall_s=q['seconds'],trace=q['digest'])for q in b)
    return {'SURVEY':survey,'SCREEN':examples,'ROSTER':cases0}
def natural():
    p=L/'combat-night-20261224/run01/fixed/f5'
    f=p/'matrix.gz';s=read(p/'spec.json')
    assert hashfile(f)==read(p/'verified.json')['results']and s['arms']['P']['cap']==192
    rows=[r for r in read(f)if r['origin']=='od1-fresh'and r['cell']=='1.Normal'and r['arm']=='P']
    assert all(r['full']for r in rows)and set(r['enc']for r in rows)==set(IDS)
    out=[]
    for i,k in enumerate(IDS):
        v=[r for r in rows if r['enc']==k]
        def avg(key):return statistics.mean(r[key]for r in v)
        out.append(dict(i=i,enc=k,archive='combat-night-20261224/f5',arm='P archive',n=len(v),donors=len(set(r['master']for r in v)),mean_entry=avg('entry_hp'),net_loss=avg('loss'),deaths=sum(1-r['win']for r in v),potions=avg('drink'),actions=avg('actions'),cards='NA',turns='NA',sha=hashfile(f)))
    return out
if __name__=='__main__':
    data=snapshot();data['NATURAL']=natural()
    for name,items in data.items():table(name,items);print(name,len(items))
