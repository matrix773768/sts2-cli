# COMBAT-OPTIMAL-1

研究代码与冻结权重、生产策略分离。参见 [结果与边界](../../docs/combat-optimal-1/REPORT.md)、[概率合同](../../docs/combat-optimal-1/RULES.md)、[复现指引](../../docs/combat-optimal-1/REPRODUCE.md)。

在仓库或解压目录根部用 Python 3.10 与 orjson 运行以下命令，独立复算七种已解遭遇。

~~~powershell
python -B -X utf8 experiments/combat-optimal-1/cold.py --all
~~~

fast.rs 计算整数上下界，slime.rs 使用保守区间，reader.py 重建见证并无支配复算下界。原生对照与策略轨迹只供只读复核。本机封存后不要再向 run01 写入。
