"""Close a REP-12D run from independently audited receipts and publish the local report."""
from common import *
from statistics import mean
from collections import Counter
import re

def get(name):
    path=OUT/(name+".json")
    return read(path) if path.exists() else None
def markdown(headers,rows):
    def row(data):return "| "+" | ".join(str(x) for x in data)+" |"
    return "\n".join([row(headers),row(["---"]*len(headers)),*[row(x) for x in rows]])
def ci(x,scale=1):
    fmt=lambda v:f"{v*scale:+.3f}"
    return f"{fmt(x['mean'])} [{fmt(x['ci95'][0])}, {fmt(x['ci95'][1])}]"
def ratio(a,b):return a/max(1,b)
def link(file,name):
    return f"[{name}](../experiments/m1-rep-12d/{file})"
LABELS={"A":"冻结开放搜索","B":"开放搜索＋学习揭晓","C":"公开 Actor＋联合组合与固定维度预算","D":"C＋动态修正＋不确定性预算","S":"C＋选择性动态修正","T":"C＋不确定性预算","K":"冻结 K1","E":"开放搜索＋12C 原预演","F":"开放搜索＋修订预演"}

def archive_unresolved(panel):
    import orjson
    out={}
    for arm,summary in panel["arms"].items():
        unmatched=[];counts=Counter()
        for path in (RAW/panel["stage"]/arm).glob("*.json.gz"):
            receipt=orjson.loads(gzip.decompress(path.read_bytes()))
            assert receipt["native_verified"]
            for r in receipt["rows"]:
                counts[r["status"]]+=1
                if r["status"] in ("Death","Boss1Clear"):continue
                tail=r["menus"][-5:]
                unmatched.append(dict(world=r["world"],status=r["status"],actions=len(r["actions"]),settled=len(r["settlements"]),
                    last_turn=tail[-1]["turn"] if tail else None,last_step=tail[-1]["step"] if tail else None,
                    verified_truncated_suffix=r["cost"].get("censored_candidate_suffix",0)))
        assert dict(counts)==summary["metrics"]["all"]["statuses"]
        out[arm]=unmatched
    write(OUT/"unresolved-worlds.json",out)
    return out

def show_panel(panel,whole=False):
    first="A" if "A" in panel["arms"] else "E"
    stats=[];costs=[]
    for k,v in panel["arms"].items():
        r=v["metrics"]["all"];c=v["cost"];n=r["n"]
        pair=panel["pairs"].get(k+"-"+first,{}).get("all")
        value=ci(pair["clear" if whole else "hp"],100 if whole else 1) if pair else "参照"
        flips=f"{pair['rescues']} / {pair['extra_deaths']}" if pair else "—"
        if whole:
            stats.append([k,n,f"{r['clear']:.2%}",f"{r['reached']:.2%}",f"{r['boss_clear']:.2%}",f"{r['boss_hp']:.2f}",f"{r['loss']:.2f}",f"{r['potions']:.3f}",value,flips])
        else:
            stats.append([k,n,f"{r['hp']:.3f}",f"{r['death']}/{n}",f"{r['potions']:.3f}",value,flips])
        cpu=v["clocks"]["cpu"];wall=v["clocks"]["wall"]
        calls=v["workload"].get("actor_calls",0)
        costs.append([k,f"{cpu:.1f}",f"{wall:.1f}",f"{cpu/n:.3f}",f"{n/max(.001,wall):.2f}",f"{c.get('steps',0)/n:.1f}",f"{c.get('transitions',0)/n:.1f}",
                      f"{ratio(c.get('menu_C',0),c.get('queries',0)):.2f}",f"{ratio(c.get('zero_candidates',0),c.get('queries',0)):.1%}",
                      c.get("deployed",0),c.get("active_reveal",0),calls,v["workload"].get("actor_refresh_calls",0)])
    head=(["臂","世界","第一幕通过","Boss 到达","条件击破","进 Boss HP","累计净战损","饮药/幕","配对通过率差，百分点（95% 区间）","救回 / 新增死亡"] if whole else
          ["臂","战斗数","结算 HP","死亡数","饮药/场","配对 HP 差（95% 区间）","救回 / 新增死亡"])
    return [markdown(head,stats),"",markdown(["臂","作业 CPU 秒","墙钟秒","CPU 秒/单位","已核验单位/秒","搜索转移/单位","预演转移/单位","完整候选/查询","零候选查询","实际部署","主动揭晓","组合 Actor 调用","其中选择性重评分"],costs),""]

def archive():
    protocol=get("protocol");gate=get("native-gate");seal=get("formal-seal")
    dev=get("development");battle=get("independent-battle");act=get("independent-act")
    assert protocol and gate
    jobs=[read(p) for p in sorted(OUT.glob("job-*.json"))]
    assert jobs and all(j["drained"] for j in jobs)
    amendment=get("verification-amendment")
    expected=seal["hashes"].copy()
    if amendment:
        assert amendment["seal"]==sha(OUT/"formal-seal.json") and amendment["before"]==expected["rollouts.py"]
        expected["rollouts.py"]=amendment["after"]
    for name,h in expected.items():assert sha(HERE/name)==h,name
    for name,h in seal["seal_inputs"].items():assert sha(OUT/name)==h,name
    for x in [seal["main_exe"],seal["checkpoint"],*([seal["probe"]] if seal["probe"] else [])]:
        assert sha(ASSET/x["path"])==x["sha256"]
    for k,v in protocol["frozen"].items():
        if isinstance(v,dict) and "path" in v:assert sha(ASSET/v["path"])==v["sha256"],k
    for k in ("actor","value","binary"):
        x=protocol["frozen"]["K1"][k];assert sha(ASSET/x["path"])==x["sha256"],k
    assert set(range(seal["formal_battle_start"],seal["formal_battle_start"]+seal["formal_battle_worlds"])).isdisjoint(range(seal["formal_whole_start"],seal["formal_whole_start"]+seal["formal_whole_worlds"]))
    if battle:assert battle["worlds"]==seal["formal_battle_worlds"]
    pending=None
    if act:
        assert act["worlds"]==seal["formal_whole_worlds"]
        pending=archive_unresolved(act)
    files=[bindings(f) for f in sorted(RAW.rglob("*")) if f.is_file() and not f.name.endswith((".part",".writing",".partial"))]
    weights=[bindings(f) for f in sorted(MODEL.glob("*.pt"))]
    write(OUT/"archive-index.json.gz",dict(files=files,weights=weights,total_bytes=sum(f["bytes"] for f in files),seal=sha(OUT/"formal-seal.json")))
    ledger=dict(start=START,deadline=END,reserve_gate=RESERVE,archived=time.time(),ran_seconds=time.time()-START,
                total_job_cpu_s=sum(j["cpu"] for j in jobs),stopped=all(j["drained"] for j in jobs),
                jobs=[{k:v for k,v in j.items() if k!="sensors"} for j in jobs],archive_files=len(files))
    write(OUT/"compute-ledger.json",ledger)
    inv=get("actor-inventory");curve=get("actor-stable-curve");compare=get("actor-head-comparison");reveal=get("reveal-paired-witness");probe=get("probe-gate")
    chosen=seal["primary"];notes=[]
    if act:
        pair=act["pairs"][chosen+"-A"]["all"]["clear"]
        upgrade=pair["ci95"][0]>0 and battle["pairs"][chosen+"-A"]["all"]["hp"]["ci95"][1]>=0
        notes.append(f"独立 {act['worlds']:,} 个共同第一幕世界上，预选的 {chosen} 臂相对 A 的通过率差为 **{ci(pair,100)} 个百分点**。")
        if upgrade:notes.append("该挑战者在本面板上显示整幕能力收益，冻结旧策略供后续复核。")
        else:notes.append("继续保留 A 为正式能力基线，公开 Actor 和组合搜索作为研究挑战者。")
    else:notes.append("整幕正式面板未在截止前完成。已封存的入口、检查点和完成分片保留在计算账本中。")
    if battle:notes.append(f"在 {battle['worlds']} 个独立来源世界的 {battle['matched']} 个共同战斗入口上，{chosen} 的结算 HP 配对差为 **{ci(battle['pairs'][chosen+'-A']['all']['hp'])}**。")
    lines=["# REP-12D　架构一致性修正与联合组合搜索","", "".join(notes),"",
        "## 冻结与比较合同","",
        "基点 research/m1-rep-9d2a@5d8a5f8，铁甲战士 A10 第一幕，局外 B-XL@32000 和 REP-5，真实机制 v0.113.0。A、B、E、F 的回合内搜索上限为 32 转移，C、D、S、T 为 40。K1 采用原封存中预算。这个配置比较同时记录真实成本。所有臂在相同设备上用 CPU FP32 推理，监督训练用现有 CUDA 环境。",
        "",markdown(["臂","变更"],[(k,v) for k,v in LABELS.items()]),"",
        f"正式主挑战者在实测开发结算 HP 后选为 **{chosen}**。吞吐试跑使用 {protocol['cutoffs']['pilot_worlds']} 个独立于开发和正式面板的种子，全臂摊销 {seal['measured_full_panel_s_per_world']:.3f} 秒/共同世界。正式开启前登记 {seal['formal_battle_worlds']} 个战斗来源世界、{seal['formal_whole_worlds']:,} 个整幕世界、权重身份和搜索上限。确认遵循世界成簇配对重抽 3,000 次。 "+link("formal-seal.json","正式封存"),"",
        "## 公开 Actor 与联合监督","",
        f"从自然贪心和冻结搜索增强动作带恢复了 {inv['train_worlds']:,} 个训练世界、{inv['train']['fights']:,} 场战斗、{inv['train']['decisions']:,} 个有手牌的决策。训练决策来自 U5313 {inv['train']['u5313_decisions']:,} 条和搜索增强 {inv['train']['search_decisions']:,} 条，按决策行数抽样。开发 {inv['dev_worlds']} 个来源世界与训练及正式面板隔离。以手牌实例的首次实际使用、首次条件目标和相对先后作为标签，推理时删除原生实例 ID。使用头只计当前已知手牌，牌区实体提供上下文。目标训练携带真实前序目标，部署用本次方案之前已分配的目标。","",
        f"模型有 {curve['parameters']:,} 个参数。开发损失从 {curve['points'][0]['dev']['joint_loss']:.3f} 降到最佳 {min(x['dev']['joint_loss'] for x in curve['points']):.3f}。实做 {curve['points'][-1]['step']:,} 步、{curve['points'][-1]['sample_presentations']:,} 次样本呈现。保留模型、优化器、随机抽样器和每 256 步的开发记录。初训原始公开数值中出现大值哨兵，改用保留符号和次序的对数缩放后从头训练，初训权重另存。 "+link("actor-stable-curve.json","训练曲线")+" · "+link("actor-inventory.json","训练来源"),"",
        "输入保留完整可见牌区、未知牌堆多重集、身份及公开动态机制、玩家和逐敌人 Power、药水槽、遗物计数和当前意图。未来意图只在同类公开预告匹配的固定规则均给出同一个直接后继时提供，复杂分支标为缺失。简单抽牌信念按当前牌池与公开置顶计算五张无放回机会，未跟进中间机制。玩家浅层聚合后保留当前卡牌实例，敌人按自身 Power 和意图聚合，手牌实体按敌人表示条件读取。",""]
    if compare:
        lines += [markdown(["Actor","共同开发世界","手牌 BCE","手牌实例准确率","整手集合准确率","目标准确率","先后准确率"],
           [[k,compare["worlds"],f"{r['hand_bce']:.3f}",f"{r['hand_acc']:.2%}",f"{r['hand_set_exact']:.2%}",f"{r['target_conditional_accuracy']:.2%}",f"{r['order_accuracy']:.2%}"] for k,r in compare["pairs"].items()]),"",link("actor-head-comparison.json","同实例预测对照"),""]
    lines += ["## P02–P05 搜索机制","",
        "组合束以边际用牌作为起点，用学习的逐对子条件增量扩展选择或排除。目标依赖整个集合及此前分配。根部费用仅作为公开输入，实际出牌由原生合法菜单裁决，费用和产能变化可使原先不可用的牌进入执行。按学习的先后边处理顺序，必要时解除最弱约束。S、D 在费用、产能、手牌实体、敌人存活或 Power 出现变化时局部重评分。每根最多发出两次不同条件的中间重评分，前缀执行结果按同一隔离根的物理动作序列共享。","",
        "T、D 按使用、目标和顺序分差事前分配维度额度，保留参考、基础和原生辅助额度及释放提案。静态 C、S 采用固定维度权重。预算在搜索开始前确定，候选价值不触发扩容。完全相同的动作序列合并，投影相同而缺少完整状态等价证明的候选分别保留。","",
        "B 和各联合臂会先检查高使用置信且先后与目标足够明确的动作，通过通用隔离原生转移识别未知随机。只在真屏障时提前提交这一合法实动作，揭晓后用新公开观测重新规划。若参考缺失且发现较深的未知事件，先执行已承诺且已经验证确定的一个动作再规划，其他情形沿用冻结回退。只有在无参考且排除比较跨过随机参考的情况下，才对独立承诺的同一首动作下的确定结局做 C 比较。","",
        "主动承诺使用的是当前手牌的学习头。药水及其他辅助动作保留在原生搜索和冻结回退中。已定价完整 C 与未揭晓的随机路线分开决策。","",
        f"工程面板 {gate['hidden_invariance']['roots']} 个策略×公开入口做三路检查，{gate['hidden_invariance']['swapped_opportunity']} 个有足够未知牌可换序，{gate['hidden_invariance']['actual_reveal']} 次主动揭晓决定在扰动前后相同。全部公开请求、候选菜单、动作选择和顺序通过检查。另有 {len(gate['feature_witness'])} 个仅改变公开机制的输入配对。 "+link("native-gate.json","合法性、NoSL 与机制见证"),""]
    if reveal:
        lines += [f"同根重放 {len(reveal['sample'])} 个开发主动揭晓入口，包含 {reveal['shrugged']} 个耸肩无视。{reveal['unchanged_action_and_missing_reference']} 个入口中，A 也实际选择相同动作但未取得参考 C。在这些入口上，改版少做了 {reveal['observed_avoided_transitions']} 次原生转移。这是同一公开根和同一实际先手的实测差，区别于账本中预留预算的未使用量。 "+link("reveal-paired-witness.json","揭晓前后逐状态对照"),""]
    lines += ["## 共同开发与模块消融","",*show_panel(dev),link("development.json","开发分层、区间与计算账本"),""]
    changes=[]
    for k,control in [("S","C"),("T","C"),("D","S"),("D","T")]:
        case=dev["arms"][k];ref=dev["arms"][control];pair=dev["pairs"][k+"-"+control]["all"]
        changes.append([k+"−"+control,ci(pair["hp"]),f"{case['clocks']['cpu']-ref['clocks']['cpu']:+.2f}",
                        case["workload"].get("actor_refresh_calls",0)-ref["workload"].get("actor_refresh_calls",0)])
    lines += [markdown(["开发对照","配对 HP 差与 95% 区间","累计 CPU 秒差","额外动态重评分"],changes),""]
    dimensions=[]
    for k in [k for k in ("C","S","T","D") if k in dev["arms"]]:
        c=dev["arms"][k]["cost"]
        for dim in ("reference","core","use","target","order","aux"):
            dimensions.append([k,dim,c.get("proposed_"+dim,"—"),c.get("attempted_"+dim,0),c.get("physical_"+dim,0),c.get("completed_"+dim,0),c.get("deployed_"+dim,0)])
    lines += [markdown(["臂","维度","预算前提案","实际尝试","物理转移","完成路线","实际部署"],dimensions),"",
        "完成路线列包含随后与已存在动作序列合并的路线，候选总数列以去重后的菜单计。各臂的参考未闭合原因、回退、重规划及计算调用保留在原始账本。",""]
    if battle:lines+=["## 新世界同根战斗","",*show_panel(battle),link("independent-battle.json","普通、精英和 Boss 分层"),""]
    if act:
        lines+=["## 新世界完整第一幕","",*show_panel(act),
          "墙钟包含原生运行、模型、进程初始化、归档写盘及独立物理重放。正式整幕按共同世界分批轮转臂，报告累计热运行墙钟。FAST-0 单臂参考为开放搜索 16 通道 7.42 幕/秒、1.278 CPU 秒/幕，两次实验分片和归档负载有所不同。",""]
        diagram=[]
        for k in ("A","B","C","D","S","E","F"):
            if k not in act["arms"]:continue
            arm=act["arms"][k];c=arm["cost"];w=arm["workload"];n=arm["metrics"]["all"]["n"]
            diagram.append([k,c.get("queries",0),c.get("active_reveal",0),c.get("shrug_reveals",0),c.get("replanned",0),c.get("replan_nonempty",0),
                            c.get("fallbacks",0),c.get("committed_replan",0),c.get("cache_hits",0),c.get("invalid",0),
                            f"{w.get('actor_encode_ns',0)/1e6/n:.1f}",f"{w.get('actor_forward_ns',0)/1e6/n:.1f}",
                            f"{w.get('C_wall_ns',0)/1e6/n:.1f}"])
        lines+=[markdown(["臂","搜索查询","主动揭晓","其中耸肩无视","同回合重规划","重规划有完整 C","回退","承诺一步后再规划","物理前缀命中",
              "异常模拟转移","Actor 编码 ms/幕","Actor 前向 ms/幕","C 评价 RPC ms/幕"],diagram),"",
              "计时为分片工时摊销。Actor 缺失栏以零记，代表该臂使用冻结原生策略，无新 Actor 调用。A、E、F 的回退沿用旧日志字段，使用参考可得性与实际部署查看完整覆盖。",""]
        rows=[]
        for k,a in act["arms"].items():
            r=a["metrics"]["all"];p=r.get("last_settlement_resources",{})
            rows.append([k,*[f"{p.get(i,0):.3f}" for i in ("max_hp","gold","relics","battle_entry_deck")],
                            f"{r['combat_drinks']:.3f}",f"{r['outside_drinks']:.3f}",f"{r['discarded_potions']:.3f}",
                            sum(n for tag,n in r["statuses"].items() if tag not in ("Death","Boss1Clear"))])
        lines += [markdown(["臂","末次结算最大 HP","末次结算金币","末次结算遗物数","末战入口牌组张数","战内饮药/幕","局外饮药/幕","弃药/幕","未决世界"],rows),"",link("independent-act.json","整幕配对区间、资源及确认账本"),""]
        if any(pending.values()):
            bounds=act["pairs"][chosen+"-A"]["all"]["unresolved_clear_bounds"]
            lines += [f"主挑战者 {chosen} 的未决世界为 {len(pending[chosen])} 个，A 为 {len(pending['A'])} 个。正式通过率以全部预先登记世界为分母，未决给出按最有利和最不利终局补齐的差值边界 [{100*bounds[0]:+.3f}, {100*bounds[1]:+.3f}] 个百分点。置信区间与这组删失界限分别解释。 "+link("unresolved-worlds.json","全部未决世界及动作上限核验"),""]
    if probe:
        lines+=["## P10 独立预演纠正","",
            f"冻结开放搜索和插值 α=0.1。E 为原方案，F 由公开可得概率优先分配至多 {probe['type_cap']} 种牌，先覆盖每种已选可执行类型，再补完整目标集合，总计至多 {probe['probe_target_cap']} 个目标。尚未估值的目标保留缺失。被遗漏或全部未估出的牌型，仅在没有任何已定价单牌可得的相应概率质量上使用中性分数。已定价组内仅比较真实投影与可定价的跳过分支。","",
            f"胜利的克隆在隔离环境中运行原生结算钩子，到奖励前停止。未知奖励、事件胜利及随机结算档位允许缺失。原核心已经执行 Burning Blood 等战斗侧治疗，修订版复用了局外结算路径，持有运行快照时只取结算 HP。开发验收记录 {probe['native_counts']['method_native_run_settlement']} 个按同一口径定价的单牌结果，其中核心 HP 与结算 HP 有差异的次数为 {probe['native_counts']['run_settlement_diff']}。独立功能覆盖与治疗差验证据按实测解释。",
            "",f"{probe['probability_cases']:,} 个穷举概率例通过。α=0 的 {probe['old_zero_alpha_native_fights']} 场原生对照保持真实动作和原始菜单一致。历史异蛙病例第 4、5 回合单独复盘，历史入口仅输出具有足够上下文的模拟价格。 "+link("historical-probe.json","历史评分与排名")+" · "+link("probe-gate.json","公开概率和原生验收"),""]
        if get("development-probe"):lines+=show_panel(get("development-probe"))
        if battle and "F-E" in battle["pairs"]:
            contrasts=battle["pairs"]["F-E"]["all"]
            lines+=[f"正式同根战斗中，F 相对 E 的结算 HP 差为 {ci(contrasts['hp'])}，救回 {contrasts['rescues']}，新增死亡 {contrasts['extra_deaths']}。",""]
        if act and "F-E" in act["pairs"]:
            contrasts=act["pairs"]["F-E"]["all"]
            lines+=[f"正式整幕中，F 相对 E 的通过率差为 {ci(contrasts['clear'],100)} 个百分点，救回 {contrasts['rescues']}，新增死亡 {contrasts['extra_deaths']}。",""]
        hist=get("historical-probe")
        if hist:
            lines += [markdown(["历史回合","不同 C","排名发生变化","F 相对 E 的平均估值修正 HP"],
                [[turn,len(records),sum(r[4]!=r[5] for r in records),f"{mean(r[2]-r[1] for r in records):+.3f}"] for turn,records in hist["rounds"].items()]),""]
    if (OUT/"actor-learning.png").exists():lines += [link("actor-learning.png","训练曲线图"),""]
    if (OUT/"independent-act-pairs.png").exists():lines += [link("independent-act-pairs.png","整幕通过率配对图"),""]
    if get("requested-prefix-1024"):
        lines += ["按用户询问从正式收据另取了共同前 1,024 个世界的即时摘要。模型、策略、采样和停止规则仍以预封存为准。 "+link("requested-prefix-1024.json","前 1,024 个世界的只读摘要"),""]
    if get("joint-condition-witness"):
        lines += [link("joint-condition-witness.json","组合条件目标与已分配目标的对照"),""]
    features=get("public-feature-coverage")
    if features:
        lines += [f"训练输入中，简单抽牌特征覆盖 {features['train']['simple_draw_states']:,}/{features['train']['states']:,} 个决策，确定规则后继覆盖 {features['train']['forecast_rows']:,}/{features['train']['enemy_rows']:,} 个逐敌人观测。 "+link("public-feature-coverage.json","公开特征实际覆盖"),""]
    supplemental=get("supplemental-status")
    if supplemental and supplemental["failures"]:
        lines += ["附加诊断失败见 "+link("supplemental-status.json","补充检查状态")+"。已正式核验的能力面板按封存身份归档。",""]
    lines+=["## 归档","",
        f"研究用时 {ledger['ran_seconds']/60:.1f} 分钟。各 Windows Job 均已回收。搜索执行、核验、冷启动与训练保留独立收据。源码、模型、历史轨迹及正式分片的路径和 SHA-256 已登记。",
        "",link("issues.md","P01–P10 修订状态")+" · "+link("archive-index.json.gz","模型与原始账本索引")+" · "+link("compute-ledger.json","计算与停机账本")]
    write_issues(chosen,act,battle)
    if amendment:
        lines += ["", "首次整幕核验遇到原生 2,500 动作上限。正式重跑沿用同一策略、上限、世界和样本规模。对在上限停止的世界，核验器要求已执行部分精确匹配已选方案前缀并在独立原生重放中保持未决，登记未执行后缀及通过率界限。所有完整方案仍须逐动作一致。首次中断账本独立保留。 "+link("verification-amendment.json","核验修订")+" · "+link("whole-cap-witness.json","原生动作上限见证")]
    dest=REPO/"docs/m1-rep-12d-results.md";dest.write_bytes(("\n".join(lines)+"\n").encode("utf8"))
    for l in re.findall(r"\]\(([^)]+)\)",dest.read_text(encoding="utf8")):assert (dest.parent/l).is_file(),l
    write(OUT/"delivery.json",dict(report=sha(dest),formal_seal=sha(OUT/"formal-seal.json"),archive=sha(OUT/"archive-index.json.gz"),complete=bool(battle and act),verified=True))
def write_issues(chosen,act,battle):
    result="正式通过率与结算 HP 按报告列示，未达到升级门槛的臂继续作为研究资产。"
    def ability(comp):
        if not (act and battle and comp in act["pairs"] and comp in battle["pairs"]):return "该对照的完整正式证据待补。"
        return f"正式整幕差 {ci(act['pairs'][comp]['all']['clear'],100)} pp，单场结算 HP 差 {ci(battle['pairs'][comp]['all']['hp'])}。"
    rows=[
    ("P01","完整公开实体、当前手牌标签、单一确定后续意图、简单抽牌信念","公开扰动与输入区分通过。复杂条件和多分支概率缺失","预测指标见训练与同实例对照，单项战力未隔离"),
    ("P02","联合用牌、组合条件目标和前序实际指派","原生目标绑定与组合路线通过，费用不做静态拒绝",ability("C-A")+"折叠了 Actor、联合策略和预算差。"),
    ("P03","每根至多两次选择性修正并复用物理前缀","S 对 C 和 D 对 T 记录增加的调用与成本",ability("S-C")+"跨回合持续性未单独拆解。"),
    ("P04","有限均衡或分差权重预算，保留原生辅助和释放","提案→尝试→闭合→部署有分维度账本",ability("S-D")+"该差按 S 减 D 计算。T 对 C 提供开发消融。"),
    ("P05","通用真实随机屏障，实际揭晓后滚动重规划","交换隐藏顺序/RNG 后动作恒等，真实路线独立核验",ability("B-A")+"同根节省单列。"),
    ("P06","仅复用现有机制和跳过确定要揭晓的不可用搜索","记录调用、字节、原生转移、成本","专项等语义减耗留待 FAST-1"),
    ("P07","保留实际轨迹监督，新增条件层用于组合和目标","无反事实随机标签，真实执行与监督目标分别记录","行为预测和战力分别判断"),
    ("P08","冻结训练库存与 4,096 步里程碑","手牌指标及样本呈现数已归档","充分训练与长程策略学习待后续规模对照"),
    ("P09","使用无夜间限制的独立 8 进程、每进程两通道","实际作业 CPU 和热吞吐归档","FAST-0 为参考，硬件扩展不计算法加速"),
    ("P10","公开概率选择、目标补全、缺失质量中性、原生胜利钩子","原生和概率验收通过，和组合改动独立",ability("F-E")+"复杂事件结算及单项消融待补。"),
    ]
    path=OUT/"issues.md"
    path.write_bytes(("# REP-12D 架构问题登记\n\n承接 [P01–P10 初始登记](../m1-infra-fast-0/issues.md)。"+result+"\n\n"+markdown(["问题","落实的架构","工程验收及边界","能力与未解决事项"],rows)+"\n").encode("utf8"))
if __name__=="__main__":archive()
