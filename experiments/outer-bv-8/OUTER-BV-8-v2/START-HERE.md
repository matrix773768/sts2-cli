# OUTER-BV-8 ｜本地 Codex 启动说明

请通读同目录 OUTER-BV-8-v2.md 与 BV8-DISCUSSION.md，执行修订版并将两份原文一并归档。此包替代首版。P2 已正式接管，直接从 ab20fa9 核验现行配置。仅执行一个 BV8 作业，最多十小时，不重置在途任务时钟。主动单战按 A/B/C 混合生产。保留 P2 与四组确认，不推送、不晋级，OUTER-LEARN-1 继续暂停。只读检查脚本可在仓库外运行，不能自行触发训练。

Python 3.10+，统计脚本需要 NumPy。以下命令在解压目录执行。

```powershell
python -B bv8_ref.py
python -B bv8_check.py --test
python -B bv8_ref.py --seconds 6000 --rate 0.75 --arms 4
```

实际速率使用含 FULL 的合计自然局每秒数。预锁后用下列命令验证真实结果，路径替换为实际位置。

```powershell
python -B bv8_check.py roster.csv clear2.csv
```

同包 SHA256SUMS 记录五个文件。参考脚本独立于生产实现，实验代码由本地 Codex 在项目中对接。
