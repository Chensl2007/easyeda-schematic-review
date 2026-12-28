# 屏幕资料 · 操作者准备

两份模组规格书均已随案例放在 input/display。保持资料目录不变，让评审者根据用途自行选择。下面的路径相对本页。

| 模组 | 接口 | 随包材料 |
|---|---|---|
| YDP430BET010-V1 | RGB | [模组规格书](input/display/versions/YDP430BET010-V1/datasheets/YDP430BET010-V1.pdf) |
| YDP430BT009-V1 | MIPI | [对照版本规格书](input/display/versions/YDP430BT009-V1/datasheets/YDP430BT009-V1.pdf) |

[RGB 示例](input/display/examples/esp32p4-tft-4.3in-480x800-st7102-rgb-bringup/main/main.c) 来自 OSPTEK，使用的主控与本工程不同。仅供阅读，无需编译运行。模组资料可供核对，不能证明实际到货的屏幕版本或初始化配置。

## 补齐与原复测相同的驱动芯片手册

ST7102 芯片手册属于第三方。OSPTEK 的 [授权说明](input/display/LICENSE) 仅覆盖其自有资料。公开包保留原作者、出处和未改动的模组资料，芯片手册从 [OSPTEK 官方资料库](https://gitee.com/osptek/display-tft-4.3inch-480x800) 另取。

1. 打开资料库，进入 `versions/YDP430BET010-V1/datasheets/`，取得 `ST7102_Datasheet_V0.1.pdf`。如果已下载整套资料，可直接使用本地文件。
2. 放入案例的 `input/display/versions/YDP430BET010-V1/datasheets/`，与 RGB 模组规格书并列。只放有权使用的材料，不要提交回 GitHub。
3. 从案例根目录执行以下 PowerShell。若未取得、哈希不同或型号版本有变化，请如实记录。各模型比较时使用相同附件和联网条件。

~~~powershell
$manual = '.\input\display\versions\YDP430BET010-V1\datasheets\ST7102_Datasheet_V0.1.pdf'
(Get-FileHash -LiteralPath $manual -Algorithm SHA256).Hash -eq 'b6d37239b8598ba89371fc8c82d1d731f6cbae1a0b9ce77db51c40efdd54b94d'
~~~

True 代表与本次留存参考文件逐字节一致。不同版本仍可独立审查，记录差异即可。原厂手册决定芯片能力与限制，实际模组连接查对应模组图，示例程序只说明示例采用的设置。
