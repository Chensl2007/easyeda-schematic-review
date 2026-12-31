# v1.4.1 对照基线

2026-12-31 复核。以 [v1.4.1](https://github.com/Chensl2007/easyeda-schematic-review/releases/tag/v1.4.1) 的发布包为基线。后续开发版单独计分，不能沿用旧包成绩。

## 来源和历史边界

- 标签提交 `edf4f5a10725b3fd40a19abddebeef4dfbbd602b`，Skill 目录的 Git 树为 `11134a6b47c05156872ee630bc735afce09104a5`。
- 本轮起点为 `f60f0ce1b9c51ef227a0641e42340ecb34fe5fc8`，相对标签只改动 README 和一个 Issue 模板。
- 2026-12-28（北京时间）首次公开导入源文件和案例，当日共四次提交。此前的[迭代说明](HISTORY.md)与[试验记录](RESULTS.md)是补充证据，不能替代启动时的连续 Git 记录。保留原始时间和历史，不补造提交。

## 附件校验

从 Release 重新获取三个附件，核对 GitHub 公布的 SHA-256 并检查 ZIP 完整性。运行包内 14 个文件、案例包内 20 个文件分别与上述起点中的 Skill 目录和 examples/S31 逐文件一致。评分包仅校验文件完整性，始终隔离。

| ZIP 文件 | SHA-256 |
|---|---|
| EasyEDA-Review-1.4.1-GPL.zip | `81e03df2cee5620b20984a2fddf2454fc2b19ad33604c6bc35873211701182eb` |
| S31-Case-1.4.1.zip | `4de1fdd7bb899841eec7989a662e7ac43f05796af26f2cb692ee86beb0b8d6f5` |
| S31-Self-Check-1.4.1.zip | `3d9c53b71bdbcdcfaf0369a4ec8c4f45aa18a9873d7ff0387a9e504735998638` |

可在下载目录用 PowerShell 执行 `Get-FileHash -Algorithm SHA256 -Path .\*.zip`。不要把包含答案的目录设为受测工作区。

## S31 历史证据回放

用上述发布包的脚本重新读取两次归档。两次的 12 个工程文件与公开案例相同，归档另含 debug.log。脚本、指引与 SKILL.md 内容相同，归档中的许可文件及日志有差异。归档报告及原始取证不随本页公开，以下指纹用于核对留存副本。

| 宿主 | 报告 SHA-256 | 可核对的同网标记对数 | 原件变化 |
|---|---|---:|---|
| Codex | `35357ae78cd79b7fe4ed3843f3e19d05c75f43c3632ab7d2033233fefa3d1a5b` | 227 | 0 |
| WorkBuddy | `bf16ae082ffe2cadf7a993308d460edb0fc7257077d9b63fd454fddc3b3c75bd` | 74 | 0 |

两份证据均重建出快照 `c8e5bc74fda8c020ff67f267a6973808d04225666cc57c2678ef982da723e98f`。均为 8 页、183 件、142 网、676 个符号脚、644 个网成员。两份 DRC 明细均有 0 个错误、2 个警告，回放退出码 2 表示需复查。两份 verify.py final 均返回 0，只验证明确标记的连接和记录一致性。标记数量不代表模型能力。

复核者如持有自己的原始审查目录，可在目录外执行以下命令。把两个路径换成实际位置。

~~~powershell
$S = 'D:\Review\easyeda-schematic-review-skill'
$R = 'D:\Review\run'
$E = Join-Path $R 'evidence'
python -IB -X utf8 "$S/scripts/audit.py" "$E/net.json" --pages "$E/pages" --drc "$E/drc.json"
python -IB -X utf8 "$S/scripts/verify.py" final "$R"
~~~

本轮只回放已有取证，没有启动新的模型评审或重新执行客户端 DRC。历史测试的用户答复、模型设置、资料获取与费用不完全可比，不能从中推断成本收益。
