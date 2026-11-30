# DLSS5Tool 开发路线与待办总览

本文汇总仓库内分散在各阶段报告中的当前待办与优先级，作为单一规划入口；详细证据与历史快照仍以各专题文档为准。

## 近期已落地待发版（v3.1.6 之后）

- [x] **VSR 进程内尺寸/倍率/SDR-HDR 热重配置与有界显存回收**：解决多尺寸连续处理重建进程耗时与显存累加问题（见 commit `5fadf0a`、`f87aa77` 及本地验证记录 `docs/development/VSR_RECONFIGURATION_20261124.md`）。
- [x] **SDR 视频编码 BT.709 色彩合同修复**：统一 SDR 导出显式采用 BT.709 有限范围矩阵并写入完整的流/容器色彩元数据（`bt709 / bt709 / bt709 / tv`），修复导出 MP4/MOV 导入 Premiere Pro 等剪辑软件出现 BT.601→BT.709 偏黄问题；未升级的预编译 BT.601 原生 SDR GPU 编码路径自动回退至 FFmpeg BT.709。
- [x] **无损图片序列输出与 16-bit SDR / ICC 支持**：新增独立 `dlss5tool/sequence_export.py` 支持图片序列及视频导出为无损 PNG 图片序列（SDR 8-bit 保留原 ICC，HDR 16-bit 与 `HDRSequenceReader` 对称）；支持 16-bit SDR PNG (`srgb16`) 导入与非 sRGB ICC 提示。

## 当前待办（按优先级）

### P0 · 稳定性、内存与发布质量

- [ ] **长时间原生内存平台最终验收**：令牌兼容补丁已通过普通账户 30 分钟窗口，仍需补齐原用户长视频/大批量图片小时级平台验收、彻底排除覆盖层的环境对照，并持续跟踪 184-byte 驱动缺陷。见 [TODO_PRIORITIES_20261019.md](development/TODO_PRIORITIES_20261019.md)。
- [ ] **GPU 导出依赖再分发许可结案**：完成 FFmpeg / x264 / x265 GPL 分类与链接分发义务审查及 `winpthreads` 源码溯源。见 [PACKAGING_INDEX.md](release/PACKAGING_INDEX.md)。

### P1 · 核心体验与性能主线

- [ ] **原生 SDR GPU 编码升级为 BT.709**：重编并验收支持 BT.709 矩阵与 H.264 VUI `1/1/1/limited` 的 `sdr-yuv.ptx` 与 `encoder.dll` 后，重新开启 SDR 常驻 GPU 全链直出。
- [ ] **超分路线 S5（异步槽与多卡长稳）**：基于实测等待证据引入固定异步槽，补齐真实多卡/核显与小时级资源平台验收（历史对账见 [TODO_PRIORITIES_20261019.md](development/TODO_PRIORITIES_20261019.md)）。
- [ ] **通用更新器 / Velopack 正式通道切换**：补齐旧 ZIP → managed 布局独立迁移工具、full 外置组件升级/不兼容处理、新资产门禁与发布签名策略。见 [UNIVERSAL_UPDATER_DESIGN_20261116.md](release/UNIVERSAL_UPDATER_DESIGN_20261116.md)、[VELOPACK_VALIDATION_20261116.md](release/VELOPACK_VALIDATION_20261116.md)。

### P2 · 专业后期与自动化能力

- [ ] **本机视频任务 HTTP API v1 实现**：按已定稿规格实现不依赖 Tk 的本地服务、Bearer 鉴权与队列协调。见 [LOCAL_API_V1.md](design/LOCAL_API_V1.md)。
- [ ] **序列图透明通道（RGBA）与专业剪辑编码（ProRes / 4:2:2 / 4:4:4）**：复用 `dlss5tool/image_alpha.py` 扩展 RGBA PNG 序列工作流；评估 MOV ProRes 422 HQ / 4444 或 10-bit 4:2:2 输出选项。
- [ ] **超分路线 S6 / S7**：SDK/FFmpeg/PyAV 依赖升级对照、VSR 可选质量档位、VFX 新插帧后端评估。

### P3 · 搁置与长期研究

- [ ] **视频中途断点续导**：按先前决定暂搁置，保留三阶段片段检查点与历史重放设计。见 [VIDEO_RESUME_NATIVE_MEMORY_FOLLOWUP_20261111.md](development/VIDEO_RESUME_NATIVE_MEMORY_FOLLOWUP_20261111.md)。
- [ ] **光流显存热缓存、异步同步与替代光流研究**：严格以画面时序一致性优先，收益经实测后再决定是否接入。见 [TODO_FLOW_PERFORMANCE_20260915.md](development/TODO_FLOW_PERFORMANCE_20260915.md)。
