# 交给本地 Codex 的执行指令

请执行同包 GRM-5-DIAG-1.md，从冻结快照复算到独立复核、封存和本地轻量提交后停止。先读任务书和 PRECHECK.md，运行 verify.py。这个包已经提供读表、重建题库、冻结推理和配对统计入口。完成剩余的轨迹定位、独立验真和中文报告。不要开始新训练、恢复 BV9 或设计实施 GRM-6。运行结果保存在独立新目录。

包内不含父实验权重。将下列命令中的路径替换为本机实际位置。先记录输入版本，遵守项目工作区规范。父脚本 base5.py 会改变工作目录并创建临时路径，本包绕过该入口。不要在历史目录启动原生产作业。

```powershell
$root = "C:\Users\31830\Documents\ChatGPT\Slay the Spire 2 AI"
$py = Join-Path $root "rep3e-build\venv\Scripts\python.exe"
$src = Join-Path $root "sts2-rep\docs\grm-5"
$ext = Join-Path $root "sts2-assets\experiment-logs\grm-5\main"
$dst = Join-Path $root "sts2-assets\experiment-logs\grm-5-diag-1\run01"
& $py -B -X utf8 verify.py
& $py -B -X utf8 audit.py $src
& $py -B -X utf8 panels.py $src
& $py -B -X utf8 test_kit.py $src
```

前四项通过并锁定计划后，以下两行运行主复算。输出目录必须尚不存在。可追加单个或多个臂名，两个命令传同一组，按臂拆开时各自使用新目录。每步都检查退出码。核对输出后完成任务书中的额外统计与复核。

```powershell
& $py -B -X utf8 probe.py $src $ext $dst
& $py -B -X utf8 summarize.py $dst
```

有提交或目录差异时按清单寻找同版只读副本。控制器源及表格按字节核验，Windows 换行转换会导致哈希不同，可从 git 对象读取到隔离副本重试。不得跳过核验。若需修补本包适配，保留原件、差异和失败记录，重做相应核验。
