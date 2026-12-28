# COMBAT-TREE-2 NIGHT

铁甲战士 A10 第一幕的本地研究代码。[报告](../../docs/combat-tree-2-night/REPORT.md) · [复现](../../docs/combat-tree-2-night/RUNBOOK.md) · [独立检查和限制](../../docs/combat-tree-2-night/AUDIT.md)

## 从哪里读

- tnenv.py 指向本实验单独的 run01，继承 TREE-1 的只读输入工具。job.py 绑定开工记录、作业对象、盘余和截止。研究历史已封闭，日常复查直接运行只读读者。
- make2.py 将历史研究源、数学规则和本地修改合成独立编译目录。treehost.py 装配搜索逻辑。src/por.rs 做组合提案，候选实际效果交给数学内核。src/level.rs 提供整层对照。src/finite.rs 在新域单独报价。各个修订通过 [版本表](../../docs/combat-tree-2-night/RECIPES.csv) 的 options 选择。原始引擎、模型和正式控制器未替换。
- transfer2.py 保存普通战比较的实际开关与锁定信息。north2.py、south2.py 管理新域锁定比较。index2.py 汇总修复后的补测。入口名单、成本和临时故障见各专题。
- replay2.py 用冻结的主机做同输入回放及隔离重建。light2.py、puretree.py 和 nodeview.py 可脱离引擎运行。proofguard.py 检查上游、角色和冻结方案。seal2.py 核对回执和制品。
- matron2.py 和 matron_alt.py 只适用特定开局，matron_eval.py 让冻结控制器对已揭晓状态独立作答，matron_clip.py 用剩余可胜质量作离线界。没有在常规树中接入专用解答。

各次调试都保留独立版本。请按复现说明使用已知入口。部分脚本仅适合有相应先导文件时的离线分析，脚本名列表不表示执行次序。
