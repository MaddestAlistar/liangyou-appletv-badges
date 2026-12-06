# LiangYou Fusion V5 · Graphite Gold

参考 Badge LiangYou Ver.EPX12.json 的元数据识别及等级排他逻辑；474 条规则，465 款 SVG（173 款带扫光及其静态替代）。保留七组结构，双杜比仅在同时命中时融合。优先匹配更明确的动态范围、分辨率、音频格式、声道和编码位深。17 组回归测试见 v5-tests.json。

动态扫光版：https://raw.githubusercontent.com/MaddestAlistar/liangyou-appletv-badges/fusion-v5/badges.json

静态兼容版：https://raw.githubusercontent.com/MaddestAlistar/liangyou-appletv-badges/fusion-v5/badges-static.json

[实际 SVG 拼接预览](preview.svg)

限制：播放器需要对同一份媒体信息执行规则才能完全互斥；部分低频画质组合优先保留分辨率和动态范围，不再显示片源。部分详细版本标签在编码/位深存在时被抑制。动画依赖播放器对 SVG SMIL 的支持。

## 测试结果

- 截图: 4K HDR10 WEB-DL / AAC 2.0 / HEVC / 60 FPS
- 双杜比: 4K DV P8 + ATMOS / HEVC
- 单DV: 4K DV P8 / HEVC
- 单Atmos: 4K / ATMOS 7.1 / HEVC
- 元数据: 4K DV P8 + ATMOS / 5.1 / HEVC
- 否定Atmos: 4K DV / HEVC
- 普通DD+: 4K DV P8 / DD+ 5.1 / HEVC
- HDR等级: 4K HDR10+ WEB-DL / AAC 2.0
- 旗舰: 8K DV P7 + ATMOS / 7.1.4 / CN + CHS SUB / VVC
- 分辨率: 1080P WEB-DL / AVC
- 字幕: 1080P / EN + CHS SUB
- 独立字幕: 1080P / FR AUDIO / CHS SUB
- DTS: 1080P / DTS-HD MA 7.1 / HEVC 10BIT
- 声道防误判: 4K / AAC 2.0 / HEVC
- 来源: 4K HDR10 REMUX / TRUEHD 7.1
- 编码别名: 4K HDR10 / EN AUDIO / AV1
- 无标记: 无匹配
