"""Evaluate frozen same-budget endpoints and package the B line. Does not update parameters."""
import csv
import gzip
import json
import math
import shutil
import subprocess
import sys
import zipfile
from collections import Counter
from pathlib import Path
import numpy as np
import torch
from campaign import BRANCH,BASE
from train import HERE,WORLD,Runner,Policy,digest,job,summary,save_gz
from credit import COMBAT,read

OUT=HERE/'evidence'
FW1=HERE.parent/'m1-core-fw1/evidence'
SPEC=json.loads((HERE/'protocol.json').read_text()) if (HERE/'protocol.json').exists() else {}
torch.set_num_threads(1)

def save(name,obj):
    (OUT/name).write_text(json.dumps(obj,indent=1,allow_nan=False),encoding='utf8')

def diagnostics(cp,mode,net,runner):
    # Disjoint, fixed fresh worlds, stochastic policy. Only task A shares the
    # run critic, so this particular gradient comparison needs no practice weight.
    st=cp['state']
    since=st['total']-min((w['decisions'] for w in st['wins'].values()),default=st['total'])
    scale=1. if mode=='outside' else max(.05,1.-since/1e6)
    jobs=[job(SPEC['diagnostic_first']+i,i,mode='sample') for i in range(SPEC['diagnostic_count'])]
    jf=runner.tmp/'diagnostics.json';bf=runner.tmp/'diagnostics.bin'
    jf.write_text(json.dumps(jobs))
    raw=subprocess.check_output([runner.exe,runner.weights,jf,bf])
    rows=[json.loads(x) for x in raw.splitlines()]
    episodes=[('A',len(r['actions'])) for r in rows if r['status'] in ('Death','Victory')]
    d=read(bf,scale,episodes,mode)
    adv=torch.tensor([x[8] for x in d]);z=(adv-adv.mean())/adv.std().clamp_min(1e-6)
    v0=torch.tensor([x[6] for x in d]);target=v0+adv
    outside=torch.tensor([x[0][0]!=COMBAT for x in d],dtype=torch.bool)
    grads={k:torch.zeros_like(net.table.weight) for k in ('outside','combat')}
    err=0.
    for start in range(0,len(d),256):
        ix=slice(start,start+256)
        sub=d[ix];logits,value=net(sub)
        dist=torch.distributions.Categorical(logits=logits)
        lp=dist.log_prob(torch.tensor([x[4] for x in sub]))
        delta=lp-torch.tensor([x[5] for x in sub])
        err=max(err,delta.abs().max().item(),(value-v0[ix]).abs().max().item())
        ratio=delta.exp()
        pg=-torch.minimum(ratio*z[ix],ratio.clamp(.8,1.2)*z[ix])
        loss=pg+.5*(value-target[ix]).square()-.006*dist.entropy()
        for k,mask in [('outside',outside[ix]),('combat',~outside[ix])]:
            if mask.any():
                g,=torch.autograd.grad(loss[mask].sum()/len(d),net.table.weight,retain_graph=True)
                grads[k]+=g.detach()
    assert err<4e-5
    result=dict(scale=scale,parity=err,episodes=summary(rows),gradient_cosine=torch.nn.functional.cosine_similarity(grads['outside'].flatten(),grads['combat'].flatten(),dim=0).item())
    for k,m in [('outside',outside),('combat',~outside)]:
        a,t=adv[m],target[m]
        result[k]=dict(n=int(m.sum()),mse=a.square().mean().item(),ev=(1-a.var()/t.var()).item() if t.var()>0 else None,
                       advantage_mean=a.mean().item(),advantage_sd=a.std().item(),normalized_sd=z[m].std().item(),shared_grad=grads[k].norm().item())
    return result

def fresh(runner,arm,mode,first,n):
    path=OUT/f'fresh-{arm}-{mode}.gz'
    receipt=OUT/f'fresh-{arm}-{mode}.meta.json'
    identity=dict(weights=digest(runner.weights),engine=digest(runner.exe),first=first,n=n,mode=mode)
    if receipt.exists() and path.exists():
        saved=json.loads(receipt.read_text())
        if saved.get('identity')==identity and digest(path)==saved.get('sha'):
            with gzip.open(path) as f:return json.load(f)
    rows=[]
    for b in range(0,n,64):
        batch,_=runner.collect([job(first+i,200000000+i,mode=mode) for i in range(b,min(b+64,n))])
        rows.extend(batch)
    save_gz(path,rows)
    wins=[r for r in rows if r['status']=='Victory']
    if wins:
        r=wins[0];replay,_=runner.collect([dict(r['job'],mode='trace' if mode=='greedy' else 'trace-sample')])
        assert all(r[k]==replay[0][k] for k in ('seed','actions','status','end'))
        proof=OUT/f'fresh-{arm}-{mode}-win.gz'
        save_gz(proof,dict(weights=digest(runner.weights),replay=replay[0]))
        subprocess.run([sys.executable,'-B',HERE.parent/'m1-core-fw1/replay.py',proof,OUT/f'fresh-{arm}-{mode}-replay.json'],check=True)
    save(receipt.name,dict(identity=identity,sha=digest(path)))
    return rows

def paired(a,b):
    assert [r['seed'] for r in a]==[r['seed'] for r in b]
    def vals(r):return [r['status']=='Victory',r.get('act',0)>=2,r.get('act',0)>=3,r.get('floor',float('nan'))]
    d=np.asarray([vals(r) for r in b],float)-np.asarray([vals(r) for r in a],float)
    rng=np.random.default_rng(39041);sims=[]
    for _ in range(20):sims.append(np.nanmean(d[rng.integers(len(d),size=(200,len(d)))],axis=1))
    lo,hi=np.quantile(np.concatenate(sims),[.025,.975],axis=0)
    return {k:[float(mu),float(l),float(h)] for k,mu,l,h in zip(('win','act2','act3','floor'),np.nanmean(d,axis=0),lo,hi)}

def main():
    OUT.mkdir(exist_ok=True)
    available=[t for t in SPEC['targets'] if (BRANCH/f'decisions-{t}.pt').exists()]
    assert available
    records=[];final={};fresh_rows={}
    common=max(t for t in available if t<=SPEC['strict_last'])
    long_target=max(available)
    for target in available:
        for arm in ('A','B'):
            name=SPEC['baseline_files'][str(target)]
            source=(FW1/('resume.pt' if name=='latest.pt' else name)) if arm=='A' else BRANCH/f'decisions-{target}.pt'
            if arm=='A':assert digest(source)==SPEC['baseline_hashes'][str(target)]
            cp=torch.load(source,map_location='cpu',weights_only=False);s=cp['state']
            assert s['total']==target
            net=Policy();net.load_state_dict(cp['model'])
            runner=Runner(WORLD/'fw1-build/target/release/fw1.exe',WORLD/'fw2-work'/f'eval-{arm}',3)
            net.export(runner.weights)
            ev=next((e for e in reversed(s['evals']) if e['decisions']==target),None)
            if ev is None:
                assert arm=='A' and target==SPEC['strict_last']
                devrows,_=runner.collect([job(SPEC['dev_first']+i,i,mode='greedy') for i in range(SPEC['dev_count'])])
                ev=dict(decisions=target,update=s['update'],weights=digest(runner.weights),**summary(devrows))
                save_gz(OUT/'dev-A-before-decay.gz',devrows)
            assert ev['weights']==digest(runner.weights)
            course=Counter()
            for c in s['curve']:
                if c['update']>SPEC['origin_update']:course.update(c['tasks']['B']['status'])
            rec=dict(target=target,additional=target-SPEC['origin_total'],arm=arm,source=source.name,sha=digest(source),update=s['update'],wall_s=s['cost']-SPEC['origin_cost'],dev=ev,restarts=dict(course),diag=diagnostics(cp,'outside' if arm=='B' else 'atomic',net,runner))
            records.append(rec)
            rec['comparison_type']='strict_fixed_reward' if target<=SPEC['strict_last'] else 'exploratory_different_rewards'
            if target==common:
                final[arm]=rec
                for mode,first,n in [('greedy',SPEC['confirmation_first'],SPEC['confirmation_n']),('stochastic',SPEC['stochastic_confirmation_first'],SPEC['stochastic_confirmation_n'])]:
                    fresh_rows[arm,mode]=fresh(runner,arm,mode,first,n)
                if arm=='B':shutil.copyfile(source,OUT/source.name)
            elif target==long_target and long_target>common:
                for mode,first,n in [('greedy',SPEC['exploratory_greedy_first'],SPEC['confirmation_n']),('stochastic',SPEC['exploratory_sample_first'],SPEC['stochastic_confirmation_n'])]:
                    fresh_rows['late-'+arm,mode]=fresh(runner,'late-'+arm,mode,first,n)
    confirm={};diff={}
    for mode in ('greedy','stochastic'):
        diff[mode]=paired(fresh_rows['A',mode],fresh_rows['B',mode])
        confirm[mode]={arm:summary(fresh_rows[arm,mode]) for arm in ('A','B')}
    save('comparison.json',records);save('confirmation.json',dict(panels=confirm,paired_B_minus_A=diff))
    for p in [*BRANCH.glob('*.pt'),*BRANCH.glob('first-*'),*BRANCH.glob('curve.json'),*BRANCH.glob('training.log')]:
        shutil.copyfile(p,OUT/p.name)
    with zipfile.ZipFile(OUT/'panels-visits.zip','w') as z:
        for p in sorted(BRANCH.glob('*.gz')):z.write(p,p.name)
    # Conservative provisional selection: require evidence on fresh worlds in both modes.
    b_supported=(all(diff[m]['act3'][1]>0 for m in diff) and all(diff[m]['win'][0]>=0 for m in diff)) or (all(diff[m]['win'][1]>0 for m in diff) and all(confirm[m]['B']['status'].get('Victory',0)>=3 for m in diff))
    arm='B' if b_supported else 'A'
    selected=final[arm]
    late_confirm={}
    if long_target>common:
        late_rec=next(r for r in records if r['target']==long_target and r['arm']=='B')
        source=(OUT if arm=='B' else FW1)/selected['source']
        c=torch.load(source,weights_only=False)
        net=Policy();net.load_state_dict(c['model'])
        runner=Runner(WORLD/'fw1-build/target/release/fw1.exe',WORLD/'fw2-work/reference',3)
        net.export(runner.weights)
        better=[]
        for mode,first,n in [('greedy',SPEC['exploratory_greedy_first'],SPEC['confirmation_n']),('stochastic',SPEC['exploratory_sample_first'],SPEC['stochastic_confirmation_n'])]:
            ref=fresh(runner,'strict-reference-'+arm,mode,first,n)
            aa,bb=fresh_rows['late-A',mode],fresh_rows['late-B',mode]
            shift=paired(ref,bb)
            late_confirm[mode]=dict(A=summary(aa),B=summary(bb),strict_reference=summary(ref),reference_arm=arm,
                                    paired_B_minus_A=paired(aa,bb),paired_B_minus_reference=shift)
            late_confirm[mode]['truncated_phases']={k:dict(Counter(r['end']['phase'] for r in runs if r['status']=='Truncated')) for k,runs in [('A',aa),('B',bb)]}
            better.append((shift['act3'][1]>0 and shift['win'][0]>=0) or shift['win'][1]>0)
        if all(better):selected=late_rec;arm='B'
        save('exploratory.json',late_confirm)
    # Ability selection only. This panel stays separate from the GAE comparison.
    # The early candidate is defined by first independently verified greedy win.
    early_path=BRANCH/'first-independent-greedy.pt'
    ability={}
    if early_path.exists():
        preferred=(BRANCH if arm=='B' else FW1)/selected['source']
        candidates={'reference':preferred,'early-B':early_path}
        strict_b_path=BRANCH/final['B']['source']
        if digest(preferred)!=final['B']['sha']:candidates['strict-B']=strict_b_path
        end_path=BRANCH/'latest.pt'
        end_state=torch.load(end_path,weights_only=False)['state']
        if end_state['total']>long_target:candidates['last-B']=end_path
        result={}
        for label,path in candidates.items():
            cp=torch.load(path,weights_only=False)
            net=Policy();net.load_state_dict(cp['model'])
            runner=Runner(WORLD/'fw1-build/target/release/fw1.exe',WORLD/'fw2-work'/('ability-'+label),3)
            net.export(runner.weights)
            for mode,first,n in [('greedy',76000000,1024),('stochastic',77000000,512)]:
                result[label,mode]=fresh(runner,'ability-'+label,mode,first,n)
        ability['reference']=dict(arm=arm,total=selected['target'],sha=selected['sha'])
        incumbent='reference'
        for mode in ('greedy','stochastic'):
            ability[mode]={key:summary(result[key,mode]) for key in candidates}
        for challenger in ('strict-B','early-B','last-B'):
            if challenger not in candidates:continue
            effects={m:paired(result[incumbent,m],result[challenger,m]) for m in ('greedy','stochastic')}
            ability['test-'+challenger]=dict(reference=incumbent,effects=effects)
            if all((d['act3'][1]>0 and d['win'][0]>=0) or d['win'][1]>0 for d in effects.values()):
                incumbent=challenger
        ability['selected']=incumbent
        if incumbent!='reference':
            chosen=candidates[incumbent]
            cp=torch.load(chosen,weights_only=False);s=cp['state'];arm='B'
            selected=dict(target=s['total'],source=chosen.name,sha=digest(chosen),additional=s['total']-SPEC['origin_total'],wall_s=s['cost']-SPEC['origin_cost'])
        save('ability-selection.json',ability)
    recommendation=dict(arm=arm,budget=selected['target'],file=selected['source'],sha=selected['sha'],throughput=selected['additional']/selected['wall_s'],fixed_progress_scale=1.,practice_weight=.4)
    save('recommendation.json',recommendation)
    chosen_path=(BRANCH if arm=='B' else FW1)/selected['source']
    cp=torch.load(chosen_path,weights_only=False)
    net=Policy();net.load_state_dict(cp['model'])
    check_runner=Runner(WORLD/'fw1-build/target/release/fw1.exe',WORLD/'fw2-work/final-confirmation',3)
    net.export(check_runner.weights)
    locked={}
    for mode,first in [('greedy',78000000),('stochastic',79000000)]:
        locked[mode]=summary(fresh(check_runner,'locked-winner',mode,first,512))
    save('locked-candidate.json',dict(recommendation=recommendation,confirmation=locked))
    ending=torch.load(BRANCH/'latest.pt',weights_only=False)['state']
    baseline=torch.load(FW1/'resume.pt',weights_only=False)['state']
    fork=torch.load(FW1/SPEC['origin'],weights_only=False)['state']
    with (OUT/'learning-curve.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['arm','update','total','additional','progress_scale_last_update','practice_loss_weight','fixed_reward_comparison','n','wins','act2','act3','mean_floor'])
        for key,s in [('A',baseline),('B',ending)]:
            for e in s['evals']:
                if e['update']<SPEC['origin_update']:continue
                scale=1.
                if key=='A' and e['update']>=SPEC['first_decayed_update']:
                    previous=s['curve'][e['update']-2]['total']
                    scale=max(.05,1.-(previous-SPEC['strict_last'])/1e6)
                writer.writerow([key,e['update'],e['decisions'],e['decisions']-SPEC['origin_total'],scale,.4*scale,
                                 e['decisions']<=common,e['n'],e['status'].get('Victory',0),e['reach'][1],e['reach'][2],e['mean_floor']])
    ledger=dict(fork=SPEC['origin_total'],comparison_end=common,B_final=ending['total'],
                B_additional=ending['total']-SPEC['origin_total'],B_wall_s=ending['cost']-SPEC['origin_cost'],
                boundary_batches=ending.get('budget_boundaries',[]),B_final_evaluation=ending['evals'][-1],
                B_training_s=ending['train_s']-fork['train_s'],B_worker_s=ending['worker_s']-fork['worker_s'],
                A_training_s=baseline['train_s']-fork['train_s'],A_worker_s=baseline['worker_s']-fork['worker_s'],
                A_wall_s=baseline['cost']-fork['cost'])
    save('ledger.json',ledger)
    text=['# CORE-FW2 双时间尺度 GAE 对照','',f'共同起点为 update {SPEC["origin_update"]}、{SPEC["origin_total"]:,} 个有效决策。A 复用 FW1 的历史训练，B 从同一模型、Adam、策略 RNG 及课程池开始，每轮使用本臂的新经验。B 保留战斗和专项 GAE，仅将局外递推改为按局外决策间隔汇总奖励，γ=1、λ=0.97。','',
          '| 新增有效决策 | 臂 | 墙钟分钟 | 开发胜/96 | 二幕/三幕 | Boss 通过/遭遇（各幕） | 平均层 | 重启胜/尝试 |','|---:|:---:|---:|---:|---:|---|---:|---:|']
    for rec in records:
        e=rec['dev'];r=rec['restarts']
        scope='严格' if rec['target']<=SPEC['strict_last'] else '探索'
        bosses='、'.join(f'{passed}/{seen}' for seen,passed in e['bosses'])
        text.append(f'| {rec["additional"]:,} | {rec["arm"]}（{scope}） | {rec["wall_s"]/60:.2f} | {e["status"].get("Victory",0)} | {e["reach"][1]}/{e["reach"][2]} | {bosses} | {e["mean_floor"]:.2f} | {r.get("Victory",0)}/{sum(r.values())} |')
    text+=['','## 严格固定奖励区间的新种子确认','','| 策略 | 臂 | 完整胜局 | 到达二幕 | 到达三幕 | 平均楼层 |','|---|---|---:|---:|---:|---:|']
    for mode,panel in confirm.items():
        for k,e in panel.items():text.append(f'| {mode} | {k} | {e["status"].get("Victory",0)}/{e["n"]} | {e["reach"][1]} | {e["reach"][2]} | {e["mean_floor"]:.2f} |')
    text+=['','| 新种子配对差 B−A（95% bootstrap 区间） | 通关率（百分点） | 二幕（百分点） | 三幕（百分点） | 平均层 |','|---|---:|---:|---:|---:|']
    for mode,delta in diff.items():
        cells=[]
        for key in ('win','act2','act3','floor'):
            estimate,lo,hi=(v*(1 if key=='floor' else 100) for v in delta[key])
            cells.append(f'{estimate:+.2f} [{lo:+.2f}, {hi:+.2f}]')
        text.append('| '+mode+' | '+' | '.join(cells)+' |')
    text+=['','两臂在相同新种子上配对，候选在打开确认面板前固定为严格区间的最后一个共同保存点。confirmation.json 保存配对差及按整局重采样的区间；低事件数和单条训练轨迹限制算法归因。重启课程从各自滚动供体池抽样，其胜率包含课程分布的变化。','',
           '| 臂 | 区域 | Value MSE | Explained variance | 原始优势 SD | 共享 embedding 梯度范数 |','|---|---|---:|---:|---:|---:|']
    for k,rec in final.items():
        for side in ('combat','outside'):
            d=rec['diag'][side];text.append(f'| {k} | {side} | {d["mse"]:.6f} | {d["ev"]:.3f} | {d["advantage_sd"]:.4f} | {d["shared_grad"]:.5f} |')
    text+=['','诊断使用另 48 个固定新开局，按各自模型采样，保持行为参数冻结，分区域对完整 PPO 损失求共享层梯度。价值目标使用各自的 GAE；MSE 与解释方差受目标方差影响。详细的分臂 reward scale、局外优势均值、标准化 SD 和梯度余弦见 comparison.json。','',
           f'建议夜间以臂 {arm} 在累计 {recommendation["budget"]:,} 决策处的检查点继续，固定奖励 scale=1、专项权重 0.4，维持 A/B/C 课程 50/30/20。建议依据是两种确认策略对完整胜率及第三幕覆盖的共同证据；证据不足时延续原子基线。实测约 {recommendation["throughput"]:.0f} 有效决策/秒。夜间命令见实验 README，尚待授权启动。']
    text.append('FW2 在 update 198 确认尚无首胜，所有先前更新使用全额权重。保留模型、Adam、RNG、课程池和账本后，锁定进度 scale=1，前置 Boss +0.05、每层 +0.002、专项损失权重 0.4。FW1 最后一个已保存的首胜前模型为 update 822、3,392,658 决策。产生首胜的 update 823 仍使用原权重，首次衰减在 update 824。FW1 最后更新使用 scale=0.05、前置 Boss 0.0025、每层 0.0001、专项权重 0.02。墙钟包括各臂自己的训练与定期评测，未校正两个时段不同的后台负载。')
    if late_confirm:
        text+=['','## 后期探索性能力比较','','| 策略 | 候选 | 胜局 | 到达二幕 | 到达三幕 | 平均楼层 |','|---|---|---:|---:|---:|---:|']
        for mode,z in late_confirm.items():
            for k in ('A','B','strict_reference'):
                e=z[k];text.append(f'| {mode} | {k} | {e["status"].get("Victory",0)}/{e["n"]} | {e["reach"][1]} | {e["reach"][2]} | {e["mean_floor"]:.2f} |')
        text.append('后期 A 按首胜衰减，B 始终使用全额奖励。这组新种子还评测了严格区间的推荐模型。后期对比用于选择绝对能力更强的续训起点，无法区分 GAE 与衰减各自的因果效应。')
        text.append(f'贪心面板的 2,500 步截断停留阶段为 A {late_confirm["greedy"]["truncated_phases"]["A"]}、B {late_confirm["greedy"]["truncated_phases"]["B"]}。这些跑局分别登记为截断，保留在正式尝试分母中。')
    if ability:
        text+=['','## 夜间起点的额外能力确认','','| 策略 | 候选 | 通关 | 二幕 | 三幕 | 平均层 |','|---|---|---:|---:|---:|---:|']
        for mode in ('greedy','stochastic'):
            for key in ability[mode]:
                e=ability[mode][key];text.append(f'| {mode} | {key} | {e["status"].get("Victory",0)}/{e["n"]} | {e["reach"][1]} | {e["reach"][2]} | {e["mean_floor"]:.2f} |')
        text.append('额外能力面板依次检验严格终点 B（若与参考不同）、B 首次取得独立贪心胜利的模型，以及小时预算结束的 B（若超过最后配对点）。严格 B 的补充复核是在主确认结果出现通关与阶段覆盖排序分歧后决定，使用此前未打开的独立种子。这个选择过程不计入算法消融。')
    text+=['','## 锁定夜间候选后的独立确认','','候选固定后在 78/79 百万段各运行 512 个新游戏。该面板不再用于重新选择模型。']
    for mode,e in locked.items():
        text.append(f'- {mode}：通关 {e["status"].get("Victory",0)}/512，进入第二幕 {e["reach"][1]}，进入第三幕 {e["reach"][2]}，平均 {e["mean_floor"]:.2f} 层。')
    text.append(f'\nB 主轨迹预算结束时累计 {ending["total"]:,} 个有效决策，分叉后墙钟 {ledger["B_wall_s"]/60:.2f} 分钟。超过配对点的经验单独计入 B 续训存档，严格配对结论使用 {common:,} 决策检查点。')
    (HERE.parents[1]/'docs/m1-core-fw2-gae.md').write_text('\n'.join(text)+'\n',encoding='utf8')
    status=HERE.parents[1]/'docs/m1-core-v2.0.md'
    with status.open('a',encoding='utf8') as f:f.write('\nFW2 已封存共同起点的局外 GAE 对照，精确决策预算、确认结果及推荐续训检查点见 [FW2 报告](m1-core-fw2-gae.md)。\n')
    print(json.dumps(recommendation),flush=True)
if __name__=='__main__':main()
