# COMBAT-SOLVE-3

本地研究入口。见 [结论](../../docs/combat-solve-3/REPORT.md)、[实现与边界](../../docs/combat-solve-3/DESIGN.md)、[复算和证据](../../docs/combat-solve-3/REPRODUCE.md)。依赖原位 SOLVE-2 及其父构建。封存的 run01 禁止写回。

## 最短的同族接入示例

给冻结转换器一个注册名即可只读重建 RipAndTear 的来源、操作和两级 Rust 分派。它复用 SwordBoomerang 的随机逐击操作，基础与升级都打两次，单击由 7 变 9。

~~~powershell
python -B -X utf8 experiments/combat-solve-3/replay3s.py card=RipAndTear
python -B -X utf8 experiments/combat-solve-3/replay3s.py T18
~~~

对尚未验证的同类牌，在新研究目录先锁定实际版本、牌种与调试边界。用 parse3s.extract(name) 查看处理体和来源。确认菜单前提、升级、区域、全局监听及依赖，再将注册名放入新的待验证集合。emit3s.make(keys) 分配编码，build(rows) 组装通用路径，独立编译到新证据目录。exercise3s 检查两级原生菜单和动作，cross3s 查触发，map3s 限制实际组合。仅通过全部核对的组合可进入研究搜索。不要从匹配结果自动扩大可执行集合。

## 文件分工

- run3s、ctx3s 管资源和发布。scan3s、origin3s 锁权限、基线与依赖，transfer3s 固定首次迁移。
- parse3s 识别源码结构，emit3s 生成，convert3s 为只读审计接口。play3s 运行搜索，gate3s、map3s 处理组合门槛，runset3s 锁样并实战。
- exercise3s、cross3s、other3s 处理受控差分。cold3s、isolate3s、recount3s 分别复演、关掉新程序、重算开局。index3s 和 tables3s 产表。review3s 独立重算指标。
- replay3s 是封存后只读单例入口。space3s 汇总守护回执，close3s 单向封存，sealed3s 校验目录和 ZIP。
