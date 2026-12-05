"""Render original-world public witnesses as Chinese combat records."""
from collections import Counter
import gzip
import json
import re

from fast1_paths import OUT, RAW, REPO, sha

LOC={name:json.loads((REPO/'localization_zhs'/f'{name}.json').read_bytes())
     for name in ('cards','relics','potions','powers','monsters','intents','encounters')}
BOOK=REPO/'experiments/m1-rep-12h-night/physical-decision-review.md'


def tr(group, kind):
    kind=kind.removeprefix('MonsterId("').removesuffix('")')
    key=re.sub(r'(?<=[a-z0-9])(?=[A-Z])','_',kind).upper()
    for base in (key,key.removesuffix('_CARD'),key+'_POWER'):
        for suffix in ('.title','.name'):
            if base+suffix in LOC[group]:
                return LOC[group][base+suffix]
    return {'MultiAttack':'多段攻击','Attack':'攻击','Unknown':'未知','Sleep':'睡眠',
            'DingyDagger':'旧匕首（DingyDagger）','SetupStrike':'预备打击（本回合临时力量）'}.get(kind,kind)


def join(values):
    return '、'.join(values) or '无'


def card(c):
    return tr('cards',c['kind'])+('+'+str(c['level']) if c['level'] else '')


def cards(cs):
    return join(map(card,cs))


def bag(b):
    return join(f'{card(c)}×{n}' for c,n in b['bag'])


def effects(c,b):
    k,d,g,u=c['kind'],c['damage'],c['block'],int(c['level']>0)
    hit=f'造成 {d} 点伤害'
    shield=f'获得 {g} 点格挡'
    strikes=sum(bool(int(re.search(r'\d+',x['tags'])[0])&1) for zone in
                ('hand','top','bottom','play','exhaust','discard') for x in b[zone])
    strikes+=sum(n for x,n in b['bag'] if int(re.search(r'\d+',x['tags'])[0])&1)
    return {'StrikeIronclad':hit,'DefendIronclad':shield,'Bash':hit+f'，施加 {2+u} 层易伤',
            'Cinder':hit+'，随机消耗一张手牌','SetupStrikeCard':hit+f'，本回合获得 {3+u} 力量',
            'IronWave':shield+'，'+hit,'Anger':hit+'，将一张复制加入弃牌堆','Inflame':f'获得 {2+u} 力量',
            'PerfectedStrike':f'当前 {strikes} 张打击标签牌，基础 {d}＋{2+u}×{strikes}＝{d+(2+u)*strikes} 伤害',
            'AscendersBane':'不可打出，虚无（回合结束时从手牌消耗）','Injury':'不可打出',
            'Stack':f'获得等于弃牌数量的格挡，当前 {len(b["discard"])+3*u} 点',
            'DrumOfBattleCard':f'抽 2 张，此牌被消耗时获得 {2+u} 能量',
            'Stomp':f'对所有敌人造成 {d} 伤害，本回合每打出一张攻击牌减 1 费',
            'Dismantle':hit+'，若目标已有易伤则攻击两次','PommelStrike':hit+f'，抽 {1+u} 张',
            'Breakthrough':f'失去 1 HP，对所有敌人造成 {d} 伤害',
            'Taunt':shield+f'，施加 {1+u} 层易伤'}[k]


def stacks(group,items):
    return join(tr(group,k)+(f' {v}' if v is not None else '') for k,v in items)


def intent(e):
    vs=e['visible_intents'] or ([e['intent']] if e['intent'] else [])
    dmg=e['attack']
    return join(tr('intents',s) for s in vs)+(f'（{dmg[0]}×{dmg[1]}）' if dmg else '')


def enemy(e,i):
    return f"敌{i} {tr('monsters',e['kind'])} HP {e['hp']}/{e['max_hp']}，格挡 {e['block']}，能力 {stacks('powers',e['powers'])}，意图 {intent(e)}"


def action(b,a):
    if a=='EndTurn':
        return '结束回合'
    target=re.search(r'target: Some\((\d+)\)',a)
    if target:
        t=int(target[1])
        tail=f" → 敌{t} {tr('monsters',b['enemies'][t]['kind'])}"
    else:
        tail=''
    if a.startswith('PlayCard'):
        i=int(re.search(r'hand_idx: (\d+)',a)[1])
        c=b['hand'][i]
        if not tail:
            tail={'Self_':' → 自身','AllEnemies':' → 全体敌人'}.get(c['target'],'（无指定目标）')
        return f'{card(c)}〔手{i}〕'+tail
    if 'Potion' in a:
        i=int(re.search(r'potion_slot: (\d+)',a)[1])
        p=b['potions'][b['potion_slots'].index(i)]
        return ('喝' if a.startswith('Drink') else '弃置')+tr('potions',p)+f'〔槽{i}〕'+(tail or '（无指定目标）')
    raise ValueError(a)


def table(headers,rows):
    return ['| '+' | '.join(headers)+' |','|'+'---|'*len(headers),
            *['| '+' | '.join(map(str,r))+' |' for r in rows],'']


def player(b):
    return f"HP {b['hp']}/{b['max_hp']}，格挡 {b['block']}，能量 {b['energy']}/{b['max_energy']}，能力 {stacks('powers',b['powers'])}"


def endpoint(b):
    if b.get('terminal'):
        return f"终局 HP {b['hp']}"
    return (f"第 {b['round']} 轮抽牌前，"+player(b)+'。'+'，'.join(enemy(e,i) for i,e in enumerate(b['enemies']))
            +f"。手牌 {cards(b['hand'])}，已知顶 {cards(b['top'])}，已知底 {cards(b['bottom'])}，未知 {bag(b)}，"
             f"弃牌 {cards(b['discard'])}，消耗 {cards(b['exhaust'])}，打出区 {cards(b['play'])}。")


def path(w,start,seq):
    out=[]
    for i,n in enumerate(seq,start):
        row=w['rows'][i]
        assert n==row['native']
        out.append(f"#{n} "+action(row['board'],row['full_menu'][n]))
    return ' → '.join(out)


def diff(x,y):
    parts=[]
    for k,cn in [('hp','HP'),('block','格挡'),('energy','能量')]:
        if x[k]!=y[k]:
            parts.append(f'{cn} {x[k]}→{y[k]}')
    if x['powers']!=y['powers']:
        parts.append('玩家能力 '+stacks('powers',x['powers'])+' → '+stacks('powers',y['powers']))
    for i,(v,z) in enumerate(zip(x['enemies'],y['enemies'])):
        if v!=z:
            parts.append(enemy(z,i)+f"（此前 HP {v['hp']}，格挡 {v['block']}）")
    if len(x['enemies'])!=len(y['enemies']):
        parts.append('敌方阵容 '+join(enemy(e,i) for i,e in enumerate(y['enemies'])))
    for k,cn in [('hand','手牌'),('discard','弃牌'),('exhaust','消耗'),('play','打出区')]:
        a,c=Counter(map(card,x[k])),Counter(map(card,y[k]))
        for sign,count in [('＋',c-a),('－',a-c)]:
            if count:
                parts.append(cn+sign+join(f'{x}×{n}' for x,n in count.items()))
    if x['potions']!=y['potions']:
        parts.append('剩余药水 '+join(tr('potions',p) for p in y['potions']))
    return '，'.join(parts) or '公开数值及各牌区数量相同'


def route(w,start,global_step,title):
    rows=w['rows']
    f,=w['settled']
    end,boundary=next(((s,b) for s,b in f['cs'] if s>=start),(len(rows)-1,None))
    report=[f'**{title}**','']
    trace=[]
    for i in range(start,end+1):
        row=rows[i]
        n=row['native']
        b=row['board']
        after=boundary if i==end and boundary else rows[i+1]['board'] if i+1<len(rows) else None
        note=diff(b,after) if after else f"终局{'胜' if f['win'] else '败'}，结算 HP {f['hp']}，全场耗药 {f['potions']}"
        trace.append([global_step+i-start,f'#{n} '+action(b,row['full_menu'][n]),note])
    report+=table(['步','实际动作','该步公开变化（含随动作自动结算的效果）'],trace)
    if boundary:
        report+=['到达 C。'+endpoint(boundary),'']
        if end+1<len(rows):
            nx=rows[end+1]['board']
            report+=[f"随后实际进入第 {nx['round']} 轮决策，手牌 {cards(nx['hand'])}。",'']
    else:
        report+=['战斗已结束，后续意图未发生。','']
    return report


def scene(d):
    w=d['module_world']
    arm,step=d['arm'],d['step']
    r=w['rows'][step]
    b=r['board']
    f,=w['settled']
    q=d['base_query']
    m=d['module_query']
    base=d['base_world']
    out=[f"## {d['seed']} · 第 {d['floor']} 层 · {arm} 第 {step} 步",'',
         f"遭遇 {tr('encounters',f['enc'])}（{f['enc']}），入口 HP {f['entry']}。物理动作前缀（战斗内） "
         +('、'.join(str(a[1]) for a in f['actions'][:step]) or '空')+'。'+
         ('此前两臂物理动作相同。' if d['shared'] else '第 5 步已沿 R 路线结束回合。此处从该路线的真实现场重新运行 A32 作为同根参考。'),'',
         f"第 {b['round']} 轮，第 {b['turn']} 回合，玩家行动阶段。"+player(b)+
         f"。金币 {b['gold']}，星星 {b['stars']}，遗物 {stacks('relics',b['relics'])}，药水 "
         +join(tr('potions',p) for p in b['potions'])+'。','']
    max_hp,gold,relics,potions=f['before']
    out+=['入口构筑保留卡牌实例与次序。'+cards([w['cards'][i] for i in f['deck']])+'。'
          +f"入口最大 HP {max_hp}，金币 {gold}，遗物 {stacks('relics',relics)}，药水 "
          +join(tr('potions',p) for p in potions)+'。','']
    out+=table(['手牌槽','卡牌','当前费用','基础效果（实际伤害、格挡另受在场能力影响）'],
          [[i,card(c),'不可打出' if c['base_cost']==-1 and c['card_type']=='Curse' else c['cost'],effects(c,b)] for i,c in enumerate(b['hand'])])
    out+=[f"已知牌顶 {cards(b['top'])}，已知牌底 {cards(b['bottom'])}。未知抽牌堆多重集为 {bag(b)}。",
          f"弃牌堆 {cards(b['discard'])}。消耗堆 {cards(b['exhaust'])}。打出区 {cards(b['play'])}。",'']
    for i,e in enumerate(b['enemies']):
        # Only Seapunk among these five encounters has a successor in the frozen
        # public forecast table (battle_local.rs). This scene shows SEA_KICK.
        forecast='冻结公开预测为未知'
        if e['kind']=='MonsterId("Seapunk")':
            assert e['visible_intents']==['Attack']
            forecast='由公开招式循环可知为回旋踢（多段攻击，基础 2×4）'
        out+=[f"- {enemy(e,i)}（实体 {r['enemy_ids'][i]}）。下一意图{forecast}。"]
    out+=['','原生完整合法菜单（编号从 0 开始）。','']
    out+=table(['编号','动作及目标'],[(i,action(b,a)) for i,a in enumerate(r['full_menu'])])
    chosen=q['chosen']
    option=q['options'][chosen]
    values=q['night_score']['values']
    rivals=sorted([v for i,v in enumerate(values) if i!=chosen],reverse=True)
    out+=[f"**A32 完整参考方案**　候选 {chosen}，旧 C 分 {values[chosen]:.9f}"+
          (f"，领先其余最高分 {values[chosen]-rivals[0]:.9f}" if rivals else '')+'。','',
          path(base,q['step'],option['actions'])+'。','', '方案终点 '+endpoint(option['end']),'']
    if arm=='R4096':
        meta=m['night_score']
        chosen_r=m['revealed']
        randoms=meta['query']['random']
        out+=[f"**R 实际选择**　#{chosen_r} "+action(b,r['full_menu'][chosen_r])+
              f"。判定阈值 +0.5 HP，预测相对确定性方案 {meta['reveal_witness']['estimated_hp_gap']:+.9f} HP。",'']
        out+=table(['揭晓动作','相对确定性方案的预测 HP 差'],
            [[f"#{v['action']} "+action(b,v['binding']),f'{s:+.9f}'] for v,s in zip(randoms,meta['predictions'],strict=True)])
        actual=meta['reveal_witness']['action']
        post=w['rows'][step+1]['board']
        if actual['kind']=='end_turn':
            # Both original H2 snapshots have Stampede 1. Auto-play resolves
            # before ordinary end-turn discard, so the first appended attack
            # (or its Anger copy) identifies the reveal even across reshuffle.
            assert dict(b['powers'])['Stampede']==1
            c=dict(f['cs'])[step]
            assert c['discard'][:len(b['discard'])]==b['discard']
            played=c['discard'][len(b['discard'])]
            assert played in b['hand'] and played['card_type']=='Attack'
            revealed=f"惊逃在清手牌前自动打出{card(played)}，目标为唯一敌人{tr('monsters',b['enemies'][0]['kind'])}。其身份由抽牌前 C 的弃牌顺序核对。"
        elif actual['event']=='unknown_draw':
            kept=b['hand'][:actual['card']]+b['hand'][actual['card']+1:]
            assert list(map(card,post['hand'][:len(kept)]))==list(map(card,kept))
            revealed='实际新抽入手中（先后顺序）为'+cards(post['hand'][len(kept):])+'。'
        else:
            assert b['hand'][actual['card']]['kind']=='Cinder' and post['exhaust'][:len(b['exhaust'])]==b['exhaust']
            revealed='余烬随机消耗了'+cards(post['exhaust'][len(b['exhaust']):])+'。'
        out+=['**原世界首次揭晓结果**　'+revealed,'']
    else:
        for matrix in d['matrices']:
            old,new=matrix['old'],matrix['new']
            oi,ni=matrix['old_best'],matrix['new_best']
            assert oi==chosen and ni==m['chosen']
            out+=[f"**同一组 {len(old)} 个完整候选 C**　旧评价器部署候选 {oi}，V 部署候选 {ni}。"
                  f"以 V 所选减去旧版所选，旧分差 {old[ni]-old[oi]:+.9f}，V 分差 {new[ni]-new[oi]:+.9f}。并列保留原菜单顺序。",'']
            rows=[]
            for i,(o,seq) in enumerate(zip(matrix['options'],matrix['paths'],strict=True)):
                plan=' → '.join(action(x['board'],x['action']) for x in seq)
                ranks=[sorted(range(len(scores)),key=scores.__getitem__,reverse=True).index(i)+1 for scores in (old,new)]
                end=o['end']
                state=f"我 {end['hp']} HP"
                if end.get('terminal'):
                    state+='（终）'
                else:
                    state+=f" / {end['block']} 格挡，敌 "+'/'.join(str(e['hp']) for e in end['enemies'])+' HP'
                rows.append([i,plan,state,f'{old[i]:.9f}',ranks[0],f'{new[i]:.9f}',ranks[1]])
            out+=table(['候选','完整动作序列','终点摘要','旧 C','旧序','V65536','V序'],rows)
            out+=['<details><summary>展开全部候选的终点 C，含手牌、敌人能力及牌堆</summary>','']
            out.extend(f"- 候选 {i}。{endpoint(o['end'])}" for i,o in enumerate(matrix['options']))
            out+=['','</details>','']
            out+=['V 实际部署 '+path(w,m['step'],matrix['options'][ni]['actions'])+
                  f"。该方案的旧分为 {old[ni]:.9f}，V 分为 {new[ni]:.9f}。",'']
    out+=['下轮意图随实际路线列在 C 终点。决策现场的当前意图取自原生可见意图列表，后续回合显示的意图只用于事后复盘。','']
    out+=route(base,d['base_step'],step,'同根 A32 至下一 C 或终局')
    out+=route(w,step,step,arm+' 至下一 C 或终局')
    if 'hybrid' in d:
        joint=d['hybrid_full']
        out+=[f"**强制一次真实揭晓再交回 A32**　从本现场只强制 #{m['revealed']}，随后按原世界随机流和冻结 A32 运行。"
              f"原入口 A32 {d['original_hp']['hp']} HP，本现场立即交回 A32 {d['root_a']['settled'][0]['hp']} HP，"
              f"指定揭晓后交回 A32 {joint['hp']} HP（{'胜' if joint['win'] else '败'}，全场耗药 {joint['potions']}），"
              f"全程 R {d['module_hp']['hp']} HP。拼接后的整场动作带已独立原生重放。",'']
    else:
        out+=[f"整场结算为 A32 {d['original_hp']['hp']} HP、V65536 {d['module_hp']['hp']} HP。",'']
    return out+['H2 原轨迹索引 \x60'+d['source']+'\x60。','']


def main():
    data=json.loads((OUT/'physical-review-index.json').read_bytes())['scenes']
    assert len(data)==7
    out=['# REP-12H　七个原生决策现场','',
         '七个现场来自五个原始开发世界。按战斗入口和指定臂的物理前缀恢复，每次都核对原生动作及结算。下文步号、手牌槽和敌方槽均从 0 起。C 是下一轮自然抽牌前的公开边界，分数为冻结评价器的实际输出。','']
    out+=table(['世界','现场','原入口 A32 HP','该步单次揭晓后 A32 HP','全程模块 HP'],
            [[s['seed'],s['arm']+' / '+str(s['step']),s['old'],s['hybrid'] if s['hybrid'] is not None else '—',s['actual']] for s in data])
    later=next(s for s in data if not s['shared'])
    trace=json.loads(gzip.decompress((RAW/'public-review'/later['file']).read_bytes()))
    out += [f"世界 {later['seed']} 第 {later['step']} 步已经经历 R 上一步的揭晓。从该现场立即交回 A32 的结算为 "
            f"{trace['root_a']['settled'][0]['hp']} HP。表中的 {later['old']} HP 是从原战斗入口全程使用 A32 的结算。",'']
    for s in data:
        raw=RAW/'public-review'/s['file']
        assert sha(raw)==s['sha256']
        out+=scene(json.loads(gzip.decompress(raw.read_bytes())))
        rel='../../../sts2-assets/experiment-logs/infra-fast-1/'+OUT.name+'/public-review/'+s['file']
        out += [f'[本现场完整公开帧、双路线及评分账本]({rel})','']
    out+=['原始恢复帧、模型指纹和重放记录按病例校验。旧 12D 文字账本按其历史 Windows 换行形式核对封存哈希，冻结引擎与权重直接核对文件字节。'
          '[原生复盘索引](../m1-infra-fast-1/'+OUT.name+'/physical-review-index.json) · [原始十例入口](failure-review.md)','']
    BOOK.write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    main()
