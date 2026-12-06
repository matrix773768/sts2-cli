"""Room-level accounting of the isolated frozen-D96 reference gate."""
from search_study import OUT, read


def add_reference_chapter(lines, stats, table, f, frac, ci, panels):
    coverage=read(OUT/"reference-design.json")["coverage"]
    lines += ["## 完整参考路线限制的实际机会成本","",
              "A 是有完整参考且实际部署的查询。B 缺完整参考但 D96 至少有一个完整候选。C 缺参考且无完整候选。"
              "有参考但仍走 Actor 的单项门槛单列。B 内至少两个候选时，缺参考是阻止正常部署的直接门槛。"
              "B 内单候选还受到冻结的单项规则，仍可用于公平比较。",""]
    rows=[]
    for panel in ("Hard","Hard/Elite","Hard/Boss","Natural","Natural/Ordinary","Natural/Elite","Natural/Boss"):
        d=coverage.get(panel)
        if not d: continue
        bs=d["B"]
        exact=sum(v for k,v in d.items() if k.startswith("B_stop/"))
        assert exact==bs and d["B_reference_only_gate"]+d["B_singleton"]==bs
        rng=d.get("B_stop/unknown_draw",0)+d.get("B_stop/mechanism_rng",0)
        bd=d.get("B_stop/budget",0)+d.get("B_stop/budget_pending",0)
        rows.append([panel,d["queries"],d["A"],frac(bs,d["queries"]),
                     frac(d["B_reference_only_gate"],d["queries"]),d["B_singleton"],d["C"],
                     d["reference_singleton"],f(d["B_candidates"]/bs),d.get("B_stop/unknown_draw",0),
                     d.get("B_stop/mechanism_rng",0),bd,bs-rng-bd])
    lines += table(["开发面板","查询","A","B","其中仅受参考门槛","B 单项","C","有参考的单项回退",
                    "B 完整候选/根","B 参考遇未知抽牌","B 参考遇其他 RNG","B 参考预算截断","B 参考其他截断"],rows)
    lines += ["B 类的 F 明确强制执行原真实 Actor 动作一次，立即以冻结 J-B-O96 从真实公开状态重新搜索。"
              "其期望值和其他候选一样来自真实终局 HP。"
              "D96 完整集合及序号与冻结原生查询对齐，保留全部候选。"
              "若某完整路线的物理动作带恰好等于 F 的一个原生动作，则共用同一条续战证据。"
              "初选可保留 F，独立复评负收益也按原值保留。",""]
    rows=[]
    for group in ("representative","targeted","reference"):
        for suffix in ("","/Elite","/Boss"):
            key=group+suffix
            a=stats["comparisons"].get(key+"/D_reference_only")
            b=stats["comparisons"].get(key+"/B_at_gate")
            if not a: continue
            larger=(f"{b['n']}/{b['eligible']}，{f(b.get('gain'),3)} {ci(b.get('ci'),3)}" if b else "—")
            rows.append([panels[group]+suffix,f"{a['n']}/{a['eligible']}",
                         frac(a.get("changed",0),a["n"]),frac(a.get("observed_positive",0),a["n"]),
                         frac(a.get("observed_negative",0),a["n"]),frac(a.get("positive",0),a["n"]),
                         f(a.get("gain"),3)+" "+ci(a.get("ci"),3),
                         f"{a.get('rescue','—')} / {a.get('added','—')}",larger])
    lines += table(["面板","B 可核验/适用","主批改选","复评净正根","复评净负根","确认机会根",
                    "仅解除门槛 95%（HP/根）","救回/新增死亡","同一 B 类再扩大预算，核验覆盖与减损"],rows)
    matched=[]
    for label, z in stats["gate_vs_expand"].items():
        panel,*room=label.split("/")
        matched.append(["/".join([panels[panel],*room]),z["n"],
                        f(z["gate"],3)+" "+ci(z["gate_ci"],3),f(z["expand"],3)+" "+ci(z["expand_ci"],3),
                        f(z["delta"],3)+" "+ci(z["delta_ci"],3)])
    lines += table(["完全共同的 B 类根","根数","仅解除参考限制","随后增加搜索覆盖","前者减后者，95% 区间 HP/根"],
                   matched)
    causes=[]
    for panel in ("representative","targeted","reference"):
        for stop in ("unknown_draw","mechanism_rng","budget","budget_pending","native_error","exception","illegal","no_legal"):
            source=stats["comparisons"].get(f"{panel}/reference_stop/{stop}/D_reference_only")
            if not source: continue
            causes.append([panels[panel],stop,f"{source['n']}/{source['eligible']}",
                           f(source.get("gain"),3)+" "+ci(source.get("ci"),3),
                           str(source.get("rescue","—"))+" / "+str(source.get("added","—"))])
    if causes:
        lines += table(["面板","B 参考停止原因","通过复评/适用","解除参考门槛独立减损","救回／新增死亡"],causes)
    lines += ["先在原集合选，再在独立样本评估，扩大预算另计增量。"
              "专门 B 类面板以含 B 根的战斗作为抽样入口，不能直接外推到全体查询。"
              "完整 B 类原生候选的公开 C、J-B 分数、合法路线和条件物理带见配对索引。",""]
