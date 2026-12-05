from statistics import mean,median

from fast1_paths import OUT
from evidence import quantile,read


def batch_section(link,table):
    trials=[read(p) for p in sorted((OUT/'micro').glob('*.json'))]
    base=read(OUT/'reference-micro.json')
    L=['## 跨工作器 C 服务','',
       '每个独立战斗只提交已生成的菜单。通道完成原版特征编码后，把本菜单实际用到的实体行和索引压紧，通过专用 Windows 管道发给共享服务。'
       '服务保留候选行顺序、行 0 和终局位置，按实体宽度补齐、重编号并拆回原请求。就绪菜单达到上限、最老请求到期或全部活跃通道已等待时立即发出。'
       '任一批次完成即可返回。两个在途槽允许独立 CUDA stream，复用锁页 CPU 缓冲，异步 H2D、前向、D2H，用事件等待本批完成。'
       '开启分桶时按候选数和实体数的二进制长度分桶，最老菜单优先。所有试验禁用 AMP、CUDA matmul TF32 和 cuDNN TF32。','',
       f'从三种预算各四个新开发世界捕获实际输入，按每文件最多 16 个菜单取出 {base["menus"]} 个进行共同测量。'
       f'紧凑行表逐菜单 CPU 重算与捕获参考逐位一致。保持原候选形状，本地 CPU 逐菜单跑完整组的前向时间中位 {1000*median(base["seconds"]):.1f} ms。'
       '下表的裸服务与带回算遍均由 16 个独立客户端并发。时钟从首请求发出至末请求检查完成，含管道、重编号、传输、结果拆分及诊断。'
       '批量分布含每客户端一个预热请求。原版单菜单数值对照、CPU/设备区间和整机工作负载使用不同计时口径。','']
    rows=[]
    for data in trials:
        name=data['config']
        srv=read(OUT/'service'/(name+'.json'))
        bs=srv['batches']
        passes=[[r for r in data['rows'] if r['rep']==i] for i in (0,1)]
        wall=[(max(r['stop'] for r in s)-min(r['start'] for r in s))/1e6 for s in passes]
        raw,fb=passes
        rows.append([srv['device'],f"{srv['width']} / {srv['wait_us']} / {srv['slots']}"+(' 分桶' if srv['buckets'] else ''),
                     f"{mean(b['menus'] for b in bs):.1f} / {max(b['menus'] for b in bs)}",
                     f"{quantile([n/1000 for b in bs for n in b['queue_ns']],.95):.0f}",
                     f'{wall[0]:.1f} / {wall[1]:.1f}',f"{max(r['max_abs'] for r in raw):.2g}",
                     f"{sum(r['flip'] for r in raw)} / {sum(r['order_changes'] for r in raw)}",
                     f"{sum(r['near'] for r in fb)} / {sum(r['fallback_ns'] for r in fb)/1e6:.0f}"])
    L+=table(['设备','批上限 / 等待 µs / 在途','实批均值/max','队列 P95 µs','裸/含回算 ms','最大绝对误差 HP','改选/候选对排序或平局变化','回算菜单/累计 ms'],rows)
    if (OUT/'score-pairs.json').is_file():
        values=read(OUT/'score-pairs.json')
        for dev,d in values.items():
            ex=d['example']
            L += [f"独立逐项回查 {dev}，同一组 {d['menus']} 个菜单共 {d['scores']} 项评分，"
                  f"{d['unequal']} 个菜单有数值差，{d['flips']} 个首选改变。"
                  +(f"例如 {ex['id']} 第 {ex['step']} 步，参考首选 {ex['reference_choice']}，服务首选 {ex['service_order'][0]}。"
                    if ex else '') ,'']
        L += [f'[逐候选分数、原生路径、终点指纹及排序索引]({link}/score-pairs.json)','']
    L+=['回算阈值取服务新分数中合格前两名相差 ≤0.0001 HP。累计回算时间是并发客户端的区间之和，含 CPU 调度竞争。'
        f'全部微测遍中，阈值外观测到 {sum(r["unflagged_flip"] for d in trials for r in d["rows"])} 次改选。'
        '这个经验阈值没有严格误差界，且未触发的菜单仍可能有分数、非首位排序或平局差异。','',
        '在线试验固定 A32、16 通道、32 世界，共享服务用 8 菜单上限、350 µs、2 个在途槽。'
        '影子模式同时计算两种结果，实际部署参考选择。研究模式实际部署服务选择，每个世界仍独立原生回放。'
        '此处沿用 FAST-0 流水线计时，归档逐世界摘要。正式生产曲线另计完整经验压缩写盘。','']
    rows=[]
    for dev,deploy,label in [('reference','reference','逐菜单 CPU'),('cpu','shadow','CPU 影子'),('cuda','shadow','GPU 影子'),
                    ('cpu','research','CPU 研究部署'),('cuda','research','GPU 研究部署'),('cuda','fallback','GPU + CPU 近平局回算')]:
        name=f'online-A32-16-{dev}-{deploy}'
        d=read(OUT/(name+'.json'))
        hot=d['batches'][1]
        rs=hot['rows']
        eq=lambda field:sum(field in r['fields'] for r in d['mismatches'] if not r['cold'])
        rows.append([label,f'{len(rs)/hot["wall"]:.2f}',f'{hot["cpu"]/len(rs):.2f}',eq('scores'),eq('tape'),
                    sum(r['clock'].get('shadow_flips',0) for r in rs) if deploy=='shadow' else '—',
                    sum(r['clock'].get('fallback_menus',0) for r in rs)])
    L+=table(['在线后端','暖态幕/秒','CPU 秒/幕','分数摘要差异世界','物理带差异世界','影子改选菜单','回算菜单'],rows)
    L+=['共享服务在线未超过常驻原生收集器加本地逐菜单 C。跨菜单填充与设备归约改变 FP32 舍入，实际部署已经出现物理动作带分叉。'
        '数值不合格的服务继续保存在独立研究入口。','']
    L+=['服务端批次账本逐批记录排队、行表拼接、CUDA 事件 H2D/前向/D2H 和结果拆分。'
        '下表按同一在线暖态的客户端统计往返和编码，服务端分项覆盖整个在线作业的冷、暖两遍。GPU 的锁页暂存复制及调度另在服务总时长中。','']
    rows=[]
    for dev in ('cpu','cuda'):
        name=f'online-A32-16-{dev}-shadow'
        bs=read(OUT/'service'/(name+'.json'))['batches']
        hot=read(OUT/(name+'.json'))['batches'][1]['rows']
        t=lambda k:sum(b[k] for b in bs)/1e6
        rows.append([dev,f"{mean(b['menus'] for b in bs):.2f}",f"{quantile([n/1000 for b in bs for n in b['queue_ns']],.5):.0f}",
                     f'{t("pack_ns"):.0f}',f'{t("h2d_ns"):.0f}',f'{t("forward_ns"):.0f}',f'{t("d2h_ns"):.0f}',
                     f'{t("return_split_ns"):.0f}',f'{sum(r["clock"]["service_roundtrip_ns"] for r in hot)/1e9:.2f}'])
    L+=table(['设备','实批均值','队列 P50 µs','打包 ms','H2D ms','前向 ms','D2H ms','拆回 ms','客户端暖态累计往返秒'],rows)
    L += [f'[每个菜单的误差、排序与回算]({link}/micro) · [实际批次与分段时间]({link}/service)','']
    return L


def secondary(link,table):
    ds=read(OUT/'conditional.json')
    L=['## 12G / 12H 条件续战','',
       '复用已打开的 pilot 样本和原配对采样键。12G 强制原候选前缀后以冻结 U5313 续战，12H 使用原 A32 确定性参考前缀及 A32 续战。'
       '每条带以对应冻结原生核验器独立执行，核对已存 HP、入口、资源、C 投影、动作及结算。两遍反序以批为单位计时，恢复时间另以原生前缀计时入口采集。','']
    rows=[]
    for name in ('12G','12H'):
        group=[r for r in ds if r['name']==name]
        n=sum(len(r['rows']) for r in group)
        rs=[row for r in group for row in r['rows']]
        rows.append([name,len(group[0]['rows']),n,f'{n/sum(r["wall"] for r in group):.2f}',
                     f'{sum(r["cpu"] for r in group)/n:.3f}',f'{sum(r["play"] for r in group):.2f}',
                     f'{sum(r["audit"] for r in group):.2f}',f'{median(r["restore_us"] for r in rs)/1000:.2f}'])
    L+=table(['冻结条件合同','不同入口','已核验续战','战/秒','CPU 秒/战','执行秒','核验秒','前缀恢复中位 ms'],rows)
    ref='https://github.com/YuuLuo/spirenet/blob/192d5c650e8156481db515c67fc5fa182e6c7a13/'
    L += [f'[条件源、实际物理带与恢复计时]({link}/conditional.json)','',
          '## 剩余瓶颈与后续方向','',
          '开放搜索仍需为每次原生转移生成公开输入、运行 U5313 并组织后续候选。预算增加时，这项工作随实际搜索展开增长。'
          '共享 GPU 服务在真实就绪流里凑到的批通常小于上限，传输、调度、填充及结果返回抵消了离线前向收益。'
          '下一轮优先分项测量紧凑版搜索生成内部的公开帧构造与 U5313 行编码，再对耗时最高的字段尝试直接从原生实体槽编码，以逐位 logits 对照验收。'
          'C 侧可将现有“原生 JSON → Python 公共行 → 紧凑表”缩短为直接生成同一逐菜单张量，继续测整机经验写盘和原生回放吞吐。','',
          'SpireNet 固定提交的 actor 按 ready 数、最老等待和在途状态发批，按完成状态返回。tokenizer 按实体宽度稳定分桶，'
          'native_batch 展示原生环境批接口，trainstep 展示可复用锁页缓冲和异步传输。此处迁移计算组织，模型和训练数据均来自本项目冻结资产。'
          f' [训练系统说明]({ref}docs/TRAINING.md) · [Actor]({ref}py/spire/actor.py) · [Tokenizer]({ref}py/spire/tokenize.py) · [NativeBatch]({ref}py/spire/native_batch.py) · [TrainStep]({ref}py/spire/trainstep.py)','']
    return L
