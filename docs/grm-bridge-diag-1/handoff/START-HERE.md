# 给本地 Codex

请按 GRM-BRIDGE-DIAG-1.md 完成诊断，先读 DECISIONS.md。用户已同意独立人工参照和先导后实测分档，无硬时限，完成最高可行档即停。本轮可补独立条件单战与成长验证，不追加自然跑局。保持正式策略与 BV9 状态。

从本包解压目录执行下列自测。把第二段的仓库根改成当地实际路径。

```powershell
python -B -X utf8 reference/human.py
python -B -X utf8 reference/audit.py
$root = "C:/Users/31830/Documents/ChatGPT/Slay the Spire 2 AI/sts2-rep"
python -B -X utf8 reference/audit.py --catalogue "$root/docs/grm-bridge-1/tables/catalogue.csv"
```

audit 需 NumPy，包含逐折标签干预、有限矩阵参考和 AST 结构清点。核对实际实现时直接测试原始代码及修正副本，独立计分端不要只重印参考函数结果。human 仅为人工扩展组的小规模标量校验，四元组按印刷费用、静态伤害、静态格挡、能力牌标志输入。大面板抽样须另作实例对齐；负费跳过不代表原生规则。不要给自动提案、重排或选择器读取人工式或相关输出。

提交前读回 SHA256SUMS，保留原版封存、修正版与独立运行凭证。给用户中文结果及局限，轻量本地提交后停止。
