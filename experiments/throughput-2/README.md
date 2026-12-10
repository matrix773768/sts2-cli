# THROUGHPUT-2 复现和证据

[研究合同](../../docs/throughput-2-contract.md) · [架构](../../docs/throughput-2-architecture.md) · [结果](../../docs/throughput-2-results.md)

使用工作区内已有的离线 Rust GNU 工具链及 vendored 依赖。构建从已核验的 THROUGHPUT-1 原生观察器完整源树创建隔离副本，并记录改后源树指纹和 Rust 版本。以新的构建和 Job 名运行，替换示例中的带时区截止时间。

```powershell
python -B experiments/throughput-2/native_build.py new-native
python -B experiments/throughput-2/run_panel.py repeat-shadow TEKG fixed --build new-native --profile --shadow --no-probe --deadline DEADLINE
python -B experiments/throughput-2/run_panel.py repeat-base A extension --menus 40 --deadline DEADLINE
python -B experiments/throughput-2/seal_evidence.py --verify
```

`A` 使用冻结原生收集器，`O` 使用上游观察器，`R` 使用研究编译的原参考。`M/E/K/V/T/G` 可组合。默认运行 Default-12 和独立 S 证明，`--profile` 开启 O96 分段，`--operators` 开启更细算子计时，`--shadow` 对比原路径而单列开销。分段计量与无额外探针的正式吞吐分开。分配诊断使用独立的 `--allocation-meter` 编译版本。

外置索引归档在同级的 `sts2-assets/experiment-logs/throughput-2`。各 Job 有输入、环境、工作器证据和退出收据，`lane-*.jsonl` 记录与现存 FULL gzip 的 SHA-256。冻结选择在独立留出前写入 `selection.json`。重新运行报告只使用已完成且通过复验的 Job。
