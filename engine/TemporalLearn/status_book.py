"""Render the interim snapshot and final results from auditable stage ledgers."""
from datetime import datetime
from pathlib import Path
from statistics import mean,median
import argparse

from study_paths import BASE, INIT, OUT, RAW, REPO, ROOMS, STEPS, read, sha


def available(path, fallback=None):
    return read(path) if path.is_file() else fallback


def values():
    f={}
    for p in sorted((OUT/"prediction").glob("*.json")):
        f[p.stem]=read(p)
    return f


def signed(v):
    return f"{v:+.3f}"


def ci(x):
    return f"{x['mean']:+.3f} [{x['ci95'][0]:+.3f}, {x['ci95'][1]:+.3f}]"


def point(d):
    return d["value"]


def curve_tab(pred,subset="new"):
    lines=["| 权重 | 绝对 RMSE / MAE / 偏差 HP | 组均值 RMSE | 中心化 RMSE | 六对差 RMSE / MAE | 近分差 RMSE / MAE | 非零差符号一致 | 真差为零 | 预测首选原生 HP |",
           "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for name in ("old","JB",*(f"{s:05}" for s in STEPS)):
        if name not in pred: continue
        x=pred[name]["outcomes"][subset]["all"];m=x["absolute"];g=x["group"];a=x["all_pairs"];n=x["nearest_old"]
        ap=" / ".join(f"{point(m[k]):.2f}" for k in ("rmse","mae","bias"))
        lines.append(f"| {name} | {ap} | {point(g['group_mean_RMSE']):.2f} | {point(g['centered_RMSE']):.2f} | "
                     f"{point(a['delta_rmse']):.2f} / {point(a['delta_mae']):.2f} | "
                     f"{point(n['delta_rmse']):.2f} / {point(n['delta_mae']):.2f} | "
                     f"{point(a['sign']):.1%} | {point(a['ties']):.1%} | {point(g['chosen_native_HP']):.2f} |")
    return lines


def nearest_by_room(pred,step):
    for room in ROOMS:
        get=lambda arm: pred[arm]["outcomes"]["new"][room]["nearest_old"]
        old,jb,model=(get(arm) for arm in ("old","JB",f"{step:05}"))
        m=model["delta_rmse"];interval=m["ci95"]
        yield f"| {room} | {point(old['delta_rmse']):.2f} | {point(jb['delta_rmse']):.2f} | " \
              f"{point(m):.2f} [{interval[0]:.2f}, {interval[1]:.2f}] | {point(model['sign']):.1%} |"


def combat_tab(screens):
    lines=["| 步 | 相对旧 C Hard 减损〔95%〕 | 相对 J-B Hard 减损〔95%〕 | 相对 J-B 救回 / 新增死亡 | 相对 J-B 普通减损 | Hard / 普通场每秒 |",
           "| ---: | ---: | ---: | ---: | ---: | ---: |"]
    for s,r in sorted(screens.items(),key=lambda x:int(x[0])):
        old=r["Hard"]["compared"]["old"]["Hard"];jb=r["Hard"]["compared"]["JB"]["Hard"]
        n=r["Natural"]["compared"]["JB"]["Ordinary"];o=jb["outcome"]
        lines.append(f"| {int(s):,} | {ci(old)} | {ci(jb)} | {o['rescued']} / {o['new_deaths']} | "
            f"{n['mean']:+.3f} | {r['Hard']['battles_per_second']:.2f} / {r['Natural']['battles_per_second']:.2f} |")
    return lines


def train_tab(curve):
    lines=["| 采样训练段 | G 均值 MSE | G 中心化 MSE | G 六对差 MSE | G 绝对 MSE | N 绝对 MSE | 梯度范数 | 残差标准差 HP |",
           "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for start,stop in ((1,4096),(4097,8192),(8193,16384),(16385,24576),(24577,32768)):
        rows=[x for x in curve if start<=x["step"]<=stop]
        if not rows:continue
        m=[mean(x[k] for x in rows) for k in ("G_mean_mse","G_centered_mse","G_pair_mse","G_mse","N_mse","graduate_norm","delta_sd")]
        lines.append(f"| {start:,}–{rows[-1]['step']:,} | "+" | ".join(f"{x:.2f}" for x in m)+" |")
    return lines


def chosen_text(s):
    if not s:return "当前没有完整实战筛选。"
    return f"当前检查点为 **{s['step']:,} 步**，"+("通过预冻结开发晋级条件。" if s["qualified"] else "作为描述性最佳点保存，未通过预冻结开发晋级条件。")


def build_interim():
    progress=available(OUT/"training-end.json") or available(OUT/"training-live.json",{})
    screen=available(OUT/"battle-screen.json",{"points":{}})
    pred=values()
    at=datetime.now().astimezone()
    start=datetime.fromisoformat(read(OUT/"budget.json")["start"])
    lines=["# REP-12-TEMP-2B 训练与实战进度快照","",
           f"北京时间 {at:%m-%d %H:%M:%S}，距任务启动 {(at-start).total_seconds()/60:.1f} 分钟。"
           f"累计 **{progress.get('step',0):,}** 个正式更新。"+chosen_text(screen.get("current_best")),"",
           "## 训练学习曲线","",*train_tab(progress.get("curve",[])),"",
           "## 独立同根开发预测","",*curve_tab(pred),"",
           "## 已落盘实战筛选","",*combat_tab(screen.get("points",{})),"",
           "正减损表示实际保留更多终局 HP。置信区间按来源世界聚类。单次原生配对差值是含随机性的 MC 标签。"]
    full=available(OUT/"battle-full.json",{}).get("panels",{})
    if full:
        lines.extend(["","## 已落盘完整开发面板","",*full_tab(full)])
    p=OUT/"interim-40min.md";p.write_bytes(("\n".join(lines)+"\n").encode())
    print(p)
    return p


def plot(pred,screen,train):
    from PIL import Image,ImageDraw,ImageFont
    import os
    import numpy as np
    colors=("#127881","#9b4a13","#62459b","#687888")
    img=Image.new("RGB",(1260,1050),"#f7f9fa")
    d=ImageDraw.Draw(img)
    fontdir=Path(os.environ["WINDIR"])/"Fonts"
    title=ImageFont.truetype(str(fontdir/"segoeuib.ttf"),33)
    label=ImageFont.truetype(str(fontdir/"segoeui.ttf"),20)
    small=ImageFont.truetype(str(fontdir/"segoeui.ttf"),16)
    d.text((64,30),"REP-12-TEMP-2B  |  T0 v2 learning curves",font=title,fill="#143340")

    def panel(top,caption,series,zero=False):
        left,right=113,1191
        bottom=top+213
        samples=[y for _,pairs,_,_ in series for _,y in pairs]
        samples += [v for _,_,_,ci in series for bounds in ci for v in bounds]
        if zero:samples.append(0.)
        lo,hi=min(samples),max(samples)
        pad=max((hi-lo)*.05,.03)
        lo-=pad;hi+=pad
        def xy(x,y):return left+x/32768*(right-left), bottom-(y-lo)/(hi-lo)*(bottom-top)
        d.text((left,top-37),caption,font=label,fill="#143340")
        for idx in range(5):
            y=lo+(hi-lo)*idx/4
            _, yy=xy(0,y)
            d.line((left,yy,right,yy),fill="#d8e1e5")
            d.text((left-13,yy),f"{y:.2f}",font=small,fill="#435b63",anchor="rm")
        for x in (0,4096,8192,16384,24576,32768):
            xx,_=xy(x,lo)
            d.text((xx,bottom+13),f"{x:,}",font=small,fill="#435b63",anchor="mt")
        if zero:
            _,yy=xy(0,0)
            d.line((left,yy,right,yy),fill="#71848d",width=2)
        for j,(name,pairs,color,ci) in enumerate(series):
            points=[xy(x,y) for x,y in pairs]
            if len(points)>1:d.line(points,fill=color,width=3)
            if len(points)<30:
                for x,y in points:d.ellipse((x-4,y-4,x+4,y+4),fill=color)
            for (x,_),(lower,upper) in zip(pairs,ci):
                xx,ya=xy(x,lower);_,yb=xy(x,upper)
                d.line((xx,ya,xx,yb),fill=color,width=2)
                d.line((xx-4,ya,xx+4,ya),fill=color,width=2)
                d.line((xx-4,yb,xx+4,yb),fill=color,width=2)
            x=left+j*267
            d.line((x,bottom+48,x+30,bottom+48),fill=color,width=4)
            d.text((x+39,bottom+48),name,font=small,fill="#314952",anchor="lm")

    c=train["curve"];smooth=16
    lines=[]
    for i,(k,label_) in enumerate((("G_mse","G absolute"),("G_centered_mse","G centered"),("N_mse","N absolute"))):
        sm=np.convolve([x[k] for x in c],np.ones(smooth)/smooth,mode="valid") if len(c)>=smooth else [x[k] for x in c]
        lines.append((label_,list(zip([x["step"] for x in c[-len(sm):]],sm)),colors[i],[]))
    panel(125,"Train MSE  (HP squared, moving mean over recorded updates)",lines)
    t=[s for s in STEPS if f"{s:05}" in pred]
    lines=[]
    for i,(label_,k) in enumerate((("Six within-root pairs","all_pairs"),("Closest old score pair","nearest_old"))):
        lines.append((label_,[(s,point(pred[f"{s:05}"]["outcomes"]["new"]["all"][k]["delta_rmse"])) for s in t],colors[i],[]))
    for i,a in enumerate(("old","JB")):
        val=point(pred[a]["outcomes"]["new"]["all"]["nearest_old"]["delta_rmse"])
        lines.append((a+" nearest",[(0,val),(32768,val)],colors[i+2],[]))
    panel(451,"Independent same-root validation  (HP gap RMSE)",lines)
    lines=[]
    st=sorted(int(s) for s in screen)
    for i,a in enumerate(("old","JB")):
        rows=[screen[str(s)]["Hard"]["compared"][a]["Hard"] for s in st]
        lines.append((a+" reference",[(s,r["mean"]) for s,r in zip(st,rows)],colors[i],[r["ci95"] for r in rows]))
    panel(776,"Full-route screen on Hard  (HP gain, world-cluster 95% interval)",lines,True)
    p=OUT/"learning-curves.png"
    img.save(p)
    return p


def full_tab(full):
    lines=["| 面板 | 试验场 | 实际平均净战损〔T0 v2 / 旧 C / J-B〕 | T0 v2 胜率 | 死亡 | 耗药/场 | 对旧 C 减损〔95%〕 | 对 J-B 减损〔95%〕 | 救回 / 新增死亡〔旧 C；J-B〕 | 搜索转移/场 |",
           "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for panel,groups in (("Hard",("Elite","Boss","Hard")),("Natural",("Ordinary","Natural"))):
        if panel not in full:continue
        data=full[panel]["compared"]
        for col in groups:
            j=data["JB"][col];o=j["outcome"];old=data["old"][col];oo=old["outcome"]
            losses=" / ".join(f"{j['loss']+delta:.2f}" for delta in (0,old["mean"],j["mean"]))
            lines.append(f"| {col} | {j['n']} | {losses} | {j['win']:.1%} | {o['deaths']} | "
                         f"{j['potion']:.3f} | {ci(old)} | {ci(j)} | {oo['rescued']} / {oo['new_deaths']}；"
                         f"{o['rescued']} / {o['new_deaths']} | {j['transitions']:.1f} |")
    return lines


def encounter_tab(full):
    lines=["| 面板 | 遭遇 | 场数 | 实际净战损 | 对旧 C 减损 | 对 J-B 减损〔95%〕 | 对 J-B 救回 / 新增死亡 |",
           "| --- | --- | ---: | ---: | ---: | ---: | ---: |"]
    panels={"Hard", "Natural", "Elite", "Boss", "Ordinary"}
    for panel, run in full.items():
        data=run["compared"]
        for name in sorted(data["JB"].keys()-panels):
            j=data["JB"][name]; o=j["outcome"]
            lines.append(f"| {panel} | {name} | {j['n']} | {j['loss']:.2f} | {signed(data['old'][name]['mean'])} | "
                         f"{ci(j)} | {o['rescued']} / {o['new_deaths']} |")
    return lines


def case_notes(cases):
    contexts={
        "VANTOM_BOSS": (7,33,"后段用玩家 HP 换取压低敌方血线，终局与 J-B 相同。"),
        "WATERFALL_GIANT_BOSS": (5,20,"公开蒸汽为 29，两个首选都留在正常血条，保留的玩家 HP 相差 10。"),
        "TERROR_EEL_ELITE": (2,4,"公开尖叫阈值 75 HP。旧 C 的首选越过阈值，新模型的首选保留能力。"),
        "SKULKING_COLONY_ELITE": (1,0,"公开血量 80、限伤 20，按原生限额至少需要四个伤害预算窗口。三个首选都用满首个窗口。"),
        "PHROG_PARASITE_ELITE": (4,13,"存活虫群均公开眩晕。T0 v2 保留旧 C 首选，下一 C 的玩家 HP 低于 J-B。"),
    }
    for case in cases:
        turn, step, note=contexts[case["enc"]]
        row=next(r for r in case["menus"] if (r["turn"],r["step"])==(turn,step))
        sample=[]
        for name in ("O96","J-B-2048-O96","T0 v2"):
            state=row["choices"][name]
            sample.append(f"{state['outcome_hp']} / {sum(e['hp'] for e in state['enemies'])}")
        yield (f"- {case['test']}第 {turn} 回合，旧 C、J-B、T0 v2 各自首选的下一 C"
               f"（玩家 HP / 敌方总 HP）依次为 {'、'.join(sample)}。{note}")


def render():
    dev=read(OUT/"device.json")
    cache=read(OUT/"cache-index.json")
    val=read(OUT/"new-dev-native-audit.json")
    training=read(OUT/"training-end.json")
    cover=training["coverage"]
    pred=values()
    screen=read(OUT/"battle-screen.json")["points"]
    chosen=read(OUT/"selection.json")
    full=read(OUT/"battle-full.json")["panels"]
    review=read(OUT/"mechanism-review.json")
    recovery=read(OUT/"recovery.json")
    checkpoint=read(OUT/"points"/f"{chosen['step']:05}.json")
    p=plot(pred,screen,training)
    worker=sorted((OUT/"jobs").glob("train_value-*.json"))
    job=next(read(x) for x in reversed(worker) if read(x)["exit"]==0)
    peak=max((g.get("used_mb",0) for s in job["samples"] for g in s.get("gpus") or []),default=0)
    gpu=[g["utilization_pct"] for s in job["samples"] for g in s.get("gpus") or [] if g.get("utilization_pct") is not None]
    cpu=[]
    for a,b in zip(job["samples"],job["samples"][1:]):
        idle=b["system_cpu"][0]-a["system_cpu"][0]
        total=b["system_cpu"][1]-a["system_cpu"][1]
        if total>0:cpu.append(100*(1-idle/total))
    tested=dev["tested"];t0=datetime.fromisoformat(read(OUT/"budget.json")["start"])
    text=[
      "# REP-12-TEMP-2B · T0 v2 大规模同根价值学习","",
      f"从冻结工程初始权重完成了 **{training['step']:,} 步**。"+chosen_text(chosen)+
      f" 选定部署权重 SHA-256 为 `{checkpoint['deployment']['sha256']}`。基点 `{BASE}`。"
      f"截至结果打包，共耗时 {(datetime.now().astimezone()-t0).total_seconds()/60:.1f} 分钟。","",
      "## 数据、缓存和设备","",
      "生产目录计 17,610 份自然记录。65,536 个同根组中 65,345 个进入训练，191 个原 Elite 留出继续隔离。"
      "自然部署 C 在 G 中引用原轨迹，65,345 个同样的自然起点已从 N 去重。分支后续的真实 MC 保留其实际来源世界及训练 split。","",
      "| 房间与池 | 单位数量 | C 数量 | 世界数 | 标签均值 / 标准差 HP | 独立 C 覆盖 | C 实际呈现 | 实际重复单位 |",
      "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for tag,stats in dev["stats"]["pools"].items():
        use=cover[tag]
        text.append(f"| {ROOMS[int(tag[0])]}/{tag[-1]} | {stats['units']:,} | {stats['C']:,} | {stats['worlds']:,} | "
                    f"{stats['label_mean']:.2f} / {stats['label_std']:.2f} | "
                    f"{use['unique_C']:,}（{use['covered_fraction']:.1%}） | {use['total_C']:,} | {use['repeats']:,} |")
    text.extend(["",
      f"缓存构建 {cache['wall']:.1f} 秒，落盘 {cache['bytes']/1e9:.3f} GB，合并常驻 {dev['stats']['cache_memory_bytes']/1e9:.3f} GB。"
      f"{dev['cache_acceptance']['exact_C']} 个抽查 C 与实时公共编码逐位一致。"
      f"CPU/GPU 完整更新为 {tested['CPU']['updates_per_second']:.2f} / {tested['GPU']['updates_per_second']:.2f} 步/秒。"
      f"正式更新墙钟 {training['elapsed']:.1f} 秒，合计平均 {training['step']/training['elapsed']:.2f} 步/秒。"
      f"Windows Job 内存峰值 {job['peak_mb']/1024:.2f} GiB，整机 NVIDIA 采样显存峰值 {peak:.0f} MiB，"
      f"利用率中位数 {median(gpu) if gpu else 0:.0f}%，整机 CPU 采样中位数 {median(cpu) if cpu else 0:.0f}%。"
      "采样包含同时运行的开发评测。使用 FP32，AMP 与 TF32 关闭。","",
      f"新增独立同根验证 {val['groups']:,} 组、{val['all_worlds']} 个不同来源世界。"
      f"Elite/Boss 分别为 {val['room_groups'].get('Elite',0)} / {val['room_groups'].get('Boss',0)} 组。"
      f"重新核对了 {val['proof_hashes_rebuilt']:,} 条分支完整动作及 C 流哈希。未用新开发验证更新权重。","",
      "## 优化与验证曲线","",
      "λ=1 的普通 MSE 等价、λ=3 的六对数值及梯度、组误差平移不变性以及 HP 标签梯度方向均通过。"
      f"恢复后的前两批索引完全一致，暂存单步重演参数最大差 {recovery['max_single_update_parameter_diff']:.2e}。"
      "表内训练损失为每 32 步记录一次的实际 minibatch 指标，在所示步段取均值。","",
      *train_tab(training["curve"]), "",
      "新增开发验证的点估计如下。按遭遇、类别、旧分差分层的数据与 1,000 次来源世界聚类区间在预测账本。"
      "近分列使用原部署与旧分最接近的备选。偏差为预测终局 HP 减真实终局 HP。真差为零的预测幅度另存于账本。"
      "真实首选 HP 是模型选中候选在该原世界的一次结算。","",
      *curve_tab(pred),"",
      "选定点的近分候选差值按房间列示。","",
      "| 房间 | 旧 C RMSE | J-B RMSE | T0 v2 RMSE〔95%〕 | T0 v2 非零符号一致 |",
      "| --- | ---: | ---: | ---: | ---: |",
      *nearest_by_room(pred,chosen["step"]),"",
      "原有 191 个 Elite 留出组的独立曲线如下。","",
      *curve_tab(pred,"legacy"),"",
      "![训练、验证与实战学习曲线](../experiments/m1-rep-12-temp-2b/first/learning-curves.png)","",
      "## 开发实战与选模","",
      "相同固定入口按来源世界聚类计算 95% 区间。Hard 精英／Boss 等权。普通护栏相对 J-B 的门槛为 −0.25 HP。"
      "此表保留所有完成的实战检查点。","",
      *combat_tab(screen),"",
      "选定点在完整开发面板上的独立重放结果如下。","",
      *full_tab(full),""])
    for name,r in full.items():
        n=r["complete"]; s=r["timing"]
        stages=("legacy_encode_ns","public_reconstruct_ns","temporal_pack_ns","condition_pack_ns")
        encoding=sum(s.get(k,0) for k in stages)/1e9/n
        text.append(f"- 全量 {name} 用时 {r['wall']:.1f} 秒，{r['battles_per_second']:.2f} 场/秒，"
                    f"{r['cpu_seconds']/n:.2f} CPU 秒/场。每场累计公共编码 {encoding:.3f} 秒，"
                    f"价值前向 {s['value_forward_ns']/1e9/n:.3f} 秒，独立重放 {s['proof_s']/n:.3f} 秒。"
                    "分段耗时按工作器累加。")
    text.extend(["","逐遭遇统计保留面板身份，小样本区间仅供诊断。","",*encounter_tab(full)])
    point_metrics=lambda step: pred[f"{step:05}"]["outcomes"]["new"]["all"]["nearest_old"]["delta_rmse"]["value"]
    best_near=min(STEPS,key=point_metrics)
    top_gain=max(screen,key=lambda step:screen[step]["Hard"]["compared"]["JB"]["Hard"]["mean"])
    gate=screen[top_gain]
    hard,ordinary=(gate["Hard"]["compared"]["JB"]["Hard"],gate["Natural"]["compared"]["JB"]["Ordinary"])
    o=hard["outcome"]
    text.extend(["",
        f"近分预测在 {best_near:,} 步达到最低 RMSE {point_metrics(best_near):.3f} HP，"
        f"末点为 {point_metrics(STEPS[-1]):.3f} HP。"
        f"Hard 筛选最大减损出现在 {int(top_gain):,} 步，相对 J-B 为 {signed(hard['mean'])} HP，"
        f"同点救回 {o['rescued']}、新增死亡 {o['new_deaths']}，普通减损 {signed(ordinary['mean'])} HP。"
        "预测曲线、开发战损与护栏共同记录，末段趋势不支持仅按更新步数外推收益。"])
    hard_full=full["Hard"]["compared"]["JB"]["Hard"]
    normal_full=full["Natural"]["compared"]["JB"]["Ordinary"]
    if normal_full["mean"]<-.25:
        text.extend(["",f"选定点在完整 Hard 上相对 J-B 的减损为 {ci(hard_full)} HP，"
            f"完整普通面板点估计 {normal_full['mean']:+.4f} HP，略低于筛选时使用的 −0.25 HP 护栏。"
            "开发选点有效，建议暂缓替换冻结基线，保留该点供后续诊断。"])
    text.extend(["","## 五场机制复盘","",
        "对历史同根的候选重评只在归档参考可部署时统计改选，随机屏障记录独立显示。实际 HP 为原生重放终局。"
        "这些病例不参与选点。","",
        "| 病例 | 入口 HP | 旧 C / J-B / T0 v2 终局 HP | 同根可部署改选〔对旧 C / 对 J-B〕 | 无参考随机回退根 |",
        "| --- | ---: | ---: | ---: | ---: |"])
    examples=[]
    for c in review["cases"]:
        renamed=c["menus"]
        good=[m for m in renamed if m["deployable"] and "choices" in m]
        def changes(k):
            return sum(m["choices"]["T0 v2"]["index"]!=m["choices"][k]["index"] for m in good)
        low=sum(not m["deployable"] and bool(m["blocked_by_rng"]) for m in renamed)
        text.append(f"| {c['test']} | {c['entry_HP']} | {c['old_HP']} / {c['JB_HP']} / {c['learned_HP']} | "
                    f"{changes('O96')} / {changes('J-B-2048-O96')}（{len(good)} 根） | {low} |")
        if good:
            def disagreement(menu):
                a,b=(menu["choices"][k]["index"] for k in ("O96","T0 v2"))
                return (a!=b, abs(menu["score"]["O96"][b]-menu["score"]["O96"][a]))
            ex=max(good,key=disagreement)
            old,new=(ex["choices"][k]["index"] for k in ("O96","T0 v2"))
            old_values=ex["score"]["O96"];new_values=ex["score"]["T0 v2"]
            examples.append(f"- {c['test']}，归档回合 {ex['turn']}、物理步 {ex['step']}。"
             f"T0 v2 首选减去旧 C 首选的分差，按 T0 v2 评分为 {new_values[new]-new_values[old]:+.4f} HP，"
             f"按旧 C 评分为 {old_values[new]-old_values[old]:+.4f} HP。")
    text.extend(["",*examples,"","固定公开现场的机制线索如下。","",*case_notes(review["cases"]),"",
      "实际终局 HP 与重评候选分开记录。没有真实配对反事实的现场，仅凭变更路线无法判定该改选必然有益。"
      "本轮同时更换架构、机制输入、数据和损失，因此能力差异只归于整体训练配置。未开启新的独立确认。","",
      ("保留选定点，优先诊断普通战斗损失和精英／Boss 的收益差异。" if chosen["qualified"] else
       "保留描述性最佳点。后续先核查死亡翻转、Ordinary 护栏及近分排序的关系，再决定是否复训。"),"",
      "## 复现与归档","",
      "实测工作器由 engine/TemporalLearn/launch_study.py 绑定绝对截止及 Windows Job。"
      "正式训练按检查点恢复，CPU 部署从单独的 deploy 系列并核对角色与指纹。"
      "CUDA 使用现有 rep3e-build 的 PyTorch CUDA 环境，其缺失的兼容读盘依赖由 TEMP2B_COMPAT_SITE 在环境尾部补入。"
      "外置原始分片、缓存、检查点与逐场记录保存在相邻 sts2-assets，仓库内索引可定位和验证。","",
      "[训练合同](m1-rep-12-temp-2b-research-contract.md) · "
      "[数据及标签审计](../experiments/m1-rep-12-temp-2b/first/dataset-audit.json) · "
      "[新增验证原生证明](../experiments/m1-rep-12-temp-2b/first/new-dev-native-audit.json) · "
      "[设备验收](../experiments/m1-rep-12-temp-2b/first/device.json) · "
      "[恢复验收](../experiments/m1-rep-12-temp-2b/first/recovery.json) · "
      "[实战筛选](../experiments/m1-rep-12-temp-2b/first/battle-screen.json) · "
      "[全量实战](../experiments/m1-rep-12-temp-2b/first/battle-full.json) · "
      "[机制复盘](../experiments/m1-rep-12-temp-2b/first/mechanism-review.json) · "
      "[资产与工作器归档](../experiments/m1-rep-12-temp-2b/first/archive.json)",""])
    report=REPO/"docs/m1-rep-12-temp-2b-results.md"
    report.write_bytes(("\n".join(text).rstrip()+"\n").encode())
    print(report)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--interim",action="store_true")
    if p.parse_args().interim:build_interim()
    else:render()
