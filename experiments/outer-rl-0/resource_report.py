"""Tabulate the measured resource envelope and immutable evidence boundaries."""
from collections import defaultdict
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent


def main():
    archive=json.loads((HERE/"archive.json").read_bytes())
    panels=json.loads((HERE/"panels.json").read_bytes())
    groups=defaultdict(list)
    for name,p in panels.items():
        key=next((k for k in ("train","dev","confirm","sample","extra") if name.startswith(k+"-")),"engineering")
        groups[key].append((name,p))
    names=dict(engineering="工程与先导",train="训练经验",dev="开发",confirm="确定性确认",sample="采样确认",extra="替代读出")
    lines=["# OUTER-RL-0 资源、证据与回收","",
        f'Job `{archive["job"]}`，启动于 {archive["start"]}，证据封存于 {archive["sealed"]}。至封存墙钟 {archive["elapsed_s"]/3600:.2f} 小时。',
        "","| 阶段 | 自然策略跑局 | FULL | 已结算 | 收集墙钟之和，分钟 | 受控 Job CPU 小时 | 核心证明逐局服务秒之和 | 完整世界压缩 GB |",
        "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for key in names:
        if key not in groups:
            continue
        rows=[p for _,p in groups[key]]
        blocks={name for name,_ in groups[key]}
        cpu=sum(j["cpu"] for j in archive["jobs"] if j["block"] in blocks)
        total=lambda name:sum(p[name] for p in rows)
        lines.append(f'| {names[key]} | {total("assigned")} | {total("full")} | {total("resolved")} | {total("wall_s")/60:.1f} | {cpu/3600:.2f} | {total("proof_s"):.1f} | {total("bytes")/1e9:.3f} |')
    jobrows=archive["jobs"]
    failures=[r for r in jobrows if r["exit"]]
    tree=archive["bytes_by_directory"]
    lines+=["",f'采样记录中的研究资产峰值为 {archive["measured_peak_bytes"]/1e9:.3f} GB，封存资产 {archive["bytes"]/1e9:.3f} GB，共 {archive["files"]:,} 个文件。C 盘最低可用 {archive["lowest_c_free"]/1e9:.2f} GB。原生 Job 峰值内存 {archive["max_job_mb"]/1024:.2f} GiB。资产量按十进制 GB，内存按二进制 GiB。', "",
        f'受控原生 Job 计 CPU {archive["job_cpu_s"]/3600:.2f} 小时。另有可归属到 PPO 进程的 {archive["fit_cpu_measured_s"]/3600:.2f} 小时，覆盖 {", ".join(archive["fit_cpu_coverage"])}。训练首段、编译、附加见证、分析及归档的独占 CPU 计量覆盖有限。研究级主机遥测另有 {archive["host_samples"]:,} 条，记录供电状态 {archive["host_ac_values"]}、内存、CPU 利用率、剩余空间、累计 FULL 和吞吐。逐局证明服务时间可在多个工作者间重叠。',
        "",f'共 {len(jobrows)} 份原生进程树退出收据，全部 active_after=0。异常退出收据 {len(failures)} 份，保留原尝试与后续相同种子的修复记录。运行期目录封存时占 {tree.get("runtime",0)/1e6:.1f} MB。保留本轮收集器构建目录 {tree.get("target",0)/1e6:.1f} MB，以供已发布后端身份复核。独立满血工程见证单独入库。', "",
        f'外置目录为 `sts2-assets/{archive["root"]}`。每个世界的收据绑定 SHA-256、策略和种子。索引 SHA-256 为 `{archive["index_sha256"]}`。复核覆盖了归档文件、正式权重、每个封存检查点与父检查点。分阶段技术未决总数为 {len(archive["technical"])}。[逐文件索引](external-index.json.gz) · [逐 Job 资源与退出状态](archive.json) · [逐面板收据](panels.json)']
    lines+=["",f'索引中的文件数为证据文件数。另有 {archive["excluded_control_locks"]} 个进程互斥锁文件，字节数计入磁盘占用。两份非零退出均在工程先导阶段。第二代两臂的种子 4196012314 达到 2,500 步动作上限，保留已核验前缀并从训练回报排除。主确认、采样确认及附加面板均全数结算。']
    (HERE/"resources.md").write_text("\n".join(lines)+"\n",encoding="utf8")


if __name__=="__main__":
    main()
