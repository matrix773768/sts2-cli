# 只读计分器

用 Python 3.10 或以上版本，在解压目录运行。只依赖标准库。

```powershell
python -B -X utf8 test_paired.py
python -B -X utf8 paired.py measured.csv
```

可在第二条命令末尾加参数 `--sustained 1.63` 试算 9 小时和 10 小时的新增及累计数量。将示例速率替换为另行测得的持续发布速率。不要把筛选期峰值传入。

CSV 每个配对块两行，表头如下。

```csv
pair,order,arm,panel,config,semantics,issued,qualified,unresolved,seconds,audit
```

- pair 为独立配对块编号，order 为 BC 或 CB，arm 为 B 或 C。每次比较单独出表，B 为参照，C 为候选，两种执行顺序都要有。先做名单交集审计，不同块不能共享身份。
- panel 为原序身份清单摘要，config 为冻结配置摘要，semantics 为独立读者对原序逐局语义结果及未决状态的摘要。三者均为小写 64 位十六进制 SHA-256 字符串。同配置的摘要排除运行路径、PID 等无关信息。保留摘要原文及完整实测日志。
- issued 等于 qualified 加 unresolved。seconds 表示该臂该独立块完整发布墙钟秒数，同臂各区间不得重叠或漏掉应计开销。流水线重叠时合并成连续、不重叠的多块窗口再配对。audit 仅在独立复核通过后写 PASS。
- 工具仅重算汇总与各顺序的速率及提升比例。若有语义或资格不一致等情况会拒绝合并，应保留失败样本另报。工具无法自行证明摘要真伪、配置无泄漏、身份互斥或长时稳定性。它不读写游戏资产，不自动选择配置，不签发生产许可。
