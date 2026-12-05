"""Render the report from measured runs and byte/content-certified experience only."""
from statistics import median
import sys

from fast1_paths import ARMS, OUT, REPO
from evidence import acceptance, collect, quantile, read
from report_sections import batch_section,secondary
from plot_curves import graph
from compact_report import section as compact_section


def interval(xs, digits=1):
    return '缺测' if not xs else f'{min(xs):.{digits}f}–{max(xs):.{digits}f}'


def table(head, rows):
    return ['| '+' | '.join(head)+' |','| '+' | '.join(['---']*len(head))+' |',
            *['| '+' | '.join(map(str,row))+' |' for row in rows],'']


def results(reuse):
    cert=collect(reuse)
    mode='warm-proof' if reuse else 'optimized'
    phase='reuse' if reuse else 'formal'
    summary=cert['phases'][phase]['summary']
    def point(arm,n,m,temp='warm'):
        return summary[f'{arm}/{n}/{m}'][temp]
    def ratio(arm,n):
        return point(arm,n,mode)['worlds_s']/point(arm,n,'original')['worlds_s']
    graph(summary,mode)
    outlink='../experiments/m1-infra-fast-1/'+OUT.name
    L=['# M1-INFRA-FAST-1　开放搜索与跨工作器 C 评价','',
       '首轮优化在 32 个新开发世界上使用同样的经验写盘和独立原生回放。16 通道暖态中，'
       +'、'.join(f'{a} 达到 {point(a,16,mode)["worlds_s"]:.2f} 幕/秒（原版的 {ratio(a,16):.2f}×）' for a in ARMS)
       +'。三个预算均通过公开输入、分数、部署及物理结果的逐项验收。跨菜单 FP32 服务已实现，CPU、GPU 两个合批后端均在开发样本中改选。正式加速使用原逐菜单 FP32 C。','',
       '## 冻结合同与时间口径','',
       '基点 3565da2，v0.113.0 铁甲战士 A10 第一幕。A32 使用原 REP-12A.1 默认开放搜索，O64/O96 使用冻结 REP-12F 收集器的普通开放搜索。'
       '预算分别为 32、64、96 次原生转移。U5313、旧 C（262,144 场）、B-XL@32000、REP-5、合法动作、随机屏障、候选次序及首个最大值平局规则均沿用原合同。'
       '本轮使用公开投影与本项目权重，只在开发种子及既有 pilot 条件样本上工作。R/F/V 沿用冻结设计。','',
       '世界 4294800000–4294800031。一次完整跑局在死亡或第一幕通关时结束。“幕/秒”计所有终止跑局，“通关/秒”只计 Boss1Clear。'
       '每个配置先从新进程池跑完整面板，再由同一池连续完成暖态面板。两个独立重复反转预算、通道及原版/优化版顺序。'
       '吞吐按两遍总量除以相应总墙钟，P50/P95 合并两遍的逐世界服务时间。冷态整机计时包含 Python 启动、权重载入及第一遍执行。'
       '两种路径都独立原生重放每条物理动作带，每次生产都写入相同内容的压缩经验。吞吐包含这些开销。','',
       '## 首轮优化的整机吞吐','']
    rows=[]
    for a in ARMS:
        for n in (1,8,16):
            old,new=[point(a,n,m) for m in ('original',mode)]
            cold=[point(a,n,m,'cold')['worlds_s'] for m in ('original',mode)]
            rows.append([a,n,f'{cold[0]:.2f} → {cold[1]:.2f}',f'{old["worlds_s"]:.2f} → {new["worlds_s"]:.2f}',
                         f'{ratio(a,n):.2f}×',f'{old["fights_s"]:.2f} → {new["fights_s"]:.2f}',
                         f'{old["clears_s"]:.2f} → {new["clears_s"]:.2f}',interval(new['repeats'],2)])
    L+=table(['预算','通道','冷态 幕/秒 原→优','暖态 幕/秒 原→优','暖态倍数','暖态 战斗/秒 原→优','暖态 通关/秒 原→优','优化暖态两次范围'],rows)
    paired=[]
    for a in ARMS:
        old,new=[point(a,16,m)['repeats'] for m in ('original',mode)]
        ratios=[y/x for x,y in zip(old,new)]
        paired.append([a,*[f'{x:.2f} → {y:.2f}（{y/x:.2f}×）' for x,y in zip(old,new)],
                       f"{sum(v>=1.5 for v in ratios)}/2"])
    L+=['16 通道两个暖态重复分开如下。每项只与同一顺序轮次的原版配对。','']
    L+=table(['预算','正序 幕/秒 原→优','反序 幕/秒 原→优','达到 1.5× 的轮次'],paired)
    L+=['同机反序时各版本的吞吐波动较大。首轮优化在 16 通道的三个预算合并两次均低于 1.5×，单独较快的一遍不足以支持稳定达到该目标。'
        if all(ratio(a,16)<1.5 for a in ARMS) else '稳定性以两次配对的实际范围判断。','']
    L += [f'![持续暖态吞吐和每场 CPU 成本]({outlink}/scaling.png)','',
          '同通道数，以原版 A32 的暖态幕/秒为 1。','']
    L+=table(['通道','优化 O64 / 原 A32','优化 O96 / 原 A32'],
             [[n,*[f"{point(a,n,mode)['worlds_s']/point('A32',n,'original')['worlds_s']:.3f}×" for a in ('O64','O96')]] for n in (1,8,16)])
    L+=['## 延迟、工时和设备','']
    rows=[]
    for a in ARMS:
        for n in (1,8,16):
            old,new=[point(a,n,m) for m in ('original',mode)]
            rows.append([a,n,*[f'{p["p50"]:.2f} / {p["p95"]:.2f}' for p in (old,new)],
                        f'{old["cpu_fight"]:.3f} → {new["cpu_fight"]:.3f}',
                        f'{old["job_cpu_pct"]:.1f} → {new["job_cpu_pct"]:.1f}',
                        f'{old["wall"]:.2f} → {new["wall"]:.2f}'])
    L+=table(['预算','通道','原 P50/P95 秒','优化 P50/P95 秒','CPU 秒/战 原→优','作业 CPU % 原→优','两次暖态总墙钟秒 原→优'],rows)
    ss=[s for pair in summary.values() for p in pair.values() for s in p['sensors']]
    vals=lambda k:[x for s in ss for x in s[k]]
    L += [f'i5-13500H（16 逻辑处理器）、RTX 4050 Laptop。上表 CPU 为整个 Job 的 CPU 秒除以墙钟和 16。'
          f'本组正式区间内，系统 CPU 相邻采样点均值范围为 {interval(vals("system_cpu_pct"))}%，'
          f'可用内存 {interval([v/1024 for v in vals("system_available_ram_mb")])} GiB，'
          f'GPU 利用率 {interval(vals("gpu_pct"),0)}%，显存 {interval(vals("gpu_used_mb"),0)} MiB。'
          f'守卫存续期间 Job 峰值提交内存最高 {max(s["peak_job_commit_mb"] for s in ss)/1024:.2f} GiB。'
          '设备采样约每 3 秒一次，短暖态配置的区间内可能没有采样点。按配置的实测值、冷态延迟与 CPU、两次原始墙钟见曲线账本。'
          f' [完整曲线及资源样本]({outlink}/verified-curves.json)','']
    L+=['## 一致性验收','']
    rows=[]
    for a in ARMS:
        v=cert['accepted'][mode][a]['counts']
        raw=read(OUT/f'accept-{a}-8-optimized-0-32.json')['batches'][0]['rows']
        actor=sum(r['clock']['open_actor_checks'] for r in raw)
        logits=sum(r['clock']['open_logits_checked'] for r in raw)
        rows.append([a,v['worlds'],v['fights'],v['queries'],v['scores'],v['tied_pairs'],v['deployed'],v['transitions'],v['decisions'],f'{actor:,} / {logits:,}'])
    L+=table(['预算','世界','实战','菜单','逐项 C 分数','合格候选平局对','部署菜单','原生转移','物理步','U5313 分支/逐位 logits'],rows)
    L += ['每个世界独立保存全部公开 IPC 输入与回答、候选身份/动作序列、每项 FP32 评分、部署或仅评分标志、原生预算统计、物理动作及结算和独立原生证明。'
          '剔除计时字段后，原版与优化版的规范化 JSON 字节相同。每个有分数的菜单另外按冻结准入规则重新排序并检查首位及平局。'
          f'主曲线的 {cert["phases"][phase]["experience_checks"]["complete_experiences"]:,} 条落盘生产经验逐份与同世界原版比较通过。'
          '这是固定开发面板的逐项核验，未用于能力胜率估计。','']
    L+=native_section(cert,mode,outlink)
    L+=sustained(outlink)
    extra,headline=compact_section(outlink,table)
    first_matrix=L.index('## 首轮优化的整机吞吐')
    L[first_matrix:first_matrix]=extra
    if headline:
        L[2:2]=[headline+' 三个预算均沿用原版逐菜单 CPU 评价。详见[紧凑版冷暖对照与分解](#追加实验中的公开卡牌压缩)。','']
    L+=batch_section(outlink,table)
    L+=secondary(outlink,table)
    L+=['## 复现与归档','',
         '正式等语义生产入口为 `measure produce`。指定 A32、O64 或 O96 即使用对应冻结预算、紧凑原生搜索、逐菜单旧 C 和独立原生重放。'
         '生产包内同时保留实际物理带与核验回执。共享批量 C 服务使用单独的研究入口。','',
         '先用固定编号以外的新运行目录编译，再运行逐项验收、条件续战和计时矩阵。所有研究工作器在 Windows Job Object 内启动，'
         '每个作业的绝对截止覆盖原生子进程、CPU/GPU 服务与独立回放。首轮 90 分钟，用户追加 30 分钟，已启动作业保留较早截止。停机时以 Windows 内核返回的活跃数核对回收。'
         f' [复现命令与路径](../experiments/m1-infra-fast-1/README.md) · [资产与回收总账]({outlink}/archive.json) · [12H 十例入口](../experiments/m1-rep-12h-night/failure-review.md) · [七个原生决策现场](../experiments/m1-rep-12h-night/physical-decision-review.md)','']
    target=REPO/'docs/m1-infra-fast-1-results.md'
    target.write_text('\n'.join(L),encoding='utf8')


def native_section(cert,mode,outlink):
    clocks=read(OUT/'layers.json')['records']
    rows=[]
    for arm in ARMS:
        part=[r for r in clocks if r['arm']==arm]
        native=lambda *keys:sum(r['native'][k][1] for r in part for k in keys)/1e9
        py=lambda *keys:sum(r['row']['clock'][k] for r in part for k in keys)/1e9
        rows.append([arm,f'{native("actor_forward"):.3f}',f'{native("board","boundary_project","frame"):.3f}',
                     f'{native("encoding","actor_prepare","graph"):.3f}',f'{py("c_forward_ns"):.3f}',
                     f'{py("c_encode_pack_other_ns"):.3f}',f'{native("rpc_render_write"):.3f}',f'{py("decode_ns","reply_ns"):.3f}',
                     f'{py("search_generation_ns"):.3f}',f'{py("audit_ns"):.3f}'])
    L=['## 开放搜索流水线','',
       '优化收集器持有该通道的冻结权重，每个世界重新创建原生状态和策略会话。搜索分支将刚产生的 Frame 与它所属的实际 Driver 一起传给后继，'
       '沿用原生 step 的物理键与合法菜单核对。候选的物理状态比较、去重顺序和随机屏障仍经过原逻辑。'
       '原生请求用借用字段直接序列化，已发出的完整候选由通道按查询顺序回填到回放日志。未发送的菜单原样随原生结果返回。'
       '收集专用构建去除仅服务旧微基准的全局分配原子计数。','',
       'U5313 的冻结 R3 战斗头在 ρ=0 时，分支排序只读取独立实体行和局部记忆的动作 logits。'
       '该入口跳过仅服务 critic、概率或其他输出的计算，保留产生 logits 的 FP32 运算、行顺序及排序。'
       '实际模型的常规调用仍使用完整前向。验收构建为同一公开输入交替测量完整与专用前向，并逐个比较浮点位。','']
    timing=[]
    for a in ARMS:
        rs=read(OUT/f'accept-{a}-8-optimized-0-32.json')['batches'][0]['rows']
        t=lambda k:sum(r['clock'][k] for r in rs)/1e9
        micro=[r for r in read(OUT/'transport-micro.json') if r['arm']==a]
        sizes=[sum(r['bytes'][i] for r in micro)/2**20 for i in (0,1)]
        dec=[sum(median(r['decode_ns'][i]) for r in micro)/1e6 for i in (0,1)]
        timing.append([a,f'{t("actor_reference_ns"):.2f} → {t("actor_fast_ns"):.2f}',
                       f'{t("actor_reference_ns")/t("actor_fast_ns"):.2f}×',
                       f'{sizes[0]:.2f} → {sizes[1]:.2f}',f'{dec[0]:.1f} → {dec[1]:.1f}'])
    L+=table(['预算','配对 U5313 分支累计秒 原→优','前向倍数','8 世界菜单日志 MiB 原→紧凑','解码与回填累计 ms 原→紧凑'],timing)
    if (OUT/'ablation-A32-16-pre-actor-1.json').exists():
        throughput=[]
        for m in ('pre-actor','optimized'):
            ds=[read(OUT/f'ablation-A32-16-{m}-{i}.json')['batches'][1] for i in (0,1)]
            throughput.append(sum(len(d['rows']) for d in ds)/sum(d['wall'] for d in ds))
        L += [f'在相同帧复用、传输、常驻搜索和独立核验之上，单独替换分支前向，A32 16 通道反序两遍暖态从 '
              f'{throughput[0]:.2f} 到 {throughput[1]:.2f} 幕/秒（{throughput[1]/throughput[0]:.3f}×）。'
              '两版的每份经验都与原版相同。','']
    L+=['就绪队列和模型常驻新增了通道内状态、进程生命周期管理及候选回填。每个未完成请求绑定自己的工作器与候选序号，'
        'Frame 复用只发生在同一个原生分支。正式 CPU C 的公开行表仍归该模型及其通道所有，保留每个实例、位置、完整公开牌组与原张量形状。'
        '流水线总收益以整机曲线为准，分项计时覆盖范围有交叠。','',
        '在前四个新世界上复用 FAST-0 原生插桩二进制，按相应预算运行，与各自冻结臂核对分数摘要、转移数、动作带和重放。下表均为四世界累计秒。','']
    L+=table(['预算','原生 Actor 前向','公开投影/帧','实体/打包/图','C 前向','C 编码与打包','原生请求写出','Python 解码/回复','搜索生成','独立核验¹'],rows)
    L += [f'¹ 核验列含物理经验整理。原生 Actor 含常规战斗与局外策略调用，分支专用 U5313 的对照在上一表。'
          '搜索生成包含其内部投影、组织和推理，管道读等待包含对端计算。各列不可相加。'
          f' [互斥原生区间与 Python 计时]({outlink}/layers.json) · [重复日志编码微测]({outlink}/transport-micro.json)','']
    L += ['按正式逐世界记录统计的真实菜单和 C 张量形状如下。菜单大小包含空菜单和单候选，前向行数只含需要网络的非终局候选。','']
    rows=[]
    for arm in ARMS:
        rs=read(OUT/f'accept-{arm}-8-original-0-32.json')['batches'][0]['rows']
        menus=[int(k) for r in rs for k,n in r['menu_sizes'].items() for _ in range(n)]
        shapes=[(n,w,g) for r in rs for n,w,g,count in r['shapes'] for _ in range(count)]
        stats=lambda vs:f'{quantile(vs,.5):.0f} / {quantile(vs,.95):.0f} / {max(vs)}'
        rows.append([arm,stats(menus),stats([z[0] for z in shapes]),stats([z[1] for z in shapes]),stats([z[2] for z in shapes])])
    L+=table(['预算','菜单 P50/P95/max','前向候选行','实体宽度','玩家与敌方分组数'],rows)
    L+=['16 通道优化版正式暖态中，每条通道独立累计处理一个世界的阶段用时如下。生成时间覆盖原生投影、U5313 和搜索组织。总收集另含实际执行、局外策略与同步 C。','']
    stages=[]
    phase='formal' if mode=='optimized' else 'reuse'
    for a in ARMS:
        stat=cert['phases'][phase]['summary'][f'{a}/16/{mode}']['warm']
        clk=stat['clock']
        ms=lambda k:clk[k]/stat['worlds']/1e6
        stages.append([a,*[f'{ms(k):.1f}' for k in ('native_collect_wall_ns','search_generation_ns','c_forward_ns',
                                  'c_encode_pack_other_ns','audit_ns','archive_ns')]])
    L+=table(['预算','收集总计 ms/幕','其中搜索生成','其中 C 前向','其中 C 编码等','独立核验','压缩写盘'],stages)
    return L


def sustained(link):
    micro=OUT/'proof-micro.json'
    if not micro.exists():
        return []
    records=read(micro)
    duration=lambda k:sum(r['wall'] for r in records if r['mode']==k)
    L=['## 常驻独立核验及连续暖态','',
       f'冻结的独立核验器原有 worker 协议允许在同一进程中从种子重建新世界，只接收实际物理动作带。'
       f'12 条不同动作带各做两轮反序核验，逐次比较完整回执。新建进程累计 {duration("fresh"):.3f} 秒，'
       f'常驻累计 {duration("warm"):.3f} 秒。每通道增加一个独立核验进程及工作目录。 [逐带微测]({link}/proof-micro.json)','']
    if all((OUT/f'accept-proof-{a}-8-warm-proof-0-32.json').exists() for a in ARMS):
        checks=acceptance('warm-proof')
        L += [f'常驻核验的三个预算共 {sum(r["counts"]["worlds"] for r in checks.values())} 个世界也通过完整公开输入、评分、物理动作、结算及独立回执的逐字节对照。','']
        observed=[]
        for a in ARMS:
            before=read(OUT/f'accept-{a}-8-optimized-0-32.json')['batches'][0]
            after=read(OUT/f'accept-proof-{a}-8-warm-proof-0-32.json')['batches'][0]
            audit=lambda b:sum(r['clock']['audit_ns'] for r in b['rows'])/1e9
            observed.append([a,f"{before['wall']:.2f} → {after['wall']:.2f}",
                             f"{audit(before):.2f} → {audit(after):.2f}"])
        L += ['8 通道验收作业还记录了仅更换核验进程生命周期后的端到端墙钟。两组都从冷态生成完整见证，各运行一次，测量时间不同。正式生产速度采用上面的正反序矩阵。','']
        L += table(['预算','32 幕墙钟秒 新建→常驻','通道累计核验秒 新建→常驻'],observed)
    rows=[]
    rates={}
    for arm in ARMS:
        for mode,label in [('original','原版'),('optimized','首轮优化'),('warm-proof','首轮优化＋常驻核验'),('compact','紧凑版＋常驻核验')]:
            files=[OUT/f'sustained-{arm}-{mode}-{rep}.json' for rep in (0,1)]
            if not all(p.exists() for p in files):
                continue
            ds=[read(p) for p in files]
            batches=[b for d in ds for b in d['batches'][1:]]
            wall=sum(b['wall'] for b in batches)
            n=sum(len(b['rows']) for b in batches)
            rate=n/wall
            rates[arm,mode]=rate
            rows.append([arm,label,n,f'{rate:.2f}',interval([len(b["rows"])/b["wall"] for b in batches],2),
                         f'{sum(b["cpu"] for b in batches)/n:.3f}',sum(d['compared_experiences'] for d in ds)])
    if rows:
        L+=['另在 16 通道按预算和版本正反序重复。表中只汇总暖态吞吐，经验核对数含两次冷启动，每遍 32 幕。','']
        L+=table(['预算','版本','暖态幕数','幕/秒','各遍范围','CPU 秒/幕','逐份已核对经验'],rows)
        for arm in ARMS:
            if all((arm,k) in rates for k in ('optimized','warm-proof','compact')):
                L += [f"{arm} 在首轮优化上加入常驻独立核验后，暖态吞吐为此前的 {rates[arm,'warm-proof']/rates[arm,'optimized']:.2f}×。"
                      f"保留常驻核验再启用紧凑搜索后，达到常驻核验单项的 {rates[arm,'compact']/rates[arm,'warm-proof']:.2f}×。",'']
    if all(key in rates for key in [('A32','original'),('O64','warm-proof'),('O96','warm-proof')]):
        L+=['同组原版 A32 为基准，常驻独立核验的 O64、O96 分别达到 '
            + '、'.join(f'{rates[a,"warm-proof"]/rates["A32","original"]:.3f}×' for a in ('O64','O96'))+'。','']
    return L


if __name__=='__main__':
    results('--reuse' in sys.argv)
