"""Create the paired comparison and cost tables directly from the frozen evidence."""
from base import *
import numpy as np
from roots import load
from finish_plan import COMPARISON,PAUSED

def main():
    results=read(OUT/"analysis.json")
    locks=read(OUT/"locked.json")
    common=read(OUT/"archives.json")["common"]
    migration=read(OUT/"migration.json")
    qual=read(OUT/"qualification.json")
    revision=read(OUT/"revised-plan.json")
    shared=read(OUT/"shared-decisions-summary.json")
    out=[]
    def item(x=""):out.append(x)
    def table(cols,rows):
        item();item("| "+" | ".join(cols)+" |");item("|"+"|".join("---" for k in cols)+"|")
        for row in rows:item("| "+" | ".join(map(str,row))+" |")
        item()
    pct=lambda x:f"{100*x:.1f}%"
    def ci(x,percent=False):
        m=100 if percent else 1
        return f"{m*x[0]:+.2f} [{m*x[1]:+.2f}, {m*x[2]:+.2f}]"
    item("# REP-6B 独立战术学习结果")
    item();item("冻结起点为 `060fcfb`。等墙钟候选是每臂 1,800 秒内最后一次完整更新。R0 与 R3 在独立自然战斗和相同冻结 REP-5 局外策略上做配对比较。R1、R2 按修订安排暂停。")
    end=results["R3"]["vs_r0"];equal=results["R3"]["common_vs_r0"]
    item();item(f"R3 在共同有效决策点比 R0 多保留 {equal['hp'][0]:.2f} 点结算 HP（按自然世界配对的 95% 区间 {equal['hp'][1]:.2f} 至 {equal['hp'][2]:.2f}）。等墙钟终点的通过率差为 {100*end['win'][0]:+.2f} 个百分点，结算 HP 差为 {end['hp'][0]:+.2f}，两项区间均跨零。完整 A10 新开局也未显示稳定的推进差异。")
    item();item("独立入场菜单中有 10 个可认证的受限组合斩杀正例。R0 和 R3 都没有识别出其中任何一个；两臂在该任务上的表面准确率主要反映负例占比。")
    item();item("## 训练预算和旧通路退出")
    item();item("两臂的暂停点仅用于记录进度和恢复。R0 全程受限组合标签覆盖 2,545 / 6,976,428 个候选实例（0.03648%），据此取消了其余两臂的后续预算。")
    table(["暂停臂","完整更新","有效决策","已用秒","取消秒"],[
      [a,locks[a]["step"],f"{locks[a]['step']*4096:,}",f"{locks[a]['seconds']:.3f}",f"{revision['cancelled_seconds'][a]:.3f}"] for a in PAUSED])
    table(["臂","墙钟秒","完整更新","有效决策","ρ=0 采样决策","有效决策/秒","最大重放误差"],[
        [a,f"{locks[a]['seconds']:.2f}",r["updates"],f"{r['effective']:,}",f"{r['independent']:,}" if r["independent"] is not None else "对照",f"{r['rate']:.1f}",f"{r['parity']:.2e}"] for a in COMPARISON for r in [results[a]["learning"]]])
    item(f"共同能力点为第 {common} 次更新，即 {common*4096:,} 个有效决策。退出起点为 49,152 个决策，终点为 393,216 个决策。R0 前 13 次更新和 100.594 秒已计入。进入第 14 次更新的臂加入了经过重放的第三幕 Boss 根。")
    dev=read(OUT/"development-curve.json")
    curve=[]
    for milestone in (0,12,48,96,common,"终点"):
        row=[milestone]
        for a in COMPARISON:
            step=locks[a]["step"] if milestone=="终点" else milestone
            point=dev[f"{a}/{step}"]
            row.append(f"{point['rho']:.3f} / {pct(point['rate'])} / {point['hp']:.1f}")
        curve.append(row)
    table(["更新数 · ρ / 开发通过率 / 全体 HP",*COMPARISON],curve)
    evidence=load(OUT/"R3"/"ledger.json.gz")
    points=list(range(0,121,12))
    rho_values=[1. if step==0 else evidence[step-1]["next_rho"] for step in points if step<=len(evidence)]
    item("R3 每个完整更新落盘后，下一代采集实际使用的旧通路系数如下。")
    item();item("```mermaid");item("xychart-beta")
    item('    x-axis "已完成 PPO 更新" ['+", ".join(str(step) for step in points[:len(rho_values)])+"]")
    item('    y-axis "旧通路系数 ρ" 0 --> 1')
    item("    line ["+", ".join(f"{v:.4f}" for v in rho_values)+"]");item("```")
    item();item("## 三阶段初始能力")
    table(["R0 阶段","自然战斗数","通过率","全体平均结算 HP","胜局平均战损","平均耗药"],[[k,r["n"],pct(r["rate"]),f"{r['hp']:.2f}",f"{r['winning_loss']:.2f}",f"{r['potions']:.2f}"] for k,r in [(k,migration["R0/"+k]) for k in ("original","local","upgrade")]])
    item("四臂原函数阶段在这批开发根的逐步轨迹摘要均与 REP-5 相同。局部屏蔽及新输入的计量使用同一批根，逐臂逐根结果随附。")
    item();item("## 独立战斗面板")
    table(["模型","战斗数","胜场","通过率","全体平均结算 HP","胜局平均战损","平均耗药"],[
      [a,r["n"],r["wins"],pct(r["rate"]),f"{r['hp']:.2f}",f"{r['winning_loss']:.2f}",f"{r['potions']:.2f}"] for a in results for r in [results[a]["panel"]["all"]]])
    worlds=results["REP5"]["panel"]["all"]["worlds"]
    item(f"死亡结算 HP 计零。面板来自 {worlds} 个自然世界，按遭遇覆盖取样，稀有 Boss 另行富集；通过率对应这份固定面板。区间按世界整簇配对重抽样 2,000 次，单位分别为百分点和 HP。")
    table(["臂","对 REP-5 的通过率差 [95% 区间]","对 REP-5 的 HP 差","对 R0 的通过率差","对 R0 的 HP 差"],[
      [a,ci(r["vs_rep5"]["win"],True),ci(r["vs_rep5"]["hp"]),ci(r["vs_r0"]["win"],True),ci(r["vs_r0"]["hp"])] for a in COMPARISON for r in [results[a]]])
    table(["共同有效决策","通过率","全体 HP","对 R0 的通过率差 [95% 区间]","对 R0 的 HP 差"],[
      [a,pct(r["common"]["all"]["rate"]),f"{r['common']['all']['hp']:.2f}",ci(r["common_vs_r0"]["win"],True),ci(r["common_vs_r0"]["hp"])] for a in COMPARISON for r in [results[a]]])
    item("### 分幕及 Boss")
    table(["分层","根数"]+list(results),[[k,results["REP5"]["panel"]["strata"][k]["n"]]+[f"{pct(results[a]['panel']['strata'][k]['rate'])} / {results[a]['panel']['strata'][k]['hp']:.1f}" for a in results] for k in results["REP5"]["panel"]["strata"]])
    item("每格依次为通过率和包括死亡的平均 HP。晚期 Boss 的独立世界数和根数很小，同一世界自然续局的多种入场状态相关。分层明细在分析账本中。")
    item();item(f"共同经验另按完全相同的决策局面核验。在 {shared['roots']} 个预定根上重放冻结 REP-5 的原生动作带，逐步核对公开棋盘、物理菜单和结局。共 {shared['steps']:,} 步，其中 {shared['multi']:,} 步存在多个合法候选。R0 与 R3 的贪心选择在其中 {pct(shared['greedy_agreement'])} 的局面一致，动作分布的平均总变差距离为 {shared['total_variation']:.3f}。这项数据衡量策略分歧，胜负来自前面的自由决策面板。")
    item();item("## A10 NoSL 新开局")
    for mode,name in [("False","贪心策略"),("True","采样策略")]:
        item();item("### "+name)
        table(["组合","局数","通关","均层","配对层数差 [95% 区间]","到第二/三幕","Boss 1–4 通过/遭遇","胜战平均战损"],[
          [a,r["n"],r["full_wins"],f"{r['floor']:.2f}",ci(r["paired"]["floor"]),f"{r['act2']} / {r['act3']}",
           "，".join(f"{passed}/{seen}" for seen,passed in r["boss"]),f"{r['winning_combat_loss']:.2f}"] for a in results for r in [results[a]["full"][mode]]])
        item("R3 相对 R0 的配对平均楼层差及 95% 区间为 "+ci(results["R3"]["full"][mode]["vs_r0"]["floor"])+"。")
    item("这些新开局均使用冻结的 REP-5 局外决策。战损按相邻战斗入场与结算 HP 的差计算，包含引擎在胜利结算时已经触发的回复。每个成功通关的物理动作带均重新执行核对。")
    item();item("## 课程与性能账本")
    table(["臂","根抽取 / 不同根","重复率","不同世界 / 公开构筑指纹","第三幕两 Boss 抽取","采集 / 学习 / 发布秒","已知下一意图"],[
      [a,f"{r['roots']} / {r['distinct_roots']}",pct(r["root_repeat"]),f"{r['worlds']} / {r['builds']}",
       f"{r['strata']['3/boss3']} / {r['strata']['3/boss4']}",f"{r['cost']['collect_s']:.0f} / {r['cost']['learn_s']:.0f} / {r['cost']['publish_s']:.0f}",
       pct(r["forecast"][0]/sum(r["forecast"]))] for a in COMPARISON for r in [results[a]["learning"]]])
    donor=read(OUT/"donor.json");rare=read(OUT/"rare-donor.json");late=read(OUT/"late-donor.json")
    item(f"冻结策略在 512 个新训练世界生成 {donor['train-extra']['roots']} 根，用时 {donor['train-extra']['seconds']:.1f} 秒。稀有训练根使用 {rare['attempts']:,} 次内部续局和 {rare['seconds']:.1f} 秒，接纳 {qual['validated']} 个独立于原始入场签名的合法根。确认根生成的首批和扩充批分别用时 {donor['confirm-roots']['seconds']:.1f}、{late['seconds']:.1f} 秒，最终 Boss 确认另进行了 {qual['confirm_donor_waves']*48:,} 次续局。根生成单列在正式 PPO 墙钟之外。")
    table(["臂","第三幕第一 Boss 最后出现的更新","最终 Boss 最后出现的更新","用满 64 次的新增最终 Boss 根 / 96"],[
        [a,r["last_update_per_stratum"]["3/boss3"],r["last_update_per_stratum"]["3/boss4"],r["saturated"].get("3/boss4",0)] for a in COMPARISON for r in [results[a]["learning"]]])
    item();item("## 机制辅助与历史战术案例")
    table(["臂","训练候选实例","受限组合标签","正例","覆盖率"],[
        [a,f"{c['candidates']:,}",f"{c['known']:,}",c["positive"],f"{100*c['known']/c['candidates']:.5f}%"] for a in COMPARISON for c in [results[a]["learning"]["combination"]]])
    item();item("在每个独立根的同一个入场菜单测量所有可认证候选。连续量以下按原始 HP、格挡或能量给出 MAE，二元量给出已知候选上的准确率。覆盖率以剪枝后策略可选的全部合法候选为分母。")
    names=["目标伤害","格挡","剩余能量","直接击杀","后续打击总伤害","受限组合击杀"]
    rows=[]
    for k,label in enumerate(names):
        cells=[]
        for a in COMPARISON:
            n,err,correct,pos,tp,fp,count=results[a]["aux"]["totals"][0][k]
            val=(pct(correct/n) if k in (3,5) else f"{err/n*[32,32,5,1,32,1][k]:.2f}") if n else "未知"
            cells.append(val)
        n,_,_,pos,_,_,count=results["R0"]["aux"]["totals"][0][k]
        rows.append([label,f"{int(n)}/{int(count)}",int(pos) if k in (3,5) else "—",*cells])
    table(["目标","已知/合法","正例数",*COMPARISON],rows)
    table(["稀有分类任务","臂","真正例","假正例","正例总数","召回率"],[
        [names[k],a,int(tp),int(fp),int(pos),pct(tp/pos) if pos else "无正例"] for k in (3,5) for a in COMPARISON
        for _,_,_,pos,tp,fp,_ in [results[a]["aux"]["totals"][0][k]]])
    item("候选列覆盖取决于规则支持，二元头的真阳性、假阳性和正例分母单独归档。受限组合的负例只覆盖剩余一费基础打击。")
    table(["臂","平均加权机制损失","首步辅助头梯度","首步 KV 梯度","首步写入梯度"],[
       [a,f"{results[a]['learning']['mean_mech_loss']:.5f}",f"{z['mechanism_aux.weight']:.4g}",f"{z['memory.kv.weight']:.4g}" if "memory.kv.weight" in z else "—",f"{z['memory.write.weight']:.4g}" if "memory.write.weight" in z else "—"] for a in COMPARISON for z in [read(OUT/"engineering.json")["smoke"][a][0]["ppo"]["mechanisms"]["gradient"]]])
    table(["冻结案例","REP-5","R0","R3"],[[key]+[f"{'胜' if r['win'] else '负'} / {r['hp']} HP" for a in results for r in [results[a]["cases"][i]]] for i,key in enumerate([c["id"] for c in results["REP5"]["cases"]])])
    item("案例归档含逐步合法菜单、物理动作、预测和公开棋盘，分析文件另列前十步实际选择。开发曲线和恢复说明见下列交付。")
    item();item("## 证据与恢复")
    item();item("网络、冻结、课程、机制掩码及公开边界见[研究合同](m1-rep-6b-contract.md)。[归档索引](../experiments/m1-rep-6b/archives.json)列出完整优化器、EMA、随机数、课程曝光和进度，以及各臂留存的全部正式检查点；相同内容按 SHA-256 共用归档。[分析账本](../experiments/m1-rep-6b/analysis.json)、[开发曲线](../experiments/m1-rep-6b/development-curve.json)、[工程验收](../experiments/m1-rep-6b/engineering.json)及[跨后端检查](../experiments/m1-rep-6b/cross.json)给出底层计数和误差。")
    item();item("在项目工作区根目录执行以下命令可将一个等墙钟终点还原到新目录，完成在线部署校验。")
    item();item("```powershell");item(".\\rep3e-build\\venv\\Scripts\\python.exe -B sts2-rep/engine/TacticalBattle/restore.py R3 latest rep6b-work/recovered-R3");item("```")
    (HERE.parents[1]/"docs/m1-rep-6b-results.md").write_text("\n".join(out)+"\n",encoding="utf8")
if __name__=="__main__":main()
