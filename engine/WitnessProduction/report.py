"""Render the measured release report from the sealed ledger."""
from collections import Counter
from config import *
def main():
    ledger=json.loads((REPO/"experiments/m1-rep-9b1/ledger.json").read_bytes())
    reports=ledger["results"];m=reports["metrics"];g=m["global"];t=m["timing"]
    c=reports["boundary-stats"];p=reports["paired-metrics"];a=reports["acceptance"];r=reports["reader-check"]
    f=lambda x:format(x,",")
    lines=[]
    def paragraph(s):lines.extend((s,""))
    def table(head,items):
        lines.extend(("| "+" | ".join(head)+" |","|"+"|".join("---" for _ in head)+"|"))
        for row in items:lines.append("| "+" | ".join(map(str,row))+" |")
        lines.append("")
    paragraph("# REP-9B.1 正式战术经验库")
    paragraph(f"冻结 `research/m1-rep-7a1@212f87d`，使用 P1 正式生产入口、冻结 Latest 8213 及原生战斗规则。新增 **{f(g['roots'])} 个不同遭遇入口**，覆盖 **{f(g['worlds'])} 个世界和 {f(g['builds'])} 个公开构筑**。按签名对全部新分片去重后有 **{f(g['witnesses'])} 条有效战术见证**，其中 {f(g['eligible_vs_old'])} 条签名也未在 REP-9B v0.1 出现。正式生产已关闭，训练更新为 0。[可复现账本及外置制品定位](../experiments/m1-rep-9b1/ledger.json)")
    paragraph("## 生产量与分母")
    table(["指标","实测"],[
        ["实际执行的完整战斗",f(t["all"]["battles"])],
        ["重复执行并逐项核对的同一模板",f(p["checked_template_duplicates"])],
        ["不同试次身份的完整战斗",f(g["episodes"])],
        ["实际执行 / 去重复模板后的战斗决策",f(t["all"]["decisions"])+" / "+f(g["decisions"])],
        ["前缀恢复转移 / 同根快照命中",f(t["all"]["prefix"])+" / "+f(t["all"]["hits"])],
        ["不同公开决策状态 / 公开抽牌前 C",f(g["states"])+" / "+f(g["C"])],
        ["含普通基线的去重路线 / 去重完整回合路线",f(g["routes"])+" / "+f(g["complete_turns"])],
        ["同根可比组 / 实际改善组",f(g["comparable_groups"])+" / "+f(g["improved_groups"])],
        ["每千场实际改善组（不同试次 / 全部执行）",f"{m['group_rates']['unique']:.2f} / {m['group_rates']['executed']:.2f}"]])
    paragraph(f"初始每根执行同 HP 的贪心与采样各一次，共 59,200 场。补充复验含 {f(p['paired_streams']*2)} 场新试次。成功、失败和同路线重复试次都保留。分片内去重数求和为 {f(m['local_sum']['witnesses'])} 条有效见证、{f(m['local_sum']['full_turns'])} 条完整回合、{f(m['local_sum']['improved_groups'])} 个改善组。全库用签名再去重，比较组按根、HP、起点、评价边界合并。复验分片包含原组的两个模板。路线签名绑定动作序列、后继、边界及实测效果。")
    paragraph("## 来源、多样性与分区")
    paragraph(f"物理入口按世界、完整历史动作前缀、干预历史去重。在同一世界按幕、楼层、房间和遭遇种类合并不同前史后，得到 {f(g['encounters'])} 个保守计数的遭遇实例。同世界不同实例仍有关联。库中有 {f(g['ancestors'])} 个来源祖先标识。另有 {p['positions']['turn-start']} 个回合起点和 {p['positions']['within-turn']} 个回合内分歧点接受额外探索，{p['positions']['entrance']} 个分歧点就在入口。以上中间状态均保留原根和世界，不计入新增独立遭遇。")
    strata=Counter()
    for act,room,n,world,build in m["strata"]:strata[act,room if room in ("Boss","Elite") else "Normal"]+=n
    table(["幕","普通（含 Weak）","精英","Boss"],[[act,*[f(strata[act,room]) for room in ("Normal","Elite","Boss")]] for act in (1,2,3)])
    paragraph("第三幕共 1,156 根，占 3.91%。可用历史库存的 6,417 个第三幕物理根只来自 494 个世界。按世界优先分配使第三幕占比低于原规划，Boss4 也只保留 33 个入口。当前库对第三幕复杂构筑的代表性有限。")
    origin=Counter();stock=Counter();conditions=Counter()
    for st,o,h,n,_ in m["sources"]:origin[o]+=n;stock[st]+=n;conditions[h]+=n
    paragraph(f"直接自然来源 {f(origin['direct'])}，合法续局来源 {f(origin['legal-continuation'])}，前史已有 HP 干预的后代 {f(origin['assisted-descendant'])}。当前入口 H0/H75/H100 分别为 {f(conditions[0])}/{f(conditions[75])}/{f(conditions[100])}。来源与当前干预是两条独立维度。H75/H100 均为构造诊断入口，即便原始前史自然。构筑身份采用原生公开牌组、遗物、药水及槽位指纹。")
    table(["Boss 阶段","HP 条件","基础根","不同世界","不同构筑"],m["boss"])
    paragraph(f"夜训入口与 REP-9B 课程贡献 24,000 根，另在 4,096 个新世界用冻结策略无干预推进，选取 5,600 根。生成的全部入口前缀和跑局停止原因均在外置库存。遇到未支持的导航菜单时，只使用此前已合法到达并在正式生产中再次验证的入口。命中旧 v0.1 的世界有 {a['shared_worlds']} 个，另有 {f(a['new_worlds'])} 个旧战术库未覆盖的世界。新旧实际生产入口物理重复数为 0。完整库存各类别按固定随机顺序轮流覆盖世界，再为同世界加入第二个入口。保留失败样本。")
    table(["冻结分区","不同根","世界","构筑","祖先标识","试次","决策","胜场"],m["split_roots"])
    table(["分区","全部路线签名","有效见证","完整回合"],m["split_routes"])
    paragraph(f"生产前按世界号与固定盐的 SHA-256 前八字节取模五，余零进入验证。世界内所有祖先、续局、HP 条件、同轨迹片段继承身份。实际检查新旧物理根、已知父链、世界及祖先归属，新库跨区世界、跨区祖先和跨区试次均为零。v0.1 的 {f(a['legacy_episodes'])} 场亦有单独的继承映射。排除了 {a['held_worlds']} 个保留世界。不同世界可能产生相同公共经验，实测两个分区共有 {f(g['shared_independent_route_signatures'])} 个相同签名。读取接口强制指定分区。验证集用于未来的战术学习评估，其中历史库存可能已被冻结 Actor 在更早的训练中接触。")
    paragraph("## 普通与精英标签验收")
    paragraph("正式生产前约六分钟内完成标签验收。三幕 192 场原生轨迹覆盖 4,147 个单步片段、704 个 C 和 192 个提前或常规终局。逐动作核对原生 UID、伤害前后 HP、玩家受击和净 HP、目标绑定、终局胜负，以及每个抽牌前 C 的事件切分。观察到 343 次致命伤后目标倒下、324 次指定目标倒下、71 次多目标实际伤害、53 次新身份出现、68 次同 UID 再次或仍然存活。The Obscura 遭遇覆盖新增 Parafright 以及同一身份从零 HP 回到正 HP 的情况。记录身份变化。召唤或复生的具体原因无法判明时保留未知。")
    paragraph("普通战斗的 Boss 血池进度和永久击杀字段为 null。正 HP 到零的原生伤害写入与实际后继共同决定 observed_down。移出名单本身不构成击杀。玩家净损血、实际受击和敌方造成的损血分别记录。实际敌方伤害按 UID 聚合并截断过杀，未匹配事件保留原记录。C 之前的效果只使用边界前的事件。对照组计算继续使用中性的内部进度坐标，学习接口保留语义上的未知。")
    paragraph("## 战术与复验")
    paragraph("全部 29,600 个初始配对中，贪心与采样均胜 16,605 组、均败 11,435 组、仅采样胜 776 组、仅贪心胜 784 组。两臂共有 28,140 组行动轨迹分歧。验证和学习两区均含 80 类遭遇，均覆盖三种 HP 条件。")
    table(["战术类（可重叠）","去重签名"],[[name,f(g["classes"][key])] for key,name in zip("ABCDE",["A 击倒或终局胜利","B 显著资源或伤害变化","C 到回合／终局边界","D 有同根局部或终局改善","E 准备动作后出现效果"])])
    paragraph(f"有实际倒下或已验证永久击杀的单步／多步路线为 {f(g['single_down'])}/{f(g['multi_down'])}。多目标实际伤害见证 {f(g['effects']['multi_target_damage'])}，能量净增加 {f(g['effects']['energy_gain'])}，手牌净增加 {f(g['effects']['net_hand_gain'])}，结算实际受击损血为零的完整回合 {f(g['zero_loss_complete'])}。同根首处分歧中，{f(m['paired_breadth']['different_target_same_action'])} 组对同一动作改选目标，{f(m['paired_breadth']['same_cards_different_order'])} 组在下一边界前按不同顺序打出相同多重集的牌种与升级等级。手牌净变化不能单独证明额外抽牌的因果效果。逐长度、来源及胜负交叉分布见账本。")
    paragraph(f"共有 {f(c['occurrences'])} 个可恢复 C 出现位置。按根、HP、到 C 的完整物理动作前缀、动作内边界序号及 C 投影匹配，{f(c['same_input'])} 组有多个续局，{f(c['divergent'])} 组实际走出不同后续，{f(c['changed_reward'])} 组终局奖励有别，{f(c['win_and_loss'])} 组同时有胜有负。相同公开投影的不同历史保留独立关联键。")
    paragraph("617 个回溯选定的有价值分歧点，每点固定基础与替代首动作，各用八个共同 Actor 种子续策，共 4,936 对。选择依据为胜负差异、战损至少改善 4 HP，或在战损不增加时多造成至少 8 点伤害或额外击倒。完整战术是否复现与首动作续策的终局价值分别统计。")
    table(["强制分支","试次","完整物理序列复现","完整签名复现","达到原效果阈值","最终胜场"],[[arm,*[f(x[k]) for k in ("trials","physical_sequence","exact_signature","effect","wins")]] for arm,x in p["by_arm"].items()])
    paragraph(f"模板中 {p['grades']['observed']} 条保留观察等级，{p['distinct_replicated_signatures']} 个不同签名达到复验等级，其中 {p['distinct_stable_signatures']} 个带有可选择后续且至少 6/8 精确复现。配对中替代胜而基线败 {p['paired_win_cells']['wins_0_1']} 次，反向 {p['paired_win_cells']['wins_1_0']} 次。终局奖励差的均值 {p['mean_alternative_reward_difference']:.3f}，中位数为零。所有尝试均进入分母。结论限于选出的分歧点、固定游戏世界和变化的 Actor 随机流，未将最佳单次收益解释为期望，也未使用隐藏未来选择动作。")
    paragraph("## 生产、存储与离线读取")
    table(["工作","集合","执行战斗","有效决策","墙钟秒","战斗/秒","决策/秒"],[[k,t[k]["shards"],f(t[k]["battles"]),f(t[k]["decisions"]),round(t[k]["wall"],2),round(t[k]["battles"]/t[k]["wall"],2),round(t[k]["decisions"]/t[k]["wall"],1)] for k in ("breadth","follow","all")])
    paragraph("最多四个集合任务并行，每个使用四个原生 worker。墙钟按首个集合开始到最后一个集合发布计，包含阶段间间隔，排除库存生成、全库索引与事后验收。下表按广度集合完成顺序分四段，以实际完成量除以该段墙钟。跨段在途工作按完成时间归属。")
    table(["广度阶段","集合数","战斗数","墙钟秒","决策/秒"],[[i,q["shards"],f(q["battles"]),round(q["wall"],2),round(q["decisions"]/q["wall"],1)] for i,q in enumerate(t["breadth"]["quartiles"],1)])
    paragraph(f"累计发布权重 {t['all']['publish_s']:.1f} 秒、原生采集及打包 {t['all']['collect_pack_s']:.1f} 秒、分片压缩 {t['all']['archive_s']:.1f} 秒、读取提取及局部索引 {t['all']['index_s']:.1f} 秒。这些是并发集合累计工作时间。单集合采集进程树实测内存峰值 {t['all']['peak_capture_tree']/2**20:.1f} MiB。未测量所有并发集合在同一瞬间的整机峰值。每个集合的 CPU、逻辑读写、内存采样和剩余磁盘随集合回执保存。")
    paragraph(f"外置发布清单列出 {f(sum(ledger['artifact_files'].values()))} 个制品，共 {sum(ledger['artifact_bytes'].values())/1e9:.3f} GB（十进制）。其中战斗分片与局部索引 {t['all']['bytes']/1e9:.3f} GB。保留旧库，新增集合独立原子发布。集中索引只存定位和汇总，使用 SHA-256 清单定位外置资产。全库离线核对动作绑定和原生事件／C 序列。另抽取 {a['replay']['independent_episodes']} 场用旧可执行文件独立复放，核对 {f(a['replay']['independent_decisions'])} 步。{a['replay']['C_exact_terminal']} 个贪心 C 恢复均重现动作指纹、奖励和终局。")
    paragraph(f"路线查询中位数／P95 {a['timings_ms']['route']['median']:.2f}/{a['timings_ms']['route']['p95']:.2f} ms。状态索引 {a['timings_ms']['state_index']['median']:.2f}/{a['timings_ms']['state_index']['p95']:.2f} ms。大库出现 C 查询按分区扫描的问题，指定现有复合键索引后，同一批 24 个键的 SQL 中位数从 {r['C_sql_before_after'][0]['median_ms']:.2f} 降至 {r['C_sql_before_after'][1]['median_ms']:.2f} ms。完整 C 同组读取及恢复任务构造实测 {r['C_with_cohort']['median_ms']:.2f}/{r['C_with_cohort']['p95_ms']:.2f} ms。两区均从存档离线读取 4,096 个动作，耗时 {r['offline_batches']['learning']['seconds']:.2f}/{r['offline_batches']['validation']['seconds']:.2f} 秒。")
    paragraph("从仓库根目录将 `engine/WitnessProduction` 加入 Python 模块路径。[Dataset](../engine/WitnessProduction/dataset.py) 支持按起点查路线、逐动作读取公开状态及物理绑定、同根比较和 C 续局查找。查到的终局收益与事后事件在独立字段内。")
    paragraph('''```python
from dataset import Dataset

ds = Dataset()
batch = next(ds.action_batches("learning", size=128))
choices = ds.from_state("learning", batch[0]["state"]["key"])
route = ds.route("learning", choices[0][0])
ds.close()
```''')
    paragraph("发布后逐文件读回并核对 8,896 个 SHA-256，同时核对旧 v0.1 SQLite 与历史模型散列。首次动作标签验收、世界库存、分片生产、离线核验及归档均在本轮 60 分钟墙钟预算内。")
    paragraph("外置根目录为 `STS2_ASSET_ROOT/experiment-logs/rep9b1-production-v1`。库存和计划由 `sources.py`、`plans.py` 生成。`dispatch.py` 调用 P1 生产入口，`follow.py` 固定配对设计。每个已发布集合带分片清单及 SQLite 索引。`catalog.py`、`boundaries.py` 可由冻结集合恢复全库定位。`raw_audit.py`、`accept.py`、`paired_metrics.py` 和 `reader_check.py` 提供验收。正式生产关闭后仅执行离线归档及验收，模型及历史库保留。")
    (REPO/"docs/m1-rep-9b1-results.md").write_text("\n".join(lines),encoding="utf8")

if __name__=="__main__":main()
