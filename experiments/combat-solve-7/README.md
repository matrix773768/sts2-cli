# COMBAT-SOLVE-7

第一幕铁甲单人 A10 的 DEV_ONLY 数学结算实验。父版为 COMBAT-SOLVE-6 最终裁定。仓库中的 driver 只链接常驻数学库。真实执行和独立冷读在进程外进行。b1 维持原有搜索预算，Q 只供对照。

- 使用 [报告](../../docs/combat-solve-7/REPORT.md)、[设计](../../docs/combat-solve-7/DESIGN.md) 和 [只读复核步骤](../../docs/combat-solve-7/REPRODUCE.md)。
- 最终能力接口为 release7.final_admit，使用相符的签名行、公开状态、父裁定与 b1 服务。scope7 是冻结初筛。禁止按底层池表给整场授权。
- 独立读者为 review7.py 和 sealed7.py。外置证据与全部先导、失败及原版资产保留。未封存时的生产入口为 guard7.py，已封存后禁止向原目录续写。
