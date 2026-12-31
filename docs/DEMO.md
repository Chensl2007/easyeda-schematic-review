# EasyEDA Review 演示录制清单

这是录制提纲，不能替代成片。演示只用已指定、可公开的 S31 工程。使用工程文件即可，禁止按此故障样板制板或上电。

## 镜头安排

| 镜头 | 画面与动作 | 要讲清楚的内容 |
|---|---|---|
| 使用场景 | 打开工程目录，展示多页原理图 | 准备转 PCB，设计者希望发现自己没意识到的功能疏忽。DRC 数量不能替代功能评审 |
| 真实异常 | 执行下方命令，先给索引，再给完整目录 | 展示原始错误和恢复过程，说明没有读到页面时不能给出整板结论 |
| 实际运行 | 录下版本、客户端检查、隔离目录、发送原始委托、必要问答、CLI 取证和 DRC | 模型、宿主、Skill 版本及工程来源可核对。有剪辑时标出实际耗时及跳过的等待过程 |
| 结果复查 | 打开本次首报，选一条不泄露答案的记录，对照工程、手册条件及取证，展示原件比对 | 区分确认结果和待核范围。只展示真实运行输出，隐藏账号、个人目录和未授权资料 |
| 局限与复现 | 对照目标验收表，展示 GitHub 上的安装步骤、同版本附件、案例入口和运行指令 | 说明已完成、未验证和需要人工复核的范围。保留运行记录，不将历史回放剪成当次模型输出 |

## 可重复的异常演示

以下片段在仓库根目录用 PowerShell 执行，使用当前检出版本的脚本。录制发布版时切换到对应标签，并让后续模型运行使用同一版本。脚本在系统临时目录创建唯一目录，仅验证输入检查与工程副本，未执行电气评审。实际审图要按 [README](../README.md) 在另一独立工作区完成。

~~~powershell
$ErrorActionPreference = 'Stop'
$tool = '.\easyeda-schematic-review-skill\scripts\session.py'
$index = Get-Item -LiteralPath '.\examples\S31\input\S31_Demo_Projects_12_16_Demo\S31_Demo_Projects_12_16_Demo.eprj3'
$demo = Join-Path ([IO.Path]::GetTempPath()) ('review-demo-' + [guid]::NewGuid())
$partial = New-Item -ItemType Directory -Path (Join-Path $demo 'index-only') -Force
$file = Copy-Item -LiteralPath $index.FullName -Destination $partial.FullName -PassThru
$blocked = Join-Path $demo 'blocked'
python -IB -X utf8 $tool prepare $file.FullName $blocked
if ($LASTEXITCODE -ne 1 -or (Test-Path -LiteralPath $blocked)) { throw '未按预期拦截，请检查环境和输入' }
$run = Join-Path $demo 'complete'
python -IB -X utf8 $tool prepare $index.FullName $run
if ($LASTEXITCODE -ne 0) { throw '完整工程准备失败' }
python -IB -X utf8 $tool finish $run
if ($LASTEXITCODE -ne 0) { throw '原件比对异常' }
~~~

核对首条报错明确提示缺少工程根目录或 sch 目录，不能用其他故障替代。随后应能建立完整副本，最终返回 `changed: []`。不得把这一段当作第二个独立测试案例。

## 发布前

- [ ] 简介或发布话题逐字保留 `#嘉立创EDA AI生态热身赛`，附仓库与实际版本链接。
- [ ] 将成片链接填入正式提交页，并在 README 放置入口，使用未登录窗口从头到尾试播。
- [ ] 在评审期间保持仓库、附件和视频可访问。评分包与答案继续隔离。
