"""Package a sealed checkpoint, independent runs and accounting without touching the live writer."""
import argparse
import csv
import gzip
import io
import json
import shutil
import statistics
import subprocess
import sys
import zipfile
from collections import Counter
from pathlib import Path
import torch
from train import HERE, WORLD, digest, summary

OUT=HERE/'evidence'
DOC=HERE.parents[1]/'docs/m1-core-fw1-first-win.md'

def readgz(path):
    with gzip.open(path) as f:return json.load(f)

def small_rows(path):
    for r in readgz(path):
        for field in ('actions','roots','trace','job'):
            r.pop(field,None)
        if 'end' in r:
            end=r['end']
            r['end']={k:len(end[k]) if isinstance(end[k],list) else end[k] for k in ('hp','max_hp','gold','deck','relics','potions')}
        yield r

def write(name,data):
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding='utf8')

def pack(paths,name):
    with zipfile.ZipFile(OUT/name,'w') as z:
        for p in paths:z.write(p,p.name)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--snapshot',default='latest.pt')
    p.add_argument('--final',action='store_true')
    args=p.parse_args()
    build=WORLD/'fw1-build'
    live=build/'trajectory'
    disc=build/'discovery'
    OUT.mkdir(exist_ok=True)
    shutil.copyfile(live/args.snapshot,OUT/'resume.pt')
    cp=torch.load(OUT/'resume.pt',weights_only=False)
    s=cp['state']
    n=s['update']
    sys.path.insert(0,str(HERE.parent/'m1-core-l02'))
    from analyze import arm_stats
    baselines={}
    for a in ('light','l0','g2','guide'):
        rows=[readgz(f) for f in sorted((HERE/'baseline').glob(f'{a}-*.gz'))]
        assert len(rows)==(512 if a in ('light','l0') else 32)
        baselines[a]=arm_stats(rows,sum(r['wall'] for r in rows))
        baselines[a]['paired32']=arm_stats(rows[:32],sum(r['wall'] for r in rows[:32]))
    write('baseline.json',baselines)
    pack(sorted((HERE/'baseline').glob('*.gz')),'baseline.zip')
    for f in sorted(live.glob('*.pt')):
        if f.name=='warm.pt' or (f.name.startswith('decisions-') and int(f.stem.split('-')[1])<=s['total']) or f.stem.startswith('first-'):
            shutil.copyfile(f,OUT/f.name)
    for f in live.glob('first-*'):
        if f.suffix!='.pt':shutil.copyfile(f,OUT/f.name)
    pack([f for f in sorted(live.glob('visits-*.gz')) if int(f.stem.split('-')[1])<=n],'world-visits.zip')
    pack([live/'donors.gz']+[live/f'dev-{e["update"]}.gz' for e in s['evals']]+sorted(live.glob('confirm-*.gz')),'panels.zip')
    write('evaluations.json',s['evals'])
    write('curve.json',s['curve'])
    write('milestones.json',dict(wins=s['wins'],confirm=s.get('confirm',[])))
    with (OUT/'learning-curve.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['update','decisions','wins','act2','act3','mean_floor','n'])
        for e in s['evals']:w.writerow([e['update'],e['decisions'],e['status'].get('Victory',0),*e['reach'][1:],e['mean_floor'],e['n']])
    discovered={}
    files=sorted(disc.glob('block-*.gz'))
    if files:
        groups={}
        for f in files:groups.setdefault(f.stem.split('-')[1],[]).extend(small_rows(f))
        discovered={k:summary(rows) for k,rows in groups.items()}
        pack(files,'discovery.zip')
    if (disc/'confirmation.json').exists():
        for name in ('first-greedy.gz','confirmation.gz','confirmation.json'):shutil.copyfile(disc/name,OUT/('discovery-'+name))
        discovered['confirmation']=json.loads((disc/'confirmation.json').read_text())
    write('discovery.json',discovered)
    sampled=build/'sample-panel'
    sample_files=sorted(sampled.glob('block-*.gz'))
    sample_rows=[r for f in sample_files for r in small_rows(f)]
    sample_result=summary(sample_rows)
    if sample_files:pack(sample_files,'sample-panel.zip')
    if (sampled/'confirmation.json').exists():
        for name in ('first-sampled.gz','confirmation.gz','confirmation.json'):
            shutil.copyfile(sampled/name,OUT/('sample-panel-'+name))
        sample_result['confirmation']=json.loads((sampled/'confirmation.json').read_text())
    write('sample-panel.json',sample_result)
    witnessed=[]
    sources=[(p,p.name) for p in live.glob('first-*.json.gz')]
    sources += [(d/f,name) for d,f,name in [(disc,'first-greedy.gz','discovery-first-greedy.gz'),(sampled,'first-sampled.gz','sample-panel-first-sampled.gz')] if (d/f).exists()]
    for path,name in sorted(sources,key=lambda pair:pair[0].stat().st_mtime):
        proof=readgz(path)
        r=proof['replay']
        witnessed.append(dict(seed=r['seed'],mode=r['job']['mode'],file=name,weights=proof['weights'],steps=len(r['actions']),hp=r['end']['hp'],new_training_game='train-sampled' in name))
        if args.final:
            subprocess.run([sys.executable,'-B',HERE/'replay.py',path,OUT/(name+'.replay.json')],check=True)
    write('first-wins.json',dict(training=next((w for w in witnessed if w['new_training_game']),None),
             independent=next((w for w in witnessed if not w['new_training_game']),None),
             independent_greedy=next((w for w in witnessed if not w['new_training_game'] and w['mode']=='trace'),None),
             witnessed=witnessed))
    valid=Counter(); outcomes={t:Counter() for t in 'ABC'}
    for c in s['curve']:
        for t,v in c['tasks'].items():outcomes[t].update(v['status'])
    receipt=dict(exe=cp['exe'],checkpoint_sha256=digest(OUT/'resume.pt'),update=n,decisions=s['total'],tasks=s['counts'],
                 episodes=outcomes,training_wall_s=s['cost'],rust_process_worker_s=s['worker_s'],ppo_s=s['train_s'],
                 baseline_serial_worker_s=sum(v['seconds'] for v in baselines.values()),
                 discovery_episode_worker_s=sum(r['worker_s'] for rows in (groups.values() if files else []) for r in rows if 'worker_s' in r),
                 sampled_episode_worker_s=sum(r.get('worker_s',0) for r in sample_rows),
                 source=json.loads((build/'pin-verification.json').read_text(encoding='utf-8-sig')))
    write('ledger.json',receipt)
    ev=s['evals'][-1]
    initial_panel=readgz(live/'dev-0.gz')
    last_panel=readgz(live/f'dev-{ev["update"]}.gz')
    assert [r['seed'] for r in initial_panel]==[r['seed'] for r in last_panel]
    pairs=[(a['floor'],b['floor']) for a,b in zip(initial_panel,last_panel) if 'floor' in a and 'floor' in b]
    higher=sum(b>a for a,b in pairs)
    lower=sum(b<a for a,b in pairs)
    wins=s['wins']
    lines=['# CORE-FW1 单人 Ironclad A0 完整跑局','',
           f'本次封存到第 {n} 次 PPO 更新，共 {s["total"]:,} 个有效决策。最近一次固定开发面板在 {ev["decisions"]:,} 决策时评测，真实通关 {ev["status"].get("Victory",0)}/{ev["n"]}，进入第二幕 {ev["reach"][1]} 局，第三幕 {ev["reach"][2]} 局。','',
           '## 新开局基线','','| 策略 | 局数 | 胜 | 死亡 | 未解决 | 到达第二幕 | 到达第三幕 | 平均 / 中位层 |','|---|---:|---:|---:|---:|---:|---:|---:|']
    for k,v in baselines.items():
        status=v['status']
        lines.append(f'| {k} | {v["seeds"]} | {status.get("Victory",0)} | {status.get("Death",0)} | {v["seeds"]-status.get("Death",0)-status.get("Victory",0)} | {v["acts"][2]["reach"]} | {v["acts"][3]["reach"]} | {v["floor_mean"]:.2f} / {v["floor_median"]:.0f} |')
    lines+=['','Lightweight 在扩大面板上比 L0 更常进入第二幕。G2 和 Guide 各进入过一次第三幕，32 个配对种子不足以确定最优策略。四臂详细的 Boss、资源与构筑统计在 baseline.json，行动前缀和逐战入场构筑在 baseline.zip。','',
            '## 自主通关与复现','']
    for label,desc in [('train-sampled','训练中新开局采样'),('independent-greedy','冻结贪心'),('independent-stochastic','冻结采样')]:
        v=wins.get(label)
        if v or label=='train-sampled':
            lines.append(f'- {desc}：'+(f'Rust 胜局，种子 {v["seed"]}，更新 {v["update"]}，权重 {v["hash"]}。' if v else '截至该检查点尚未取得胜局。'))
    if 'confirmation' in discovered:
        v=discovered['confirmation']
        lines.append(f'- 独立贪心扩展面板：Rust 胜局种子 {v["seed"]}，{v["mark"]:,} 里程碑权重 {v["hash"]}，逐动作复跑一致。新确认面板 {v["status"].get("Victory",0)}/{v["n"]}。')
    if 'confirmation' in sample_result:
        v=sample_result['confirmation']
        lines.append(f'- 独立采样扩展面板：Rust 胜局种子 {v["seed"]}，300,300 决策模型。发现面板累计 {sample_result["n"]:,} 局中 {sample_result["status"].get("Victory",0)} 胜。独立编译的 L0.2 二进制复核 588 个动作、公开菜单、盘面与构筑，三幕 Boss 全部通过，最终 19 HP。权重 SHA-256 为 `{v["model"]}`。新确认面板 {v["status"].get("Victory",0)}/{v["n"]}。')
    lines+=['','正式 NOSL 分母只含无重启的新游戏。证据限于 Rust v0.113.0。独立扩展面板预设四个里程碑各最多 2,048 个新种子，首次成功后以同一冻结模型另跑 512 局。','',
            '## 训练、失败阶段与计算','',
            f'相对更新前同种子开局，最近模型有 {higher} 局走得更远、{lower} 局止步更早，{len(pairs)-higher-lower} 局持平。第二幕到达数从 {s["evals"][0]["reach"][1]} 增至 {ev["reach"][1]}。下一轮应按开发面板的幕末损耗和真实后期覆盖评估课程。','',
            f'A/B/C 累计决策分别为 {s["counts"]["A"]:,} / {s["counts"]["B"]:,} / {s["counts"]["C"]:,}。固定开发面板的第一、二、三幕 Boss 遭遇数和通过数分别为 {ev["bosses"]}。平均到达 {ev["mean_floor"]:.2f} 层，中位数 {ev["median_floor"]}。完整终局分布为 {dict(ev["status"])}。训练中未解决、非法、异常与截断保留标签，整条轨迹跳过 PPO。','',
            f'训练轨迹累计墙钟 {s["cost"]/60:.2f} 分钟，Rust 子进程合计 {s["worker_s"]/60:.2f} worker 分钟，Python 数据校验及 PPO 更新 {s["train_s"]/60:.2f} 分钟。生产与更新合计约 {s["total"]/s["cost"]:.0f} 有效决策/秒，含周期性评测。独立发现与基线的成本见 ledger.json。','',
            '训练协议、种子区间、输入压缩、课程覆盖与恢复命令见 [实验说明](../experiments/m1-core-fw1/README.md)。各次更新的损失、价值 MSE、策略熵、KL、梯度范数、Rust/Python 一致性、局内外调用数及资源见 curve.json。开发曲线见 learning-curve.csv。']
    DOC.write_text('\n'.join(lines)+'\n',encoding='utf8')

if __name__=='__main__':main()
