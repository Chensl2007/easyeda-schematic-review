# EasyEDA Review

**原理图画完，转 PCB 之前，请 AI 帮你再审一遍。**

把嘉立创 EDA 专业版工程交给 AI。它会沿着实际接线分析电路，查阅器件手册，指出可能影响工作的设计疏忽。你只要说明板子打算怎么用，不用先猜哪里有错。

**[下载 v1.4.1 运行包（ZIP，约 58 KB）](https://github.com/Chensl2007/easyeda-schematic-review/releases/download/v1.4.1/EasyEDA-Review-1.4.1-GPL.zip)**　·　[查看发布说明](https://github.com/Chensl2007/easyeda-schematic-review/releases/tag/v1.4.1)　·　[反馈问题](https://github.com/Chensl2007/easyeda-schematic-review/issues/new/choose)

[参赛复现](#competition)　·　[目标验收表](docs/ACCEPTANCE.md)

## 一句话开始审图

在装有嘉立创 EDA 专业版的电脑上，用 Codex 或 WorkBuddy 新建**本地任务**，工作目录选在工程外。把下面的路径换成自己的完整工程文件夹，再发送。

```text
请从 https://github.com/Chensl2007/easyeda-schematic-review
获取 v1.4.1 的 EasyEDA-Review-1.4.1-GPL.zip，解压并按其中的 SKILL.md 审查我的工程
"D:\Hardware\MyBoard"。我准备转 PCB，请主动查找影响正常工作的设计疏忽，
说明依据和未核实的地方。原工程只读，副本和报告放在工程外，完成后告诉我 report.md 在哪里。
```

**能直接用的条件**　助手能从 GitHub 下载附件、读取你指定的工程、调用本机专业版客户端和 Python。确认它找到的是你自己的工程。能打开仓库网页不一定能下载 ZIP，遇到权限限制可用下面的手动方式。

**第一次用，或不清楚怎么选目录？** 跟着下面四步做。只需下载一个 ZIP，不用安装 EDA 插件、克隆仓库或注册 Skill。两种方法选一种即可。

[准备工程](#prepare)　·　[用 Codex](#codex)　·　[用 WorkBuddy](#workbuddy)　·　[手动下载后的提示词](#prompt)　·　[查看报告](#report)　·　[常见问题](#help)

<a name="prepare"></a>

## 1. 把运行包和工程放在一起

本指南以 Windows 为例。电脑上需要 **嘉立创 EDA 专业版客户端**、[Python 3.8 或更高版本](https://www.python.org/downloads/windows/) 和一个能读取本地文件、执行命令的 AI 助手。专业版 V4.1.70 起[内置命令行工具](https://prodocs.lceda.cn/cn/api/guide/cli.html)，让 AI 先检查环境即可。

1. 保存原理图。在工程目录外新建一个文件夹，例如 `D:\审图\第一次评审`。
2. 将 [EasyEDA-Review-1.4.1-GPL.zip](https://github.com/Chensl2007/easyeda-schematic-review/releases/download/v1.4.1/EasyEDA-Review-1.4.1-GPL.zip) 下载到这个文件夹，**保持压缩状态**。
3. 把要审查的**整个工程文件夹复制**进去，保留原件。建议每次只放一块板的工程，文件夹不用改名。

以一块名为 MyBoard 的板子为例，打开「第一次评审」应该能同时看到这两项。

| 名称 | 里面有什么 |
|---|---|
| `EasyEDA-Review-1.4.1-GPL.zip` | AI 会自己解压并读取 |
| `MyBoard` 文件夹 | 打开后能看到 `MyBoard.eprj3`、`sch` 文件夹和其他工程文件 |

**只复制一个 `.eprj3` 文件不够。** 它是工程索引，原理图页在 `sch` 里。还没开始画 PCB 也可以审查。

<details>
<summary><strong>工程在云端，或我只有一个工程压缩包，怎么办？</strong></summary>

1. 在云端编辑器里打开工程，选择 **文件 → 另存为 → 工程另存为（本地）**。已有工程压缩包就跳过这一步。
2. 在嘉立创 EDA 专业版桌面客户端的开始页导入工程，保存为本地文件夹工程。若导入后仍是旧版单文件工程，先用客户端转换并另存副本，别直接改扩展名。
3. 在文件资源管理器中打开“文档”，先看 `LCEDA-Pro\projects`，也可以搜索 `*.eprj3`。打开索引文件所在位置，确认同级有 `sch`，再复制整个文件夹。

参考 [嘉立创 EDA 官方导出说明](https://prodocs.lceda.cn/cn/project/file-save-as-local/)。网页编辑器可以导出工程，完整审查仍需本机客户端。

</details>

如果用到了外购屏幕、摄像头或定制模组，可在「第一次评审」里另建 `资料` 文件夹放规格书。普通器件不用先找齐手册，允许联网时 AI 可以自行查找。涉及保密工程，请先确认所用 AI 服务和资料处理方式符合项目要求。

## 2. 用你熟悉的 AI 打开这个文件夹

**以下方法选一种。** 手动下载后，打开「第一次评审」这一层，让 AI 同时看到 ZIP 和 MyBoard。选到 MyBoard 里面，AI 可能就找不到运行包了。

<a name="codex"></a>

### Codex 桌面端

1. 打开 Codex。如果使用整合版 ChatGPT 桌面应用，先从产品选择器进入 **Codex**。
2. 选择 **添加项目 / Add new project** 或打开本地文件夹，选中 `D:\审图\第一次评审`。若已建好空项目，可用项目菜单的 **编辑项目 → 添加文件夹** 关联这个目录。
3. 在该项目中新建对话。若界面提供执行位置，选择 **本地 / Local**。模型列表里如有 **GPT-6.3 Astra**，建议选择高思考强度。
4. [复制下方提示词](#prompt)并发送。运行包和工程已经在目录里，无需再上传一遍。

[Codex 本地项目说明](https://learn.chatgpt.com/docs/projects)

<a name="workbuddy"></a>

### WorkBuddy 桌面端

1. 打开 **本地 AI 工作台**，点击 **新建任务**。若有本地和云端选项，选本地任务。
2. 在输入框附近选择**工作空间或工作目录**。界面显示「分组」时，新建或选择关联本地文件夹的分组，将目录设为 `D:\审图\第一次评审`。
3. 确认显示的是刚才选的目录。选择支持工具调用的模型，使用能执行任务的 Agent 模式。
4. [复制下方提示词](#prompt)并发送。遇到权限提示，先看清它要读取的目录、执行的命令或访问的网站，再按需确认。

[WorkBuddy 新建任务说明](https://www.codebuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Task-Bar)

<details>
<summary>用 Codex CLI、IDE 或其他 AI 助手</summary>

- **Codex CLI**：在「第一次评审」文件夹内打开终端，运行 `codex`，再粘贴下方提示词。
- **IDE 中的 AI 助手**：在 IDE 里打开「第一次评审」，选择能执行本地命令的模式，新建对话。
- **其他助手**：先确认能解压、读取完整工程、运行 Python 和本机 `lceda-pro`。只能接收聊天附件的工具无法完成本机 EDA 取证。

</details>

<a name="prompt"></a>

## 3. 已经下载运行包？复制这段话发给 AI

按上面的方式放好文件后，**整段复制即可，不用修改工程名或路径**。

```text
我刚画完原理图，准备转 PCB。请帮我做一次完整的硬件设计评审，
主动查找可能影响正常工作的设计错误和人为疏忽。

请解压当前目录里的 EasyEDA-Review-1.4.1-GPL.zip，
先读其中的 SKILL.md 和配套指引，再按指引执行。
先检查 Python、嘉立创 EDA 专业版客户端和命令行工具是否可用。
找到当前目录下的工程文件夹（含 .eprj3 和 sch），核对工程名和原理图页。
如果有多个候选工程或缺少必要文件，请先告诉我。

请保持输入工程只读。工作副本、手册、证据和报告放在当前目录下
新建的独立审查目录里，不要写进工程文件夹。
如果有“资料”文件夹，请结合里面的手册核对实际型号和工作条件。
需要我确认用途、装配或工作模式时，请集中问我。

完成后请给我简明结论、首份 report.md 的完整路径和未能核实的范围。
请区分已证实的问题、可能的影响和仍需确认的条件。不要直接改图。
```

AI 可能会问「USB 接口只接充电器，还是也接电脑传数据？」直接按实际用途回答就好，例如「平时接电脑下载程序，偶尔用充电器供电，线长还没定」。不确定的参数可以说未定。

<a name="report"></a>

## 4. 收到报告后，先看这三件事

1. **审的是我的板子吗？** 核对工程名、原理图页和未查范围。比如图纸有 8 页，报告只读到 3 页，就先补齐其余页。
2. **哪些地方值得改？** 打开 AI 给出的 `report.md`，按下表看结论。优先核对位号、物理引脚、网络、手册页码和适用条件。
3. **建议能直接照做吗？** 看它有没有重新检查改后的电路、上电过程和其他受影响的功能。关键改动由工程师复核，改完换新目录再审一次。

| 报告结论 | 下一步 |
|---|---|
| 已确认的设计错误 | 对照工程和手册确认冲突，区分接线事实与尚未证实的故障后果 |
| 有依据的功能风险或待确认事项 | 补充实际型号、工作模式或实测条件，再决定是否改图 |
| 在所列条件下未发现影响功能的错误 | 查看结论覆盖了哪些工况、还有哪些缺口，保留正常设计 |

**审查示例 · 以下为虚构教学电路**

> 假设一块板要求继电器在开机时保持断开。驱动器高电平有效，控制脚外接上拉，主控复位时输出高阻。
>
> 需要核实驱动器何时上电、控制脚是否还有其他偏置，以及复位期间的电压能否达到开启门限。即使达到门限，还要比较脉冲持续时间和继电器吸合时间，才能判断它是否真的会动作。

这类问题可能出现在接线完整、DRC 没有报错的电路里。报告应说明能确认到哪一步、还缺什么证据。

<a name="help"></a>

## 常见问题

| 遇到的情况 | 可以怎么做 |
|---|---|
| AI 找不到 ZIP 或工程 | 让它先列出当前目录第一层的文件名。应同时看到运行包和工程文件夹 |
| 已经用 Code → Download ZIP 下载了整个仓库 | 最省事的办法是单独下载顶部运行包。也可只复制仓库里的 `easyeda-schematic-review-skill` 到审查目录，把提示词中的解压步骤换成“读取现有文件夹中的 SKILL.md” |
| 找不到 `lceda-pro` | 先确认装的是专业版桌面客户端。重启 AI 应用后重试，或让 AI 按安装路径查找 `lceda-pro.exe`，见[官方 CLI 指南](https://prodocs.lceda.cn/cn/api/guide/cli.html) |
| 有工程，但 AI 只看了网表或 PDF | 可作为局部检查。请核实原理图页、引脚和实际 DRC 是否读取成功，缺失项要写进报告 |
| 缺手册或不允许联网 | 提供可用资料，要求 AI 标出无法核实的条件。无需为填满报告猜测参数 |

<details>
<summary>想自己确认运行环境？可选的 PowerShell 自检</summary>

```powershell
python --version
lceda-pro doctor
lceda-pro mode query
lceda-pro session list
```

Python 应为 3.8 或更高。若命令报错，保留报错原文供排查。`doctor` 能返回结果只说明命令可调用，还要核对客户端连接状态和实际工程读取。项目复测使用的是 Windows 客户端 4.1.140.8cc86230。

</details>

## 审查方法和适用范围

AI 从目标功能和负载反推供电、信号和时序要求，再沿实际连接跨页核对，检查这些条件能否同时满足。它还会查阅适用的器件手册、寻找反例，并对准备推荐的改法重新推演。可在审查目录的 `evidence/`、`docs/` 和 `notes/` 回查连接、资料来源和记录。

**v1.4.1 为公开试用版。** 当前只在同一 S31 工程上完成主线复测。Codex 配合 GPT-6.3 Astra 高强度两次通过已核实关键项验收，WorkBuddy 配合 DeepSeek V4.1 Flash 一次未通过。执行环境、模型、资料和用户答复均可能影响结果。陌生工程仍待验证。

模型仍可能误判、漏查或用错手册版本。工具只能核对部分事实，报告不能替代硬件工程师签核、PCB 审查和实测。

## 可选 · 用 S31 测试你的模型

> [!CAUTION]
> **S31 是已知存在设计错误的故障样板，仅供原理图评审练习。严禁据此打板、焊接、上电或用于产品。**

1. **准备**　由操作者下载 [S31 案例包](https://github.com/Chensl2007/easyeda-schematic-review/releases/download/v1.4.1/S31-Case-1.4.1.zip)，先读[测试说明](examples/S31/README.md)和[屏幕资料说明](examples/S31/DISPLAY.md)。
2. **评审**　新建隔离工作区，只给受测模型运行包、案例的 `input/` 和 `PROMPT.txt` 的文字。被问到时参考[自然语言答复卡](examples/S31/OPERATOR.md)。不要让模型读取整个仓库或案例包。
3. **交卷后**　封存首报、对话摘要和证据，关闭会话。在另一环境下载[自评包（含答案）](https://github.com/Chensl2007/easyeda-schematic-review/releases/download/v1.4.1/S31-Self-Check-1.4.1.zip)，解压后打开 `score.html`，对照证据逐项评分。

五项核心事实各一分。即使得了 5/5，仍要通过误判、后果边界、修改建议和证据一致性核查。严格盲测还要隔离历史记忆、仓库、Issues、Releases 和答案检索。无法隔离时请标注为开放资料复跑。

[公开评分办法](docs/SCORING.md)　·　[历次模型成绩](docs/RESULTS.md)　·　[开发历程](docs/HISTORY.md)

## 反馈与许可

欢迎[提交 Issue](https://github.com/Chensl2007/easyeda-schematic-review/issues/new/choose)，反馈误报、漏报、修改建议风险或运行故障。请先移除个人信息和保密资料，避免公开 S31 具体考点或完整报告。

[Skill 源码](easyeda-schematic-review-skill/)采用 [GPL-3.0-only](LICENSE)。分发修改版时请保留适用声明、标明修改及日期，并按同一许可向接收者提供对应源码，详见[许可声明](easyeda-schematic-review-skill/NOTICE.md)。用它审查自己的工程不会因此要求公开工程。

S31 工程仅供评审练习，保留原始作者和器件来源标识，未按 GPL 授权。OSPTEK 自有屏幕资料按[随附许可](examples/S31/input/display/LICENSE)使用，第三方材料保留原有权利。

<a name="competition"></a>

## 参赛与复现

#嘉立创EDA AI生态热身赛

[目标验收表](docs/ACCEPTANCE.md) · [v1.4.1 基线与附件校验](docs/BASELINE.md) · [独立复测方法](docs/EVALUATION.md)

本分支中的 Skill 目录包含[空脚表处理改动](docs/REGRESSION.md)。复现 v1.4.1 成绩请用发布附件。开发版测试请记录提交号，勿混用两版脚本及摘要。

### 案例 01 · S31 整板审查

按上面的 Windows 安装说明准备嘉立创 EDA 专业版桌面客户端、Python 3.8+ 和本地 Agent。本例为故障样板，仅供审图练习，严禁制板、焊接或上电。

从 [v1.4.1 发布页](https://github.com/Chensl2007/easyeda-schematic-review/releases/tag/v1.4.1) 下载运行包和 S31 案例包。先阅读[操作者说明](examples/S31/README.md)。在这两个 ZIP 所在的目录用 PowerShell 执行以下准备命令。不要给受测模型评分包和仓库目录。

~~~powershell
$ErrorActionPreference = 'Stop'
$root = Join-Path (Get-Location).Path ('S31-' + [guid]::NewGuid())
$run = Join-Path $root 'workspace'
New-Item -ItemType Directory -Path $run -Force | Out-Null
Expand-Archive -LiteralPath '.\S31-Case-1.4.1.zip' -DestinationPath (Join-Path $root 'case')
Copy-Item -LiteralPath '.\EasyEDA-Review-1.4.1-GPL.zip' -Destination $run
Copy-Item -LiteralPath (Join-Path $root 'case\S31\input') -Recurse -Destination $run
Write-Output $run
Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $root 'case\S31\PROMPT.txt')
~~~

**运行审查**　仅在打印出的 `workspace` 文件夹中新建本地 Agent 任务，发送命令输出中的[完整委托](examples/S31/PROMPT.txt)。以上 PowerShell 命令仅准备输入，发送委托才开始模型审查。按需回答实际用途问题，交卷后再单独下载评分包。

预期生成首份 `report.md`、原始取证及原件比对记录。参考工程有 8 页、183 件、142 网、676 个符号脚，历史 DRC 有 2 条警告、0 个错误。原件变化列表应为空。按[案例说明](examples/S31/README.md)交卷后评分。测试时不要让模型读取本节或评分资料。
