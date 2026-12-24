# COMBAT-DEEP-1 研究代码

从 [研究报告](../../docs/combat-deep-1/REPORT.md) 和 [复算说明](../../docs/combat-deep-1/REPRODUCE.md) 开始。本目录是只读研究快照。正式策略、模型和标准服务不加载本目录。

|模块|作用|
|---|---|
|`pobase`、`postart`、`roster`、`pojob`|研究身份、排除、原子写入、Windows 作业与电源资源保护|
|`pobuild`、`deeppatch`、`deepnative`、`deepwidth`|隔离构建、条件干预、回合边界回送、加宽对照及 CPU 计量|
|`polab`、`deepjudge`、`deepplan`|父策略、菜单与保护、D1*、D2、Top、Race 和计划匹配|
|`deepcheck`、`deepfixture`、`deepbench`、`deepdev`、`deephost`、`oldcheck`|开发先导、历史复演、确定性与条件分域回归|
|`deeplock`、`deepaudit`、`deepcase`、`deepstrata`|原登记、限时修改、入口与用户要求的最终取样|
|`deepwork`、`deepcert`、`deepread`|供体、独立条件续战、原生整战、叶子与 FULL 证明|
|`deepreview`、`deepcold`|第二读者、冷进程确定位置重演|
|`deepstat`、`deepdetails`、`deepevidence`、`diagnostic`|按祖先聚合、资源和案例提取、首次分歧与校核|
|`verify_light`、`effect_chart`|仅用标准库核验清单、配对记录及图表|
|`recalc`、`stratified`、`test_clusters`|独立重算、整战两种权重、整簇配对单元测试|
|`seal`|本地重资产清单、轻量包及读回校验|

最终协议以 `battle-order.json` 覆盖 `effective.json` 的单位和顺序字段。早期脚本保留用于审计，不能用旧命令重启已经封存的工作。所有生产输入和结果属于此次研究。
