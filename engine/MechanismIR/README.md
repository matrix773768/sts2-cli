# Mechanism IR 离线工具

在独立研究 worktree 根目录运行以下命令。沿用本机 FW5 目录布局，使用 PowerShell、Python 3.10+、已缓存的 GNU Rust 工具链和 vendor。首次编译在本机约三分钟，后续使用专用增量构建缓存。

```powershell
./engine/MechanismIR/reproduce.ps1
```

入口从相邻的 `fw5-build` 读取规则和 FW5 编码，从 `infra3a-tools` 读取工具链与冻结树清单。构建、生成的验证入口和 syn 中间索引写入相邻的 `rep0-probe-build`。可提交产物写入本 worktree 的 `experiments/m1-rep-0`，重跑会更新这些研究产物。

| 阶段 | 输入及输出 |
|---|---|
| catalog | Rust 安装真实注册表，遍历各版本 CardId 并集，调用 v0.113.0 工厂及合法升级 API。输出 catalog.json。 |
| scan | syn 的带源码行号访问器收集注册表、回调、调用、字段、赋值与控制作用域。syntax.json 只存在于构建目录。 |
| verify | 用冻结用例的函数体及本轮补充夹具在 release 模式执行断言。fixtures.py 在暂存入口设置 v0.113.0。 |
| compile.py | 核对 Git blob，连接表项与函数，生成 rules、examples、mechanisms、sources 压缩 JSON、coverage.json 和 static.json。 |
| bench | 生成同一公开观察序列，核对拆分后的 FW5 函数与原入口逐状态、逐动作输出相同，再测量两个编码器。 |
| check.py | 核对产物版本、规则归属、算子顺序、选择阶段、动态依赖、静态位图与验证记录。 |

`schema.json` 描述 mechanisms.json.gz 的对象合同。规则只描述一部分效果。每条规则的 OpaqueEffect 保留待解析范围。effects.order 表示当前作用域内提取节点的顺序，guards、源表达式、未解析跳转及回调阶段共同约束解释。不可把节点序号直接当作无条件执行计划。null 表示未知或未建模。读取示例和比较两个已保存的结果目录可用以下命令。

```powershell
python -c "import gzip,json; x=json.load(gzip.open('experiments/m1-rep-0/examples.json.gz')); print(x['entities']['Feed']['handler']['source'])"
python engine/MechanismIR/compare.py <旧产物目录> <新产物目录>
```

static.json 的每行依次存放稳定卡牌 ID、直接算子位图、未解析标记、基础关键词位。算子序号以同一文件的 operators 为准。在线加载器按名称排序并构造紧凑表，观察行引用本表槽号。跨目录比较请使用实体名或稳定 ID。源码 SHA-256 清单和 Git 对照结果位于 sources.json.gz。确定性检查适用于离线目录与验证清单，计时数据独立保存。
