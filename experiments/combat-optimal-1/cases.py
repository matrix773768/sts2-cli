from tables import *
from diagnose import Q,Buffered,decode,CODES
from audit import counts,replay
def witness_path(s,lab,dp):
    from replay1 import online
    t=read(OUT/f'proof/{s%8}.gz')['t']
    return online(s,lab,dp,t)
def choose(o,i):
    pool=[s for s in o if s%8==i]
    def order(s):
        a=o[s]['W']['d']['log'];v=a[0]
        if i==6 and o[s]['W']['loss']!=o[s]['P']['loss']:return 100+o[s]['W']['loss']-o[s]['P']['loss']
        if v['tag']!='miss':return -10
        return (5 if (i==0 and v['cost']>v['paid']or i==1 and v['cost']<v['paid']or i==3 and 'B0'in v['p']or i==5 and v['pool']=='miss')else 0)+float(F(v['lo']))
    if i==7:return pool[0]
    return max(pool,key=order)
def casefiles():
    o,_=panels();lab=Buffered();q=Q()
    from bridge import Solver
    solver=Solver()
    lines=['# 从公开观察到实际出牌','',
        '每例取自固定样本，按已知差异选作讲解。只用整份样本估计损失。S、D、B、X、E 分别为打击、防御、重击、黏液、结束，C 为诅咒。数字是固定敌方槽位。斜线分隔回合。下列同一种子的一次战损与条件期望分开记录。','']
    rows=[];proofs=[];evidence=[]
    for i in range(8):
        s=choose(o,i);r=o[s];v=r['W'];b=r['P'];log=v['d']['log']
        lines.extend([f"## {IDS[i]} · {s}",'',f"入口 {v['cell']}，起手 {v['hand']}。",''])
        if i!=7:
            a=witness_path(s,lab,solver);proofs.append(a)
            z=lab(seed=s,init=True,actions=a['tape'])
            lines.extend([f"最优见证实付 {a['loss']}，执行 "+' / '.join(show(y['word'])for y in a['parts'])+'。',''])
        for arm in ('P','W'):
            d=r[arm];lines.extend([f"{arm} 实付 {d['loss']}，执行 "+' / '.join(show(y)for y in d['history'])+'。',''])
        if i==7:
            lines.extend(['这类入口有黏液抽牌，只报告两条冻结轨迹。没有给该例指派最优动作。','']);continue
        j=next((k for k,l in enumerate(log)if l['tag']=='miss'),0)
        x=log[j];f=lab(seed=s,init=True,actions=v['tape']);h=f[x['offset']]
        g=x['g'];g=(g[0],tuple(g[1]),tuple(g[2]),*g[3:]);hand=tuple(x['h']);bag=tuple(x['b'])
        val,word,d=q.q(12-j%2,g,bag,hand)
        assert str(val)==x['value']
        actual=tuple(x['actual']);diff=next((k+1 for k,(a1,b1)in enumerate(zip(actual,word))if a1!=b1),'无')
        raw1=read(OUT/f'pairs/raw/{s}-W.gz')['w'];opt=next((y for y in raw1['search_log']if y['step']==x['offset']),{})
        slots=[CODES[k['kind']]for k in h['board']['hand']]
        pool=defaultdict(list)
        for idx,y in enumerate(opt.get('options',[])):
            key=decode(g,slots,y['actions'])
            pool[key].append([idx,(opt.get('scores')or [None]*len(opt['options']))[idx]])
        for seq,(l,u,pay,_) in d.items():
            options=[b2 for a2,vals in pool.items()if seq[:len(a2)]==a2 for b2 in vals]
            rows.append(dict(seed=s,turn=j+1,act=show(seq),cost=pay,Qlow=l,Qhigh=u,V=val,exact_opt=(u==val),observed=(seq==actual),pool_indices=' '.join(str(y[0])for y in options),quotes=' '.join(str(y[1])for y in options)))
        visible=', '.join(str((e['hp'],e['attack'] or e['intent']))for e in h['board']['enemies'])
        fmtq=lambda a:f'{float(F(a)):.5f}'
        name={'optimal':'含最优延伸','miss':'缺少最优延伸','none':'该步没有留存的候选行','unknown':'待定'}[x['pool']]
        p='、'.join(show(v1)for v1 in x['ties'])
        lines.extend([f"在 W 实际访问的第 {j+1} 回合，手牌 {hands(hand)}，敌方血量与意图为 {visible}。最优段有 {p}。选择 {show(word)} 时当回合损失 {d[word][2]}，未来期望损失 {fmtq(val-d[word][2])}。W 选择 {show(actual)} 时当回合损失 {d[actual][2]}，若此后最优则未来损失 {fmtq(d[actual][0]-d[actual][2])}。两段首个不同动作序号为 {diff}，该段损失增量 {fmtq(d[actual][0]-val)}。",'',
            f"数学模型有 {len(d)} 种合法段。W 留存 {x['n']} 条候选，{name}。原始选中索引 {x['chosen'] if x['chosen'] is not None else 'NA'}。CASE-Q.csv 逐项列出合法段及兼容候选的原始索引和报价。",''])
        if j+1<len(log):
            y=log[j+1]
            lines.extend([f"实际跨回合揭晓 {hands(tuple(y['h']))}，W 接着执行 {show(y['actual'])}。该条件下的一个最优段为 {show(y['p'])}。",''])
        evidence.append((s,j))
    same=next(s for s,r in o.items()if s%8<7 and all(F(r[a]['d']['l'])==0 for a in ['W','P']))
    lines.extend(['## 没有改进空间的实际路径','',f"种子 {same} 的 P 与 W 沿各自已访问观察，每段精确增量均为 0。单次路径为 0 只说明这次没有偏离最优延伸。",''])
    (D/'CASES.md').write_bytes(('\n'.join(lines).rstrip()+'\n').encode())
    table('CASE-Q',rows);lab.close();solver.close();q.dp.close()
    put(OUT/'caseproof.gz',dict(cases=evidence,online=proofs))
if __name__=='__main__':casefiles()
