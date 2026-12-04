"""Archive stopped REP-12D and the bounded diagnosis. Reads no reserved-world outcomes."""
from common import *
from final import markdown,ci,link
import re

def get(n):
    return read(OUT/(n+".json"))
def save_document(path,text):
    path.write_bytes(("\n".join(text)+"\n").encode("utf8"))
    for value in re.findall(r"\]\(([^)]+)\)",path.read_text(encoding="utf8")):
        assert (path.parent/value).is_file(),value

def verify_bindings(value):
    if not isinstance(value,dict):return
    if {"path","sha256"}<=value.keys():assert sha(ASSET/value["path"])==value["sha256"]
    else:
        for entry in value.values():verify_bindings(entry)

def verify():
    pause=read(OUT/"diagnostic-pause-index.json.gz");seal=OUT/"formal-seal.json";amend=get("verification-amendment")
    assert pause["formal_seal"]==sha(seal)==amend["seal"]
    conf=read(seal);assert conf["hashes"]["rollouts.py"]==amend["before"]
    expected=dict(conf["hashes"],**{"rollouts.py":amend["after"]})
    assert all(sha(HERE/n)==h for n,h in expected.items())
    for name,h in conf["seal_inputs"].items():assert sha(OUT/name)==h
    for v in [*pause["models"],*pause["retained"],conf["main_exe"],conf["checkpoint"],conf["probe"]]:
        p=ASSET/v["path"];assert p.stat().st_size==v["bytes"] and sha(p)==v["sha256"],p
    verify_bindings(get("protocol")["frozen"])
    assert sha(OUT/"whole-cap-witness.json")==amend["witness"]
    current_shards={p.relative_to(ASSET).as_posix() for p in RAW.glob("independent-act-capped-replay/*/*.json.gz")}
    assert current_shards=={v["path"] for v in pause["retained"]}
    receipts=[read(p) for p in sorted(OUT.glob("job-*.json"))]
    assert all(r["drained"] for r in receipts)
    confirm_now=[r for r in receipts if r["log"].startswith("confirm-")]
    assert confirm_now==[r for r in pause["jobs"] if r["log"].startswith("confirm-")]
    assert not (OUT/"independent-act.json").exists()
    assert get("requested-prefix-1024")["formal_setup_unchanged"]
    return pause,conf,receipts

def samples():
    x=get("requested-prefix-1024");n=x["worlds"]
    def compared(k):
        p=x["pairs"][k+"-A"]
        return ci(dict(mean=p["clear_difference"],ci95=p["ci95"]),100)
    return markdown(["臂","第一幕通过","Boss到达","条件击破","饮药/幕","配对通过率差，百分点［95% 区间］"],
        [[k,f"{v['clear']}/{n}（{v['clear']/n:.2%}）",v["reached"],f"{v['conditional']:.2%}",f"{v['potions']:.3f}",
            compared(k) if k!="A" else "参照"] for k,v in x["arms"].items()])
def main():
    pause,seal,receipts=verify()
    heads=get("actor-head-comparison");cal=get("diagnostic-actor-calibration");pub=get("public-feature-coverage");feat=get("diagnostic-draw-coverage")
    profile=get("diagnostic-cross");b=get("diagnostic-budget");root=get("diagnostic-candidates");div=get("diagnostic-candidates-divergence")
    rank=get("diagnostic-ranking");funnel=get("diagnostic-proposal-funnel");mechanism=get("diagnostic-mechanism-summaries")
    timing=get("diagnostic-reveal-timing");same=get("reveal-paired-witness");gate=get("diagnostic-gate-ablations")
    gate_witness=get("diagnostic-gate-first-divergence")
    battle=get("independent-battle");n1=get("requested-prefix-1024")
    assert heads["worlds"]==cal["worlds"]
    assert root["differing_endpoints"]==div["differing_endpoints"]==0
    assert root["valid_routes"]==root["counterfactual_trajectories"] and div["valid_routes"]==div["counterfactual_trajectories"]
    assert gate["first"]==gate_witness["first"] and gate["worlds"]==gate_witness["worlds"]
    assert gate["first"]+gate["worlds"]<=pause["untouched_seed_reservation"][0]
    after_files=[bindings(p) for p in sorted(RAW.glob("diagnosis-*.json.gz"))]
    for p in sorted(RAW.glob("diagnosis-gate-*/*/*.json.gz")):after_files.append(bindings(p))
    old={k:read(OUT/(k+".json"))["artifact"] for k in ("diagnostic-case-index","diagnostic-case-index-D","diagnostic-candidates","diagnostic-candidates-divergence",
        "diagnostic-cross","diagnostic-budget","diagnostic-reveal-timing","diagnostic-gate-ablations","diagnostic-gate-first-divergence","diagnostic-proposal-funnel")}
    by_name={r["path"]:r for r in after_files}
    assert all(by_name[r["path"]]["sha256"]==r["sha256"] for r in old.values())
    stop=min(pause["diagnosis_deadline"],END)
    assert time.time()<stop
    scoped=[r for r in receipts if r["begin"]>=pause["stopped_at"]-3]
    ledger=dict(start=pause["stopped_at"],deadline=stop,archived=time.time(),spent_s=time.time()-pause["stopped_at"],diagnostic_cpu_s=sum(r["cpu"] for r in scoped),
                all_jobs_drained=True,jobs=[{k:v for k,v in r.items() if k!="sensors"} for r in scoped],
                without_new_confirm=True,reserved_seed_range=pause["untouched_seed_reservation"],formal_shards_retained=len(pause["retained"]))
    write(OUT/"diagnostic-compute-ledger.json",ledger)
    write(OUT/"diagnostic-asset-index.json.gz",dict(files=after_files,primary_artifacts=old,frozen=get("verification-amendment"),formal_seal=pause["formal_seal"],
      first_verification_attempt=[bindings(p) for p in sorted(RAW.glob("independent-act/*/*.json.gz"))],
      diagnostic_binaries=[profile["cross_exe"],gate["exe"]],source={p.name:sha(p) for p in HERE.glob("*") if p.is_file()}))
    def place(rows):
        return [markdown(*rows),""]
    cross=profile["pairs"]
    gate_count=get("native-gate")["hidden_invariance"]
    upper=sum(v["ci95"][1]<0 for v in [n1["pairs"][k+"-A"] for k in ("C","S","D")])
    lines=["# REP-12D 暂停诊断　组合搜索能力退化","",
      f"**证据主要指向新搜索组织与执行合同。** 同根交叉中，把新 Actor 的边际预测接入旧 K1，结算 HP 差 {ci(cross['X-K']['hp'])}。在旧 Actor 基础上换成新组织与执行，结算 HP 差 {ci(cross['Y-K']['hp'])}。新 Actor 自己也有可量化的用牌与顺序退化。",
      "", "前 1,024 个共同整幕世界仅作中期诊断。C、S、D 中有 "+str(upper)+" 个臂的整幕通过率配对区间整体低于 A。继续采用冻结 12A.1 开放搜索作正式基线。","",
      "## 停机与证据分区","",
      f"于 {datetime.fromtimestamp(pause['stopped_at']).strftime('%H:%M:%S')} 收到并执行暂停。两个在途研究作业的 Windows Job 均已排空。原正式身份和权重保持同 SHA-256，已写入的 {len(pause['retained']):,} 个整幕分片均复核哈希。前 1,024 个共同世界之外，范围 {pause['untouched_seed_reservation'][0]}–{pause['untouched_seed_reservation'][1]} 继续封存。暂停前其中各臂已完成的额外世界数为 "+
      "、".join(f"{k} {n}" for k,n in pause["previously_touched_extra"].items())+"。额外分片只按文件名、大小和哈希登记，结果未进入诊断。各臂在中期前缀的同一个世界触及 2,500 动作上限并保留为未决。分母包含未决世界。 "+
      link("diagnostic-pause-index.json.gz","封存及分片索引")+" · "+link("whole-cap-witness.json","动作上限见证"),"",
      "首轮独立核验把触及上限的未决局当成完整候选来检查，因此中止。重跑只修订核验，要求上限处已执行的物理前缀严格一致，并继续将该局列为未决。完整结算仍要求原生重放严格相同。两次运行均保留。 "+link("verification-amendment.json","原生核验修订账本"),"",
      samples(),"",f"先前已完成的单场面板为 {battle['worlds']} 世界、{battle['matched']} 场，已完整独立重放。C、S、D 相对 A 的结算 HP 差依次为 "+
      "、".join(ci(battle["pairs"][k+"-A"]["all"]["hp"]) for k in ("C","S","D"))+"。本次诊断的新增执行只使用开发来源、已完成单场的复盘入口，以及前 256 个已公开中期世界。","",
      "## P01 同公开状态上的 Actor",""]
    lines+=place((["Actor","共同世界","手牌 BCE","逐实例准确率","准确整手集合","条件目标准确率","先后准确率"],
       [[k,heads["worlds"],f"{v['hand_bce']:.3f}",*[f"{v[key]:.2%}" for key in ("hand_acc","hand_set_exact","target_conditional_accuracy","order_accuracy")]] for k,v in heads["pairs"].items()]))
    lines+=["目标采用同输入和真实前序目标作条件，比较单纯条件预测。多敌目标子集上，新 Actor 的准确率为 "+
        f"{cal['calibration']['new']['multi_target_correct']/cal['calibration']['new']['multi_target_instances']:.2%}，K1 为 {cal['calibration']['K1']['multi_target_correct']/cal['calibration']['K1']['multi_target_instances']:.2%}。新 Actor 的用牌 logit 至少 1.1 时，实际余轮使用率为 {cal['calibration']['new']['bin3_used']/cal['calibration']['new']['bin3_count']:.2%}，是余轮首张实际打出卡牌的比例为 {cal['calibration']['new']['bin3_first_card']/cal['calibration']['new']['bin3_count']:.2%}。离线标签允许辅助动作先执行。",
        "",f"显式简单抽牌特征实际覆盖训练 **{pub['train']['simple_draw_states']:,}/{pub['train']['states']:,}**、开发 **{pub['dev']['simple_draw_states']:,}/{pub['dev']['states']:,}**。确定后继敌意图覆盖训练 {pub['train']['forecast_rows']:,}/{pub['train']['enemy_rows']:,}。在抽取的 {feat['total']['states']:,} 条自然输入里，第二件遗物触发了全部拦截。只略去遗物门槛会有 {feat['total']['removing_only_more_than_one_relic']:,} 条通过余下条件，再略去 Power 门槛会覆盖 {feat['total']['ignore_power_and_relic_only']:,} 条。这是覆盖上限，仍需按公开机制核验真实抽牌次数及牌区变化。 "+
        link("diagnostic-draw-coverage.json","概率门槛明细")+" · "+link("diagnostic-actor-calibration.json","同实例与置信度分层"),""]
    lines+=["## P02–P04 Actor、调度和预算的交叉消融","",
       "A 为冻结开放搜索，K 为冻结 K1。C 使用新联合组合及固定分维度预算，S 在 C 上增加选择性中间修正，D 再按分差分配额度。交叉诊断冻结了原 C 评价器与局外策略。","",
       f"{profile['worlds']} 个来源世界的 {profile['fights']} 个共同开发入口。各臂物理动作与结算均强制重放。X 将新 Actor 的边际使用、目标和排序投影给旧 K1。Y/Z 将 K1 的同类预测交给新静态/动态调度。K1 缺少新条件头，Y/Z 中这部分以零偏移投影。不同搜索器自身的预算、参考与部署合同一并保留。",""]
    lines+=place((["对照","结算 HP 配对差［95% 区间］","救回 / 新增死亡"],[[k,ci(v["hp"]),f"{v['flips'][0]} / {v['flips'][1]}"] for k,v in cross.items()]))
    lines+=["固定 C40 其他因素，分别关闭联合用牌增量、条件目标偏移或两者。预算检验分别提高全局上限、在同一总上限内扩大参考份额，以及使用共享的非参考额度。全部结果是开发诊断，有相同世界来源与独立物理动作核验。",""]
    lines+=place((["开发变体","结算 HP","死亡数","模拟转移/场","完整候选/场","实际部署/场","CPU 秒/场"],[
        [k,f"{v['hp']:.3f}",v["death"],*[f"{v['cost'].get(x,0)/v['fights']:.2f}" for x in ("steps","menu_C","deployed")],f"{v['cpu']/v['fights']:.3f}"] for k,v in b["metrics"].items()]))
    lines+=place((["开发对比","配对 HP 差［95% 区间］"],[[k,ci(v)] for k,v in b["contrasts"].items()]))
    lines+=[f"停用联合用牌增量的配对变化为 {ci(b['contrasts']['C40-use-C40'])} HP，停用条件目标偏移则为 {ci(b['contrasts']['C40-target-C40'])} HP。两类条件头的实际影响不同。D 在同一总上限共享非参考额度，改善 {ci(b['contrasts']['D40-pooled-D40'])} HP，实际转移从 {b['metrics']['D40']['cost']['steps']/b['fights']:.1f} 增至 {b['metrics']['D40-pooled']['cost']['steps']/b['fights']:.1f} 次/场。这项结果支持额度闲置是瓶颈，仍包含增加实耗的贡献。C64 已高于 A32 的实际 CPU 工时，结算仍低 {abs(b['contrasts']['C64-A32']['mean']):.2f} HP。",""]
    lines+=[link("diagnostic-cross.json","跨 Actor 与执行器的原始对照")+" · "+link("diagnostic-budget.json","预算、条件头与回退账本")+" · "+link("architecture-audit.md","逐项实现审计"),""]
    lines+=["## 固定战斗前缀与能力损失来源","",
      f"一般面板 {root['roots']} 个公开根，含固定间距开发入口与代表失败入口。另在 C/S/D 实际首次分歧处核验 {div['roots']} 个去重公开根。合计 {root['counterfactual_trajectories']+div['counterfactual_trajectories']:,} 条候选或回退分叉，全部合法重放。{root['certified_endpoint_comparisons']+div['certified_endpoint_comparisons']:,} 个可核对终点一致。每条反事实分叉各用同一冻结 U5313 续策运行一次。真实 HP 含单次随机实现，只用于离线归因，禁止据此选择实战候选或构造训练目标。",""]
    lines+=place((["臂","一般面板有候选根","不同闭合候选数","实际部署根","有至少两个候选仍未部署","部署时模型选项平均 HP 损失"],[
       [k,x["available_roots"],x["certified_candidates"],x["deployed_roots"],rank["general"]["arms"][k]["cost"].get("had_two_closed_without_deploy",0),
        f"{rank['general']['arms'][k]['mean_eligible_shortfall']:.3f}"] for k,x in root["by"].items()]))
    lines+=place((["组合臂","A 已部署共同根","有 A 原手牌子集","主目标与偏序兼容","兼容计划实际尝试","A 原物理方案闭合","物理转移 / 总额度"],[
       [k,x["roots"],x["contains_subset"],x["contains_primary_target_and_order"],x["compatible_recipe_tried"],x["closed_exact_A_route"],f"{x['spent']}/{x['capacity']}"] for k,x in funnel["counts"].items()]))
    lines+=[
      "手牌子集通常已经提议。覆盖差主要在目标与顺序组合，以及从提议到原生闭合的环节。预算和执行还会共同影响这些统计。有些方案包含原手牌之外的新卡或辅助动作，表中闭合以完整物理路线为准。",
      "", "相同原生 C 使用同一冻结网络。不同候选菜单改变了排序任务，而且部分可定价菜单缺少部署权限。一般面板上 C/S/D 的已部署 HP 损失高于 A，专门的首次分歧面板组合臂的排序正确率为 88.1%–88.8%，A 为 86.5%。C/S/D 首动作不同且 A 已部署的根中，A 完整路线分别有 33/41、30/40、36/43 次未闭合。单次续行中存在更好的候选，并不足以证明它在公开决策时应当可部署。",
      "",link("diagnostic-candidates.json","一般同根候选账本")+" · "+link("diagnostic-candidates-divergence.json","组合臂首次分歧账本")+" · "+link("diagnostic-proposal-funnel.json","实例绑定与方案闭合")+" · "+link("diagnostic-ranking.json","同评价器排序和部署分析"),""]
    lines+=["## 代表失败战斗",""]
    chosen={}
    for x in mechanism["failure_tapes"]:chosen.setdefault(x["arm"],x)
    lines+=place((["臂","来源世界","遭遇","首次分歧步","A / 组合终局 HP","A 动作","组合动作"],[
        [k,r["world"],r["encounter"],r["step"],f"{r['hp_A']} / {r['hp_new']}",r["A_action"],r["new_action"]] for k,r in chosen.items()]))
    lines+=[f"共归档 {len(mechanism['failure_tapes'])} 场选择性失败病例，包含真实公开状态、合法菜单、候选物理路线、分数、搜索跟踪和真实结算。病例按能力退化选取，不用于估计发生率。 "+
      link("diagnostic-case-index.json","C/S 代表病例索引")+" · "+link("diagnostic-case-index-D.json","D 代表病例索引")+" · "+link("diagnostic-mechanism-summaries.json","分歧与部署来源"),""]
    lines+=["## P05 B 主动揭晓的时机和预算","",
      f"在 {len(same['sample'])} 个回放的实际揭晓根里，{same['unchanged_action_and_missing_reference']} 个根上 A 实际执行相同动作且未取得参考 C。被避免的原生转移共 {same['observed_avoided_transitions']} 次。这个计数来自同根真实再执行。",
      "",f"抽取 {timing['selected']} 个 B 实际揭晓根，以有完整确定性候选的首动作作为准备动作，并按物理实例身份重新绑定同一张揭晓牌。在 {timing['stages']['matched_delay']} 个仍能在本回合合法打出该牌的入口，延后一个动作相对立即执行的结算 HP 差为 **{ci(timing['stats']['all']['hp'])}**。其中耸肩无视可配对样本为 {timing['stats'].get('ShrugItOff',{}).get('fights',0)}。样本仅涵盖存在预定确定性准备动作的根，独立使用冻结 U5313 续行。现有结果支持保留已验证的即时揭晓机会，尚不足以验证所有应先准备再揭晓的情形。","",
      f"附加开关试验固定已公开中期前 {gate['worlds']} 个世界。诊断二进制在 {gate['parity_worlds']} 个世界的原 B 契约下与旧实际动作、揭晓数和终局一致。Shadow 仅保留预检及预算扣除，Reveal 恢复真正的主动揭晓，Refund 另外返还常规开放搜索额度。原 B 还允许无参考时承诺一个确定性动作。Refund 支付了额外预检的实际计算。",""]
    lines+=place((["臂","通过","Boss到达","主动揭晓","确定性承诺后重规划","原生转移/幕"],[
       [k,v["clear"],v["reached"],v["cost"].get("active_reveal",0),v["cost"].get("committed_replan",0),f"{v['cost'].get('steps',0)/gate['worlds']:.2f}"] for k,v in gate["arms"].items()]))
    lines+=place((["开关配对","通过率差，百分点［95% 区间］"],[[k,ci(v["clear"],100)] for k,v in gate["pairs"].items()]))
    lines+=[f"取消无参考时的确定性承诺后，这 256 个世界多通过 {gate['arms']['reveal']['clear']-gate['arms']['B']['clear']} 个。随后返还预检预算又多通过 {gate['arms']['refund']['clear']-gate['arms']['reveal']['clear']} 个，实际转移平均增加 {(gate['arms']['refund']['cost']['steps']-gate['arms']['reveal']['cost']['steps'])/gate['worlds']:.1f} 次/幕。单独启用主动揭晓相对 Shadow 的方向为 {ci(gate['pairs']['reveal-shadow']['clear'],100)} 个百分点。前 256 个世界中原 B 的跌幅大于前 1,024 个世界整体，不能把开关效果外推为确认结果。",""]
    flips=gate_witness["first_divergence"]["reveal-B"]
    lines+=[f"取消确定性承诺的两条执行带在 {flips['identical']} 个世界完全相同，其余均在原 B 承诺、消融臂回退处首次分歧。整幕结局 {flips['committed_replan / fallback / gain']} 个由死转通、{flips['committed_replan / fallback / loss']} 个反向。世界 4291400003 第 7 层的共同状态上，B 承诺 Body Slam，回退打 Strike，后续结果分别为死亡和通过。世界 4291400018 的 Fight Me 目标分歧给出反例。完整公开状态及原候选均可重放。","",
      link("reveal-paired-witness.json","同一实际揭晓决定的成本")+" · "+link("diagnostic-reveal-timing.json","同实例延后揭晓")+" · "+link("diagnostic-gate-ablations.json","主动揭晓和预检预算消融")+" · "+link("diagnostic-gate-first-divergence.json","首处分歧和公开原生见证"),""]
    lines+=["## 可复核的后续优先级","",
      "先在冻结 Actor 和评价器下复核完整候选生产。重点测量跨维度预算能否转移、兼容目标与偏序能否原生闭合，以及参考路线没闭合的真实原因。使用同根候选与真实续行分别判断覆盖、价值排序与部署约束。",
      "", "其次补齐公开抽牌概率真正覆盖的自然输入，单独评估用牌和顺序头是否改善。保留 B 的主动揭晓机制作为可隔离模块，复核预检占用与无参考确定性承诺对实际决策的影响。",
      "", "病例索引的 `artifact.path` 相对于兄弟目录 `sts2-assets`，gzip 内含每条物理前缀、公开观测与候选。诊断清单同时固定源码和诊断二进制哈希。停机账本保留两次辅助提取失败及其成功重跑的记录。",
      "",f"停机至生成归档记录用时 {ledger['spent_s']/60:.1f} 分钟，随后进行提交前核验。实际作业 CPU {ledger['diagnostic_cpu_s']:.1f} 秒。全部研究工作器均已排空。新旧权重、原正式封存、失败见证和所有分片保留。 "+
      link("diagnostic-asset-index.json.gz","诊断源码与证据索引")+" · "+link("diagnostic-compute-ledger.json","停机与计算账本")]
    dest=REPO/"docs/m1-rep-12d-diagnosis.md";save_document(dest,lines)
    base=["# REP-12D　暂停与诊断归档","",
          "REP-12D 按用户要求暂停了剩余的整幕正式评测。封存的 4,096 个整幕世界没有形成完整正式面板。前 1,024 个已核验共同世界改为中期诊断，其余世界及已有分片保留封存。",
          "",samples(),"",f"独立单场正式面板已完成，覆盖 {battle['worlds']} 个新世界、{battle['matched']} 个同根战斗。P01–P05 的公开信息及合法性门控通过 {gate_count['roots']} 个策略×入口检查，工程通过与能力退化分别记录。F 单牌预演修订通过独立原生门控。A 保留为正式基线。",
          "", "完整定位及诊断交付见 [REP-12D 暂停诊断](m1-rep-12d-diagnosis.md)。 "+
          link("independent-battle.json","完整独立单场账本")+" · "+link("formal-seal.json","原正式封存")+" · "+link("architecture-audit.md","P01–P10 实现审计")+" · "+link("diagnostic-pause-index.json.gz","原始资产和暂停索引")]
    save_document(REPO/"docs/m1-rep-12d-results.md",base)
    (OUT/"issues.md").write_bytes(("# REP-12D P01–P10 更新\n\n[逐项架构审计](architecture-audit.md)和[暂停诊断](../../docs/m1-rep-12d-diagnosis.md)记录代码落实、工程核验和能力证据。\n").encode())
    write(OUT/"diagnostic-delivery.json",dict(verified=True,diagnosis=sha(dest),results=sha(REPO/"docs/m1-rep-12d-results.md"),seal=pause["formal_seal"],archive=sha(OUT/"diagnostic-asset-index.json.gz"),whole_formal_completed=False,workers_stopped=True))
if __name__=="__main__":main()
