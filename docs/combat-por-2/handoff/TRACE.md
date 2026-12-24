# 可选的屏障日志检查工具

在本目录用 Python 3.9 或以上运行，只有标准库依赖。示例为合成夹具，不能当作游戏验证结果。

    python -B check_trace.py example.jsonl
    python -B test_trace.py

每行包含同一研究臂在两条不同私有带上、同一公开根的揭晓前记录 left 和 right。字段见 example.jsonl。private_id 由离线审计方附加，绝不能传给决策器。public 为公开输入规范化摘要，keys 为条件采样键，budget 为固定预算，first、commit 为真实绑定和经核验的承诺队列，单步亦写长度一。first_reveal_at 为该队列中最早会引发揭晓的动作下标，从零开始，未触及填 null。random_override 表示报价随机替代已胜出。proposals 为有序候选，quotes 为提交前实际报价记录，排除耗时和私有诊断字段。kind 为 C、terminal、reveal 或 fallback。reveal 的 prefix 不含 action，after 必须为空，instant 表示进入即时揭晓池。不同硬件数值差异须在开发期事先确定规范化方式，不得忽略改变排序的差异。

该脚本仅做成对一致性及部分承诺结构检查。两侧均遗漏相同事件时可能照样通过。须独立从原生事件流认定首次揭晓和 C 资格，检查真实抽牌约束、样本数量、日志完整性和首动合法性。可用本机等价独立读者替代此格式，无需在热路径写 JSON。另测已知牌序、结束回合与条件分支，详见 BARRIERS.md。
