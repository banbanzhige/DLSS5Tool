# 打包轻量化记录与索引

## v3.1.7 — 2026-11-30 · 已验收并上传 GitHub 草稿，未公开发布

- 本地构建提交 `33a8232`（未自动推送，待维护者授权同步 `origin/main`）；GitHub 草稿 ID `463367066`（7 个必需附件，合计 7,321,482,274 字节）已全部上传，远端大小/SHA256 与正文核验通过，保留草稿（本地候选分发声明保持不变）。
- 输出 `<release_root>/v3.1.7/editions/`，`--check-upload` 通过；已纳入新版 `runtime/vsr_host.dll`（SHA256 `7ac4df9d…`）、SDR BT.709 色彩标签修复、无损 PNG 图片序列导出（含 HDR `cICP` 与逐帧 ICC）及 16-bit SDR PNG 导入支持；复用已验证只读光流组件。
- 正式 `v3.1.6` 线上 7 个附件摘要与本地基线逐字节一致；`v3.1.6 → v3.1.7` lite（16,718,821 B）/ full（16,969,209 B）均由 `v3.1.6` 旧冻结更新助手在临时副本中真实升级至 `complete`。冻结 `lite` 与升级后的 `full` EXE 实机均通过 `--selftest` 与 `--vsr-selftest`。
- 三形态 CRC、分卷重组、`full = lite + addon` 精确叠加与三份更新说明一致；新基线已登记至 `packaging/update-policy.json`，可重建构建中间产物与升级副本已安全清理（E 盘末次清理释放约 11.56 GiB）。详见 [v3.1.7 打包记录](V317_PACKAGING_20261130.md)。

## v3.1.6 — 2026-11-22 · 已正式发布（原草稿验收记录保留）

- 构建提交 `9714c60` 已按维护者授权推送至 `origin/main`；GitHub 草稿 ID `454597953`（7 个必需附件，合计 7,337,157,270 字节）已全部上传，远端大小/SHA256、正文与构建提交核验通过，保留草稿（本地候选分发声明保持不变）。
- 输出 `<release_root>/v3.1.6/editions/`，`--check-upload` 通过；已重编 `native/host_v2/dlssnr_host_v2.cpp` 为新版 `runtime/dlssnr_host_v2.dll`（SHA256 `c37ce9ba…`，旧版已备份）并在 RTX 4070 SUPER 通过 4 阶段热切与输出缓冲守卫复核；复用已验证只读光流组件。
- 正式 `v3.1.5` 线上 7 个附件摘要与本地基线逐字节一致；`v3.1.5 → v3.1.6` lite（24,596,488 B）/ full（24,846,884 B）均由 `v3.1.5` 旧冻结更新助手在临时副本中真实升级至 `complete`。两版的冻结 EXE 实机通过 `--selftest`，lite 另通过 `--vsr-selftest`。
- 2026-11-23 补验。lite 和 full 的旧助手均保留本地说明的删改状态，并在发现主程序完整性不符时安全拒绝。四份真实事务报告归档在本版 `evidence/`。
- 三形态 CRC、分卷重组、`full = lite + addon` 精确叠加与三份更新说明一致；新基线已登记至 `packaging/update-policy.json`，可重建构建中间产物与升级副本已安全清理。详见 [v3.1.6 打包记录](V316_PACKAGING_20261122.md)。

## v3.1.5 — 2026-11-16 · 已正式发布（原草稿验收记录保留）

- 构建提交 `89550be` 已推送，七个必需附件共 7,356,010,531 字节已全部上传，远端大小/SHA256、正文与准确构建提交独立核验通过；保留草稿。
- 输出 `E:/dist/DLSS5Tool/v3.1.5/editions/`，七个必需附件包含三形态整包/分卷与两个增量。
- 重新核验正式 v3.1.4，lite/full 真实升级、冻结源码一致性、光流尺寸重配置、SDR/HDR 输出及组件叠加验收通过；未跑全量回归。
- 新版基线已登记；旧客户端的文档兼容边界及失败 GPU 探针单独记录，不计入通过。详见 [v3.1.5 打包记录](V315_PACKAGING_20261116.md)。

## Issue #14 — 2026-11-16 · 更新文档兼容性修复，未发布

- 确认未变化的 `mods/README.md` 被强制校验，正式旧冻结助手可以复现；未发现对应正式包与增量的该文件不一致。
- 最终策略将说明文档从安装前后强制校验中分离，即使目标改动文档也不因本地删改而失败；运行依赖、正式基线和更新包校验保持严格。
- 构建入口强制测试目标文档有变化、lite 缺文档/full 改文档的冻结事务；不可随 `-SkipTests` 跳过。
- 旧客户端仍需恢复官方源版本 README 或使用整包；未重新打正式包或上传附件。初次调查见 [历史记录](ISSUE_14_UPDATE_DOCUMENTS_20261116.md)，当前实现及校验范围见 [最终策略](UPDATER_FILE_POLICY_20261116.md)。

## v3.1.4 — 2026-11-14 · 已验收并上传 GitHub 草稿，未公开发布

- 输出 `E:/dist/DLSS5Tool/v3.1.4/editions/`，构建提交 `440538e` 已推送。
- 正式 v3.1.3 附件与基线核验通过，仅生成 v3.1.3 到 v3.1.4 的 lite/full 两个增量，旧冻结助手真实升级均通过。
- 三形态整包、组件叠加、源码/冻结输出对照、58 项发行定向测试和 13 子测试通过；新基线已登记。
- 七个必需附件、共 7,320,579,659 字节已全部上传，远端大小/SHA256、准确构建提交和正文独立核验通过；保持草稿。详见 [v3.1.4 打包记录](V314_PACKAGING_20261114.md)。

## v3.1.3 — 2026-11-11 · 已验收并上传 GitHub 草稿，未公开发布

- 构建提交 `765f0cf` 已推送，输出 `E:/dist/DLSS5Tool/v3.1.3/editions/`；草稿关联同一提交。
- 正式 v3.1.2 的附件、归档与 lite/full 基线核验通过；三种整包 CRC、精确叠加与上传分卷通过。
- 仅支持 **v3.1.2 → v3.1.3** 的 lite/full 两种增量，16,632,130／16,882,525 bytes；均由 v3.1.2 的旧冻结助手实际安装成功，目标、回滚备份和合成用户文件匹配。
- 161 项构建输入、32 个关键冻结模块及扩展 126 个已打包模块核对通过；六项实际冻结用例与五组源码像素／整文件对照通过，三组 RAFT 音画同步通过。发行定向测试 63 项、13 子测试通过，未运行全量回归。
- 初版夹具启动目录与产品不一致；修正为包内 `_internal` 后严格复验通过，失败和反向对照保留，不算产品新增修复。
- 七个必需附件已全部上传，远端大小／SHA-256及正文独立核对通过，保持草稿；新 lite/full 已登记为后续本地基线，旧正式包与所有基线未动。构建及测试副本已安全清理，分发审查标记保留。
- 详见 [v3.1.3 打包与草稿记录](V313_PACKAGING_20261111.md)。

## v3.1.2 — 2026-11-10 · 已正式发布（原草稿验收记录保留）

本轮已重新核实 v3.1.2 于 2026-11-10 17:35:43（香港时间）正式发布。以下条目保留当时的草稿验收和清理记录。

- 构建源码 `843c8fe` 已按维护者授权推送，输出为 `E:/dist/DLSS5Tool/v3.1.2/editions/`，草稿关联同一构建提交。
- 正式 v3.1.1 的附件摘要、归档和 lite/full 解压基线核验通过；三形态 CRC、分卷和精确叠加、冻结主程序及 RAFT 连续帧验证通过。
- 仅支持 **v3.1.1 → v3.1.2** 的 lite/full 增量，大小为 16,609,065／16,862,422 字节；均由 v3.1.1 的旧冻结助手真实安装通过，目标文件、备份和合成用户文件匹配。
- Windows 版本为 3.1.2，158 项构建输入、25 个冻结模块与启动入口核对通过。冻结自动／手动选库和三组 120 帧音画同步检查通过；本轮发行检查 32 项、4 项子检查通过，未运行全量回归。
- 本轮默认仅上传轻量整包、full/addon 四个分卷和两个必需增量，共 7 个附件；所有远端大小及 SHA-256 和发布正文全部匹配。辅助文件保留在本地，原有历史附件未删除，草稿未发布；最终证据见发行目录 `evidence/github-draft-final.json` 及 `github-draft-upload-proxy.json`。
- 新版 lite/full 已登记；E 盘本轮临时安装及构建缓存已清理，实测释放约 12.52 GiB。正式包、旧基线及证据保留，分发审查标记不变。
- 细节见 [v3.1.2 打包与草稿记录](V312_PACKAGING_20261110.md)。

## v3.1.1 — 2026-10-28 · 已验收并上传 GitHub 草稿，未发布

- 构建源码 `26e2555` 已按用户授权推送，输出在 `E:/dist/DLSS5Tool/v3.1.1/editions/`，GitHub 草稿关联同一提交。
- 上一正式版为 v3.1.0，10 个附件 SHA256 全匹配。原解压 full 有用户设置/队列，保留原目录，从正式 ZIP 重建并验证 `official-baseline-20261028`，没有跳过基线检查。
- lite/full/addon CRC、分卷、精确叠加、冻结程序与 RAFT 连续帧通过；26 个冻结模块和 140 项构建输入匹配源码，版本为 3.1.1。真实冻结渲染/RAFT 开关的 3×120 帧同步对照均保持原时间线和音轨。
- 仅支持 **v3.1.0 → v3.1.1** 两个增量：lite 16,588,445 B、full 16,838,845 B，均由 v3.1.0 的旧冻结助手实际安装通过，目标、备份和合成用户标记匹配。上传集合和三份更新说明一致性通过。
- 音画修复 138 项定向测试、21 项子测试通过；发布相关 82 项、4 项子测试通过。没有运行全量回归。
- 10 个附件的远端大小及 SHA256 全部匹配，更新说明一致，草稿关联准确构建提交，保持未发布。本轮 E 盘临时目录已清空，实测释放约 12.52 GiB；F 盘仅保留约 1.7 KiB 任务登记。正式包、干净基线和证据保留。
- 细节见 [v3.1.1 打包与草稿记录](V311_PACKAGING_20261028.md)。

## v3.1.0 — 2026-10-27 · 本地验收完成，未上传

- 构建源为 `072f7a5`；输出为 `E:/dist/DLSS5Tool/v3.1.0/editions/`，附件集合在 `github-assets/`。用户授权本轮提交推送源码和本地打包。
- 正式 v3.0.4 的 10 个附件摘要、归档及 lite/full 解压基线全部核验；仅生成 **v3.0.4 → v3.1.0** 的 lite/full 两包，分别为 17,915,090 / 18,165,486 B。
- 三形态 CRC、分卷重组、精确叠加、冻结程序与 RAFT 连续帧通过；冻结 SDR/PQ 超分补帧输出通过，HDR 保持 10 位 PQ/BT.2020。EXE 版本为 3.1.0，16 个模块与启动入口核对源码一致，三份发布说明一致。
- 两种增量均由正式 v3.0.4 旧冻结助手实际安装成功，目标文件、回滚备份及用户标记匹配。165 项核心检查通过；发行组 70 项通过、1 项文档链接修正后对应复查通过。新版基线已登记，最终附件集合检查通过。
- 小型证据已归档，按本轮明确路径回收基础包、addon staging、构建缓存和测试副本；保留新旧正式基线及全部 ZIP、分卷和增量。保留 LocalCandidate 与分发待审标记，未创建 Release 或上传。
- SHA256、初次失败与复查、重建命令、验证边界和清理见 [v3.1.0 打包记录](V310_PACKAGING_20261027.md)。

## v3.0.4 — 2026-10-23 · 本地验收完成，已上传 GitHub 草稿

- UI 与版本准备已提交，构建源为 `71d2d7b`；输出为 `E:/dist/DLSS5Tool/v3.0.4/editions/`，上传集合在 `github-assets/`。
- 正式 v3.0.3 的附件摘要、归档和 lite/full 解压基线全部核验；仅生成 **v3.0.3 → v3.0.4** 的 lite/full 两包，分别为 16,426,054 / 16,676,435 B。
- 三形态 CRC、分卷重组、精确叠加、冻结程序与 RAFT 连续帧通过；主 EXE 版本为 3.0.4，三份发布说明一致。
- 两种增量均由正式旧版冻结助手在独立副本实际安装成功，目标文件、回滚备份和合成用户文件标记匹配。75 项定向检查通过；新版基线已登记，最终上传集合检查通过。
- 已清理本次基础包、addon staging、构建缓存及测试安装副本，保留新旧基线与全部 ZIP/分卷。维护者随后授权提交推送工作空间及上传 GitHub 草稿，10 个附件远端摘要和大小全部匹配，发布说明一致；保持草稿，保留 LocalCandidate 和分发待审标记。
- 摘要、重建命令、验证边界和回收量见 [v3.0.4 打包记录](V304_PACKAGING_20261023.md)。

## v3.0.3 — 2026-10-20 · 本地验收完成，已上传 GitHub 草稿

- 维护者确认 v3.0.2 已正式发布后，选择本轮改为 v3.0.3；输出为 `E:/dist/DLSS5Tool/v3.0.3/editions/`，上传集合在其 `github-assets/`。原 v3.0.2 保持不变。
- 正式 v3.0.2 的 10 个附件摘要／大小、归档、lite/full 清单及解压基线重新核验通过；仅生成 **v3.0.2 → v3.0.3** 两包，lite 16,471,124 B、full 16,721,506 B。
- lite/full/addon 三包 CRC、分卷重组、逐字节叠加、冻结程序和 RAFT 连续帧通过；主 EXE 文件／产品版本均为 3.0.3，合成 DLL 为已验收的换尺寸修复版本。
- 两种增量由正式 v3.0.2 旧冻结助手在独立副本真实安装成功，目标文件、回滚备份及四份合成用户文件标记均匹配。48 项发行定向测试和 4 个子检查通过；三份发布说明一致，最终上传集合检查通过。
- 新版 lite/full 路径及清单已登记。维护者后续授权上传 GitHub 草稿，10 个附件的远端 SHA256 和大小全部匹配，草稿未正式发布。维护者随后授权提交并推送对应源码、将草稿目标改为发布准备提交；最终远端提交与草稿状态记录在发行目录的 `source-sync.json`。P0 原生增长仍未结案，保留 LocalCandidate／分发待审标记。
- SHA256、具体边界、重建命令与清理见 [v3.0.3 打包记录](V303_PACKAGING_20261020.md)。下列章节保留各自完成时的历史状态。

## v3.0.2 — 2026-10-19 · 本地打包与真实升级验收完成，未上传

后续操作：维护者已授权提交并推送本轮源码、上传 GitHub 草稿，未授权正式发布。
下列未上传／未提交为本地验收完成时的记录；草稿完成情况及远端摘要另存发行目录的上传报告。

- 输出统一为 `E:/dist/DLSS5Tool/v3.0.2/editions/`；上传集合在其 `github-assets/`。
  默认路径已配置到构建及三形态入口，不将附件散放到共享根；旧 D/F 盘发行包和基线未动。
- 正式 v3.0.1 的 lite ZIP、full/addon 四个分卷实际 SHA 与 GitHub API digest 一致；归档、文件清单、解压基线逐文件一致。
  官方旧增量的目标也匹配该基线。本地旧增量与官方的差异位于源 `CHANGELOG.md` 清单，未用作本次输入。
- 三形态 ZIP CRC、分卷重组 SHA、逐字节 lite＋addon＝full、冻结 lite/full/RAFT、三份发布说明一致性通过；
  主 EXE 文件／产品版本均为 3.0.2，包内合成 DLL 与本轮已验证 ABI 3 运行库一致。
- 仅支持 **v3.0.1 → v3.0.2**：lite 16,856,530 B，full 17,106,915 B。
  两包流式还原目标，并由正式 v3.0.1 的旧冻结助手在独立副本真实安装成功；设置、队列、自定义 mods 和 51/52 份回滚文件校验通过。
- 测试中人为迁移助手 TEMP 到 E 盘曾导致 `ucrtbase.dll` 自解压失败，未替换任何受管文件；
  恢复默认 Windows TEMP 后同包同助手通过，未修改安全配置或用失败结果充当成功。调查、限制与清理记录见
  [v3.0.2 打包记录](V302_PACKAGING_20261019.md)；保留 LocalCandidate 及分发许可待审标记。
- 107 项发行／更新定向测试（23 个子测试）及 2 项验证脚本测试通过；未做全量回归或干净机器／多显卡认证。
  新版已验证 lite/full 目录与清单登记到更新策略；未提交、推送、创建 Release 或上传附件。

## v3.0.0 — 2026-10-11 · 更新日志同步后的当前候选

- 当前产物改为 `dist/v3.0.0-changelog-20261011/editions/`，使用其 `github-assets/` 整套附件；原 `v3.0.0-release-20261011` 保留为文案同步前回滚，不混用两套摘要和分卷。
- 主更新日志补齐 P3 优化并纠正发布状态。逐文件核验 lite/full 仅 `CHANGELOG.md` 内容变化，addon 文件内容完全一致，程序与模型未变。
- 三种 ZIP CRC、全部归档文件摘要、分卷重组、full = lite + addon、两种真实增量流式还原、三份 Release Notes 一致性均通过；114 项发行回归测试通过。
- v2.3.3 → v3.0.0 的 lite/full 增量分别为 55,410,348 / 89,769,829 B，`--check-upload` 通过。新清单与解压目录登记到 v3.0.0 基线；未上传、推送或创建提交。
- 新包摘要、重建命令与清理记录见 [更新日志同步记录](V300_CHANGELOG_SYNC_20261011.md)。下方原打包记录保留为历史验收依据。

## v3.0.0 — 2026-10-11 · 本地候选打包与验收完成，未上传

- 产物：`dist/v3.0.0-release-20261011/editions/`，附件集合在 `github-assets/`。三形态 ZIP、full/addon 各两卷、摘要及文件清单齐全，主程序文件／产品版本均为 3.0.0。
- 重建当前源码的 CUDA RAFT 组件；补齐冻结实时 SR 运行库遗漏，并新增必需运行库打包检查。本机包内 NVOF 和 NR→SR→FG 均通过；原生宿主和用户开发态安装保持原样。
- ZIP：lite 588,040,559 B，full 3,641,904,505 B，addon 3,053,866,457 B。只支持 **v2.3.3 → v3.0.0** 两种增量：lite 55,410,218 B，full 89,769,698 B；两种增量流式还原和 `--check-upload` 通过。
- 114 项定向测试、冻结 lite NVOFA SDR/HDR、full RAFT 连续帧、助手事务、三包 CRC、精确叠加、分卷摘要、三份发布说明一致性通过。验收后的本版 lite/full 登记为下一次打包基线，旧基线未改动。
- 保留 LocalCandidate 及分发审查标记，未推送、创建 Release 或上传；详细命令、限制、SHA 与清理记录见 [v3.0.0 打包记录](V300_PACKAGING_20261011.md)。
- 失败候选已删除重建，最终又清理 13 个中间目标，最后一轮 F 盘实测释放约 6.17 GiB；task tmp 只留用途登记，旧依赖和备份保留。

## v3.0.0 — 2026-10-08 · 源码整理，未打包／发布

- 按维护者要求将本轮工作区升级统一命名为 v3.0.0；应用版本、Windows 文件／产品版本、中英文 README 和更新日志同步。原 v2.3.4 仅为未发布源码，修复并入本版，不改写已发布历史。
- 本轮只读核对 GitHub Releases：上一正式版为 v2.3.3，发布于 2026-09-24。用户文案只列相对此版的变化，见 [v3.0.0 Release Notes](RELEASE_NOTES_v3.0.0.md)；未生成下载选择或已发布增量包承诺。
- 纳入工作区现有源码、测试、原生实时宿主与构建脚本、许可／来源说明及维护记录。遵守忽略规则，不纳入模型、运行库、第三方源码副本、用户设置、缓存和历史发行包。
- 主要实现证据：[实时验收](../development/REALTIME_IMPLEMENTATION_20261003.md)、[参数统一](../development/PARAMETER_UNIFICATION_20261007.md)、[预览与透明图片修复](../development/USER_FEEDBACK_TRIAGE_20261006.md)、[共享分界预览](../development/SHARED_DIVIDER_PREVIEW_20261008.md)。历史测试结果仅代表各自条件，不作为本轮全量验收结果。
- 保留现有 GPL 组合源码说明及原 MIT 通知；实时组件的 `packaging_license_review_complete=false` 公开分发检查不放开，详见 [来源与发布边界](../../native/realtime/NOTICE.md)。源码定版／本地提交不等于公开二进制分发审核完成。
- 更新策略保持 `previous-release`，基线仍为正式 v2.3.3 lite/full。未登记未经打包验收的 v3.0.0 基线，也未为源码提交执行大包构建。后续获准打包时，须重新预检 v3.0.0、运行完整 editions 工作流并通过上传集合检查；不得省略两种增量包。
- 本轮定点验证：`tests.test_release_packaging tests.test_release_updates tests.test_updater tests.test_delta_update tests.test_i18n tests.test_realtime_i18n` 共 101 项通过（21.281 秒）；新增当前版 Release Notes／文档链接一致性检查。80 个待提交 Python 文件 AST、5 个 JSON 解析通过；未重跑完整 GUI、GPU 或原生构建验收。
- 待提交文件检查未发现大文件、二进制、明显凭证文件或高置信度密钥文本；不是全面安全审计。测试使用 `tmp/source-v300-20261008`，夹具自动清理，不复制依赖；任务登记保留用于追溯，2026-10-15 复核。
- 全部 151 个暂存文件的 `git diff --cached --check` 通过，无删除项；本任务临时目录仅剩 1,292 字节的 `TASK.md`，未手动删除其他文件，也不声称释放磁盘空间。

## v2.3.3 — 2026-09-24 · 本地候选打包完成，未上传

- 正式产物：`dist/v2.3.3-release-20260924/editions/`；上传集合：其下 `github-assets/`。基础 EXE 文件／产品版本均为 2.3.3。候选保留 `DISTRIBUTION-REVIEW.txt`，公开分发材料仍需发布者审查。
- GitHub v2.3.2 为上一正式版；其附件 SHA 与本地三形态报告一致。原 `editions/full` 目录有用户运行产生的设置／队列，故从摘要匹配的正式 ZIP 只读重建 `dist/v2.3.2-release-20260923/official-baseline-20260924/`，基线预检通过；原用户状态未删除。
- ZIP：lite 579,761,793 B；full 3,633,541,532 B；addon 3,053,782,250 B。三包 CRC、full＝lite＋addon 的逐文件流式叠加、分卷和上传集合校验通过。
- 增量仅支持 **v2.3.2 → v2.3.3**：lite 16,271,399 B，full 16,521,267 B。两种 `.dlssupdate` 已核对 SHA 和清单；最终 `--check-upload` 通过。更早版本使用整包。
- 源码全量测试 712 项通过、10 跳过；冻结 lite 基础增强、缺组件报错、full 与 lite＋addon 的相同输出、RAFT 连续帧均通过。验证报告在 `output/package-v233-20260924-verification/report.json`；流式比对记录了用户运行在 full 目录写入的两份非发行状态文件，正式清单文件严格一致。未做干净机器或跨显卡验收。
- 三份 v2.3.3 Release Notes 已按最新编辑内容统一，SHA-256 为 `27fc89c0ec95a21deaf360853e1d409f3d38c363969065b728e250242e3085ef`；该文案不在三种大 ZIP 中，无需重压。用户运行写入的设置／队列保留不动。
- 从正式 v2.3.3 ZIP 重建的干净 lite/full 目录和清单登记到更新策略；`--preflight-version v2.3.4` 通过，后续仅选 v2.3.3。未推送、创建 Release 或上传附件。
- 本任务构建缓存、重复基础目录和基础 ZIP 已按明确路径清理，F 盘实测合计释放 1,660,342,272 B；`tmp/release-v233-20260924/` 仅留约 1.4 KiB 用途登记，旧依赖和备份未动。正式包及干净基线保留在 `dist/`。

## v2.3.1 — 2026-09-20 · 本地打包完成，未上传

- 产物：`dist/v2.3.1-release-20260920/editions/`；发布附件位于其 `github-assets/`。
- 仅支持 **v2.3.0 → v2.3.1** 两个增量：lite 15,832,585 B，full 16,082,454 B；
  三形态打包入口与最终 `--check-upload` 通过，不包含 v2.2.2 直达增量。
- ZIP：lite 579,734,091 B；full 3,633,513,830 B；addon 3,053,782,250 B。
  full/addon 各两卷，CRC、分卷重组、全部附件 SHA256、三份 Release Notes 一致性通过。
- 新冻结主程序/助手含运行库定点兼容；原版 v2.2.2/v2.3.0 客户端仍需按升级说明处理旧校验。
  附 1,477 B 的 `DLSS5Tool-v2.3.1-addon-component-reuse.zip` 和 `UPGRADE_v2.3.1.md`，
  严格验证新 lite＋官方 v2.2.2/v2.3.0 旧组件＋说明补齐精确等于新 full。
- 完整 unittest 704 项成功（10 跳过）；冻结 lite/full、缺组件拒绝、RAFT、精确叠加通过；
  两个真实增量流式还原目标通过，未在正式旧基线上执行更新。冻结助手两组合成事务通过。
- v2.3.0 的远端正式发行附件已与本地原包摘要对齐，补登记为基线；v2.3.1 已验收的 lite/full
  目录和清单也登记，既有目录不删除。公开分发审查仍待确认（保留 LocalCandidate 标记）；
  未推送、创建 Release、上传，不宣称全套 HDR/GPU 或干净机器认证。
- 细节、边界及重建命令见 [v2.3.1 打包记录](V231_PACKAGING_20260920.md)；
  证据位于 `output/package-v231-20260920-verification/`。
- 已清理本任务可重建缓存/重复副本，磁盘实测释放约 6.07 GiB；task tmp 仅余用途记录，旧依赖/备份未动。

## v2.3.0 — 2026-09-19 · 本地候选已打包，未发布

后续状态：2026-09-20 已只读确认该版本在 GitHub 正式发布，主 ZIP 和四个分卷摘要均匹配本地；
以下“未发布”及未登记状态为当时记录，v2.3.1 已据实补登记原样基线，未改写旧产物或审查标记。

- 本地产物：`dist/v2.3.0-release-20260919/editions/`；附件集合：其下 `github-assets/`。
- 轻量 ZIP 579,726,011 B；完整 ZIP 3,633,505,750 B；附加 ZIP 3,053,782,250 B。
  完整/附加各两卷，摘要及文件清单见 `package-report.json`、`SHA256SUMS.txt`。
- 增量仅支持 **v2.2.2 → v2.3.0**：lite 231,556,118 B，full 231,806,914 B；
  `release_updates.py --check-upload` 通过，两种形态均齐全。
- 三包 CRC、精确叠加、分卷摘要及三份 Release Notes 一致性通过；冻结 lite/full、叠加安装和 RAFT 诊断通过，
  记录在 `output/package-v230-release-20260919-verification/report.json`。
- 更新助手合成安装、设置保留与备份通过。额外 HDR 冻结检查出现显存余量不足及超时，未记成功；
  候选暂不登记为正式基线，未上传。详见 [本地候选记录](V230_READINESS_20260919.md)。
- 两个真实增量包的全部变化文件与未变基线流式叠加后精确匹配目标；本轮最终 70 项定向测试通过。
  未声称干净机器或全套 GPU 验收完成。
- 收尾删除本轮构建缓存、合成助手测试副本、重复基础包及附加包暂存，实际释放 6,483,296,256 B
  （约 6.04 GiB），可用空间恢复至 145,892,188,160 B。删除物为可重建副本，不从回收站恢复；
  最终 ZIP、分卷、两个增量包、lite/full 目录和全部验证报告保留。
  本任务 tmp 剩余约 170 KiB（用途登记、四帧合成 HDR 输入与小型报告），2026-09-26 复核；
  全部 tmp 仍约 28.73 GiB，旧依赖与备份未动。发行目录按文件长度合计约 20.36 GiB（含同字节附件链接计数）。

### 构建前的决定与历史准备记录

**当前决定**：维护者明确只支持上一个正式版本，策略已改为 `previous-release`。
本次仅生成 v2.2.2 → v2.3.0 的 lite/full 两个增量包，真实基线预检及 33 项相关测试通过。
材料清单已生成（19 份源码、25 个 DLL，总计 188,864,047 B）；通过显式 `-LocalCandidate`
构建本地候选，核验材料但不伪造公开分发确认。下面多版本要求与下载失败为历史准备记录，
详见 [当前执行决定](V230_READINESS_20260919.md)。

- 本地源码提交 `23d7372`：版本统一为 2.3.0，包含本次 GPU 导出、图片序列导入、队列交互、
  预览及诊断升级；未推送、创建 Release 或上传附件。
- 材料收集脚本已随上述提交纳入版本控制，后续修复分别为 `ab458e9`（下载重试、超时及失败清理）、
  `dc971c9`（SDK 头文件内嵌许可证）、`22c8032`（zlib 官方源码地址及固定 SHA256）。
- v2.2.0、v2.2.1、v2.2.2 正式 lite/full 共六套基线已通过严格预检；支持策略未缩减。
  本次交付仍须包含三形态整包及上述三个源版本直达 v2.3.0 的六个增量包，目前均未生成。
- 材料收集定向测试 4 项通过。现有源码归档、通知及构建材料共 187,306,272 B（约 178.63 MiB），
  保留于 `runtime/gpu-export/licenses/` 供续跑复用；其中 18 个源码归档已收集，不能等同于发行审查通过。
- zlib 源码下载从官网及官方 GitHub 均遇到 TLS 连接错误；未生成最终 `materials.json`。
  发行材料审查仍未完成，`packaging_license_review_complete` 保持 false，未更换 PyAV/GPU 二进制或绕过检查。
- 本轮测试临时目录已清理，任务目录剩余小型记录约 30 KiB；材料保留至 2026-09-26 复核。
  未复制模型或开发环境，未登记 v2.3.0 更新基线，尚未执行新包 `--check-upload` 验收。
- 详细状态与续跑入口见 [v2.3.0 发行准备记录](V230_READINESS_20260919.md)，用户文案见
  [v2.3.0 Release Notes](RELEASE_NOTES_v2.3.0.md)。

## v2.2.2 — 2026-09-15 · 光流 GPU 直连与开发版默认参数

- 源码提交 `caeb17a`（`feat: release v2.2.2 with GPU flow interop and maintainer defaults`）。不推送、不创建 Release、不上传附件。
- 新用户默认参数对齐当前开发版：仅光流、RAFT-Large 512／6 次、引导队列 6、`guidance_gpu_transport=auto`。已有显式设置保留。
- 因 GPU 直连写入引导 worker，用 `tmp/guidance-cuda-env` 重打冻结 CUDA 组件；worker SHA-256 `17650318624cbf75604ee550bbd73203cb434f4dc59e82cacde1c84685d8aec0`。未分发 `nvofapi64.dll`。
- 全量 unittest：574 通过、8 跳过。预检通过 v2.2.0 与 v2.2.1 正式 lite/full 基线。基础构建复用 `.venv`，EXE 文件/产品版本均为 2.2.2。
- 三形态输出 `dist/v2.2.2-release-20260915/editions/`。增量包覆盖 v2.2.0 与 v2.2.1 的 lite/full。助手 SHA-256 `0a9c24a9a7a05908480ff06d246491d5de4db603e6db6c4e6f9041bc75c254ba`。

| 形态 | ZIP 字节数 | 解压字节数 | ZIP SHA-256 |
| --- | ---: | ---: | --- |
| 轻量 | 363,990,687 | 779,882,660 | `81e3f69710ba4d9774d954e58f5beb31d03c509583277ec98490bd75c21784f1` |
| 附加 | 3,053,781,983 | 4,781,528,697 | `1e57cd88503176a1a06220650dccf2a6612ffd3efffbf4a4d275f575bbf753df` |
| 完整 | 3,417,770,135 | 5,561,407,236 | `7cf7dd7e1bb7f14d9071b9492cd064f128018f476f508c6bca297905fd2a7941` |

| 增量 | 变化文件 | 附件字节 | SHA-256 |
| --- | ---: | ---: | --- |
| v2.2.0 → lite | 58 | 141,169,759 | `03d256c970c3d0f8500e123e09d949217e7284d1ad06876960798b09ab919379` |
| v2.2.0 → full | 101 | 175,450,432 | `188ebc019db36add34558a7a3e50307c6caa6ab236eeaab0386daaa39607d9b3` |
| v2.2.1 → lite | 45 | 15,880,878 | `fdbe8e0152d5d095505fd8eb81a486db6e02d987f4bb3b54b534198612305407` |
| v2.2.1 → full | 88 | 50,161,546 | `e500e4b5138e12c0bd14ff6ad1d927067036499e6078baec2e6afdc978daf284` |

- 三包 CRC、完整包等于轻量＋附加、`--check-upload` 及增量流式叠加还原均通过。上传目录 `dist/v2.2.2-release-20260915/editions/github-assets`。
- `verify_editions.py --stream-overlay` 通过：冻结轻量基础 DLSS 成功、缺组件按预期失败；完整包与叠加安装输出一致；安装组件 RAFT 连续帧通过。冻结 worker 声明 `gpu_flow_capability=cuda_d3d12_flow_v1`。诊断适配器 `NVIDIA GeForce RTX 4070 SUPER`。
- 完整包 NVOFA 1×1 禁止回退探针通过。本机打包不等于已上传或跨显卡认证。发布说明见 [v2.2.2](RELEASE_NOTES_v2.2.2.md)。

## v2.2.0 首次正式候选 — 2026-09-12

- 当前工作区重新冻结 v2.2.0，加入 NVIDIA D3D12 适配器自动选择、物理 GPU 手动选择、会话安全切换与实际设备诊断。此前 `dist/v2.2.0-release-20260911/editions` 从未正式发布；新验收目录 `dist/v2.2.0-release-20260912/editions` 已登记为后续版本唯一 v2.2.0 基线，旧目录保持不动。
- 基础构建复用现有 `.venv`，未下载或复制开发环境；486 项 `unittest` 全部通过，8 项可选 Torch 用例跳过。发行内容隔离、主程序和独立更新助手冻结通过。
- 首发按 `--initial-update-baseline` 构建，不生成 v2.1.x 或 v2.2.0→v2.2.0 伪增量包。2.1.x 用户须完整解压升级一次；未来 v2.2.1 起再为正式 v2.2.0 lite/full 生成增量包。

| 形态 | ZIP 字节数 | 解压字节数 | ZIP SHA-256 |
| --- | ---: | ---: | --- |
| 轻量 | 238,920,115 | 475,784,335 | `3598909dcd4d5e050a4171787d08104cc80d10c224ca3c6b7f3da0a7d4a0c670` |
| 附加 | 3,054,781,145 | 4,783,937,157 | `eaa28e32101efaf857ad20daba2c119343c1fe834e2cc939ad226367678cb1e4` |
| 完整 | 3,293,698,713 | 5,259,717,371 | `aaf2dc47e19b9b24535ab667d97135322a6d7f9bf7143e1a3c6be75297646358` |

- 三包 CRC、完整包等于轻量＋附加逐文件叠加、GitHub 分卷重组清单及 `--check-upload` 均通过。上传目录为 `dist/v2.2.0-release-20260912/editions/github-assets`。
- `verify_editions.py --stream-overlay` 通过：冻结轻量基础 DLSS、完整包、轻量叠加附加包及 RAFT 连续帧均通过；轻量缺增强组件按预期明确失败。三条 DLSS 诊断均记录实际适配器 `NVIDIA GeForce RTX 4070 SUPER`、CUDA 0、PCI `0000:01:00.0`；不是干净机器或跨显卡认证。
- 完整包 NVOFA 1×1 禁止回退探针通过，实际后端 `nvofa`、设备 RTX 4070 SUPER；报告位于 `output/package-v220-release-20260912-nvofa/`。
- 本地打包不等于已上传、创建 Release 或完成第三方分发授权复核；这些动作仍需维护者单独确认。

## 后续发布固定入口 — 2026-09-12

- `scripts/build_release.ps1` 只构建基础包；完整发布必须继续运行 `scripts/package_editions.py`。
- `packaging/update-policy.json` 维护必需旧版基线，当前为正式 v2.2.0。三形态打包自动生成各旧版到目标版的 lite/full 差异包并收入 `github-assets`、校验清单和上传说明；失败即终止，不允许静默漏掉。
- 构建前 `scripts/release_updates.py --preflight-version <目标版本>`；上传前 `scripts/release_updates.py --check-upload <github-assets目录>`。
- 首次基线 v2.2.0 重建必须显式 `--initial-update-baseline`，未来版本不得使用。下面历史命令记录未包含此新参数，仅作追溯。
- 具体流程及基线保留要求见 [文件更新工作流](FILE_UPDATES.md)。本次不重打、不修改已经交付的 v2.2.0 ZIP/清单，不自动上传。
- 本次验证：51 项相关测试通过（含完整三形态入口使用微型组件生成并收集 lite/full 增量附件），`git diff --check` 通过；真实已保留 v2.2.0 lite/full 基线执行 `--preflight-version v2.2.1` 通过，只读检查未生成新发行包。
- 测试 TEMP/TMP 统一为 `tmp/release-workflow-20260912`；合成夹具随测试清理，仅余 665 B 的 `TASK.md`（用途与重建登记，2026-09-19 复核），没有复制推理环境或遗留大型产物。未测新的真实版本对大体积差异包，未执行远程 GitHub Actions。

## v2.2.0 文件级更新基线 — 2026-09-11 构建，09-12 验证

- 源码提交 `5d21f4d`（`feat: release v2.2.0 with file-level incremental updater`），本地提交，无推送/上传/tag；原有仓库卫生文档改动未混入功能提交。
- 新输出 `dist/v2.2.0-release-20260911/editions/`，避免覆盖 `dist/DLSS5Tool-v2.2.0-win64.zip` 历史实验包。此次 v2.2.0 才是带新更新器的基线，历史同名实验文件不能用于此版本分发。
- 基础构建使用 `.venv` / Python 3.13.3 / PyInstaller 6.22.2：`scripts/build_release.ps1 -SkipInstall -SkipTests -OutputDirectory dist/v2.2.0-release-20260911/base -WorkDirectory tmp/package-v220-20260911/build`。构建前全量回归 459 项，451 通过、8 跳过；主 EXE 文件/产品版本均 2.2.0，发行内容隔离通过。
- 三形态使用 `scripts/package_editions.py --base dist/v2.2.0-release-20260911/base/DLSS5Tool-v2.2.0 --component mods/enhancement --models mods/models --licenses tmp/package-licenses-v2.1.1 --output dist/v2.2.0-release-20260911/editions`；不重建/裁剪 Torch/CUDA，仅附原始 RAFT-Large，不附深度权重，不复制用户设置/队列。
- worker SHA-256 `2b309510ef6f73ae73dc98d11842a8ef3ba2e012c19a7e1cfe38def9a3b9f450`；助手 SHA-256 `ebfdccd29762ebe4ae9e4a37f727b23b2b21dac1b72c60ef0002e75b68e9f978`，随轻量及完整包提供。附加包只含 mods。

| 形态 | ZIP 字节数 | 解压字节数 | ZIP SHA-256 |
| --- | ---: | ---: | --- |
| 轻量 | 238,905,762 | 475,765,682 | `c646ba1e561151d07c7526f904a9ff0bd8b1578682fcadd6db3c008474f46a33` |
| 附加 | 3,053,841,718 | 4,781,623,177 | `a912a27c010914445f7945a04a861ad51078d01fa1300f025d6f58be52df907e` |
| 完整 | 3,292,744,933 | 5,257,384,738 | `79aa7249ffa082295a5e563e033ca91a8bbae04a109e335c7d39cbcd01dda75d` |

- 所有 ZIP CRC、清单校验及分卷重组 SHA 通过；上传集合在 `editions/github-assets/`，含标准名称轻量 ZIP、完整/附加包各两卷、合并脚本、SHA256SUMS、发布说明。未上传；不要同时上传重复轻量 ZIP 或超过 2 GiB 的完整 ZIP。
- `scripts/verify_editions.py --packages dist/v2.2.0-release-20260911/editions --output output/package-v220-20260911-verification --stream-overlay` 通过。为遵守 tmp 30 GiB 上限，采用逐字节流式读取 ZIP 叠加并与正式完整目录比对，不新建第二套多 GB 解压环境；报告明确 `fresh_extraction_verified=false`。轻量普通冻结诊断成功，缺组件诊断按预期失败；完整冻结诊断及 RAFT 连续帧/旧深度模式映射通过。
- `scripts/nvofa_integration_probe.py --mods dist/v2.2.0-release-20260911/editions/DLSS5Tool-v2.2.0-win64-full/mods --output output/package-v220-20260911-nvofa --grid 1`：RTX 4070 SUPER NVOFA 1×1 禁止回退初始化通过；未以此声称完成视频画质验收。
- `scripts/probe_file_update.py` 使用本次正式助手对小型合成版本文件执行退出等待/安装验证，退出码 0，设置保留、备份字节校验成功；真实 lite/full 清单通过 schema 1 未来更新基线校验。未生成从旧版到 v2.2.0 的虚假差异包：旧版需先手动完整升级，新版才开始支持之后的版本对增量更新。
- 此为本机打包验证，不代表干净 Windows、跨显卡或第三方公开分发授权已完成。发布说明见 [v2.2.0](RELEASE_NOTES_v2.2.0.md)。

### 本次空间与保留

开始 F 盘约 107 GiB 可用，既有 tmp 28.63 GiB，新增峰值预算 25 GiB；没有复制新的开发/推理环境。正式 lite/full 解压目录作为后续差异包基线保留；正式 ZIP、分卷、清单和报告保留。构建缓存、合成助手探针、重复基础包及附加包暂存目录在验收后清理；旧任务与历史同名包不删除。

清理完成：逻辑删除 5,567,410,696 B，F 盘前后可用空间增加 5,573,373,952 B（约 5.19 GiB），剩余可用 95,644,307,456 B。任务 tmp 仅余 1,226 B 的 `TASK.md`，保留用途/重建登记至 2026-09-18 复核；已删除产物不从回收站恢复，但可按脚本重建，附加组件完整字节保留于正式 ZIP 和 full 基线。报告在 `output/package-v220-20260911-verification/` 与 `output/package-v220-20260911-nvofa/`，仅小型 JSON/日志，长期保留。

## v2.1.3 本地发行打包 — 2026-09-11

- 源码基点 `f46dd32`，仅更新版本资源、发布说明及打包入口；审查发现的三处问题按用户要求保留，已在 [Release notes](RELEASE_NOTES_v2.1.3.md) 注明使用建议。
- `scripts/build_release.ps1 -SkipInstall` 构建基础程序；422 项单测中 414 项通过、8 项跳过，发行内容隔离通过，EXE 文件／产品版本均为 2.1.3。基础 ZIP CRC 通过，SHA256 `b9d9414abda7c533a2b002931f9611fd73cc722e0b96ee73d8e6fc53c4a8a30e`，230,700,546 B；位于 `dist/DLSS5Tool-v2.1.3-win64.zip`。
- F 盘空间不足，经批准将三形态发行包放在 `D:/DLSS5Tool-Releases/v2.1.3/`。脚本新增显式 `--allow-external-output`，默认仍限制在项目内，并拒绝覆盖已有目录。
- 增强组件使用已验证的新 worker，SHA256 `2b309510ef6f73ae73dc98d11842a8ef3ba2e012c19a7e1cfe38def9a3b9f450`；不裁依赖，仅附原始 RAFT-Large 权重，不附深度权重，不复制用户设置和队列。

| 发行形态 | ZIP 字节数 | ZIP SHA256 |
| --- | ---: | --- |
| 轻量版／更新包 | 229,689,026 | `e26ee11022ef4607aa0de3275881587c4a20b067fe466c90d9bd68661ec5c522` |
| 推理附加包 | 3,053,841,718 | `ed6f9c12da1eab4e6a89ccccb5193440a483af46184234beba295f8a51149ea2` |
| 完整版 | 3,283,528,197 | `917ecef37141dac8a7a5c4bf41f187f3d28a109382a6bc44aa42d472f2fc0c1f` |

- 上传集合：`D:/DLSS5Tool-Releases/v2.1.3/github-assets/`，含标准更新文件名的轻量 ZIP、完整／附加包各两卷、校验文件、合并脚本及简版发布说明。不要同时上传重复的 `-lite.zip`；不要将超过 2 GiB 的未分卷 ZIP 用作 GitHub 附件。
- 三个 ZIP 逐文件 CRC、SHA256 清单和分卷重组验证通过；完整版逐文件等于轻量版叠加附加包。
- `verify_editions.py` 解压安装验证通过：冻结轻量 EXE 普通诊断成功、缺组件明确失败；冻结完整 EXE 与叠加安装输出一致；安装组件 RAFT 连续帧及旧深度模式映射通过。报告：`D:/DLSS5Tool-Releases/v2.1.3-verification/report.json`。
- 完整包 NVOFA 1×1 禁止回退的两帧检查通过（RTX 4070 SUPER），报告 `output/package-v2.1.3-nvofa/report.json`。打包专项单测 9 项通过。
- 本次未上传发布、未打 Git tag，未提交版本改动；本机验证不代表干净环境、跨显卡认证或第三方公开分发授权。

以下为历史记录。

2026-09-10 维护补充：按维护者指定，深度下线与 NVOFA 候选统一归入 v2.1.2 源码版本，
NVOFA 已写入默认 `mods/enhancement`，开发入口为根目录 `run.bat`。见 [集成实测](../experiments/NVOFA_INTEGRATION.md)、
[深度状态](../experiments/DEPTH_REFERENCE_STATUS.md)。尚未生成新的三种完整发行包/分卷清单，
下方体积与 SHA 仍是历史数据，不作本候选的发布数据。

历史记录日期：2026-09-09。当时源码版本：v2.1.1（按维护者指定编号）。下文 v2.2.0 为同日更早的实测基线，保留原始名称、体积与哈希；v2.1.1 三种发行形态见后文 E-01～E-03。

## 已确认原则

### 本地完整版：2026-09-10 / PKG-002 / v2.1.2

- 在上述基础包上使用当前已验证 NVOFA 网格 4/2/1 组件，worker SHA-256 `56d36aa26334d4caa8ac70b881717f17d71045e02933cba2dd38c6379928167b`，同步脚本旧哈希锁定与发行说明；未重建或裁剪组件。仅附原始 RAFT-Large 权重，递归排除 DAV2 权重。
- 输出目录 `dist/v2.1.2-editions/`；ZIP64 / Deflate level 6。完整版 ZIP 为 `DLSS5Tool-v2.1.2-win64-full.zip`：3,283,448,048 B（约 3.06 GiB），解压 5,247,862,043 B（约 4.89 GiB），3631 个文件；SHA-256 `4536c52998bac8224123e1362ec1a3005ccde5ad193e0d0f3473c03da06aed8d`。
- 配套附加包 ZIP 3,053,774,326 B，解压 4,781,518,435 B，2412 个文件；SHA-256 `a4439423525817319c79a180b56c622b9b7fad585d953ba687c5e0ff8a7c7797`。流程另生成含分发说明的轻量包与两卷式完整／附加包，均未上传。
- 逐文件大小／SHA 清单在 `verification/*-files.json`，完整校验报告在 `package-report.json`，归档校验值在 `SHA256SUMS.txt`。所有 ZIP CRC 校验通过，完整版与轻量＋附加包逐文件精确叠加一致。
- 本机 `scripts/verify_editions.py` 通过：冻结轻量版基础诊断成功、缺光流组件时明确失败；冻结完整版与叠加安装诊断输出一致，安装后的 RAFT 连续帧与旧深度模式映射检查通过。报告：`output/verify-v2.1.2-editions/report.json`。
- 另对完整版执行 NVOFA 1×1 禁止回退的两帧就绪检查，确认实际 `flow_backend=nvofa`、`flow_grid=1`、CUDA RTX 4070 SUPER；冻结完整版 NVOFA 单帧诊断通过。专项打包回归 9 项通过。本机验证不是干净环境、跨显卡认证或公开分发许可审核。

### 本地基础包复打：2026-09-10 / PKG-002 / v2.1.2

- 源码基点：`5e88370`；使用 `scripts/build_release.ps1 -SkipInstall -SkipTests`，复用 Python 3.13.3 / PyInstaller 6.22.2；构建前完整回归 409 项，401 项通过、8 项因可选依赖缺失跳过。
- 产物：`dist/DLSS5Tool-v2.1.2-win64.zip`；可运行目录：`dist/DLSS5Tool-v2.1.2/`。仅基础轻量包，文件清单按 `packaging/DLSS5Tool.spec` 与 `scripts/build_release.ps1` 收集，不含增强组件、Torch、模型、用户设置或实验素材；未实施依赖裁剪。
- ZIP 实测 230,687,409 B（约 220.00 MiB），解压逻辑体积 466,319,973 B（约 444.72 MiB），1232 个归档条目；压缩方式为 PowerShell `Compress-Archive -CompressionLevel Optimal`。
- SHA-256：`df7a28a8a2787dee5e4d308c516959370e827ea0bd9e05d54c3556d2a13db82d`。
- 验证：发行内容隔离、ZIP 逐文件 CRC、EXE 文件／产品版本 2.1.2 均通过；冻结程序 v2 后端在关闭光流的合成 640×360 单帧诊断通过，输出 SHA-256 为 `329A1278081892CFD4A09ED79152CEA0FBFC7B13571689D9169440A178FE1D93`。本地诊断记录在 `output/package-v2.1.2-check/`，不进入发行包。
- 当前默认参数已固化；轻量包缺少光流组件时仍经启动检查后关闭并提示。未构建完整包或附加包，未上传发布；本机基础诊断不代替干净环境、完整 GUI 导出及跨显卡验收。

**开发环境可以保留全组件；面向用户的发行包必须按实际功能需要尽量轻量、精简。**
开发便利不等于发行依赖，不能把开发环境或整个开发机 `mods` 直接作为正式发行清单。
轻量化不能以静默降低画质、减少既有功能、破坏兼容性或要求用户额外安装 Python、
PyTorch、CUDA Toolkit 为代价。显卡驱动及已声明的系统运行库要求仍单独说明。

本文件是后续打包工作的维护入口。开发环境保留全组件，基础包和完整模型包分开管理。
2026-09-09 已按用户决定放弃推理运行库裁剪版本，相关实现和实验产物已回滚；
原始组件、模型、基础包和原完整模型包保留。

## 环境与发行边界

| 对象 | 允许或需要保留 | 发行约束 |
| --- | --- | --- |
| 开发环境 | 完整 PyTorch/CUDA、模型源码、多个模型、调试和性能分析工具、测试环境 | 可以全组件；不为缩小发行包而删除开发依赖、模型或备份 |
| 基础便携包（默认下载） | GUI、DLSS/VSR、媒体处理所需运行文件与用户说明、许可 | 不带 Torch、增强工作程序、深度/光流模型；引导关闭时独立可用 |
| 可选增强组件 | 经验证的推理程序、必要依赖、协议描述、许可 | 与基础包分开构建；目标是最小可用推理依赖集，不照搬开发环境；不要求用户安装 Python/PyTorch/CUDA Toolkit |
| 可选模型包 | 用户明确选择的兼容权重与来源/许可说明 | 与运行组件分开统计；不默认捆绑所有型号；更换小模型或精度需作为显式方案验证 |
| 完整组合包 | 基础包＋已验证增强组件＋明确列出的模型 | 作为可选组合，不取代轻量默认包；公布压缩和解压体积；许可审查完成前仅供本地测试 |
| 开发与用户数据 | 源码、SDK、实验报告、测试媒体、旧组件、设置、队列、缓存等 | 不混入发行包；必要运行资产和用户文档按明确清单收集 |

## v2.2.0 体积基线

记录口径：2026-09-09 本机实际构建，ZIP 使用 Deflate level 6；MiB = 2^20 字节，
GiB = 2^30 字节。解压体积是文件逻辑长度合计，不是文件系统“占用空间”。
后续比较需记录相同口径、依赖版本、组件及模型构成，不把估算写成实测。

| 编号 | 产物/组成 | ZIP 实测 | 解压实测 | 说明 |
| --- | --- | --- | --- | --- |
| B-01 | v2.2.0 基础包，不带增强组件/模型 | 229,652,010 B（219.01 MiB） | 466,311,878 B（444.71 MiB） | 默认轻量发行形态 |
| B-02 | v2.2.0 完整模型本地测试包 | 4,528,719,516 B（4.22 GiB） | 6,588,262,771 B（6.14 GiB） | 基础包＋现有 CUDA 组件＋RAFT-Large＋DAV2-Large＋本地测试说明 |
| B-03 | 现有 CUDA 增强组件，不含权重 | 未单独压缩测量 | 4,759,447,748 B（4.43 GiB） | 复用现有冻结组件；Torch 2.8.0+cu128、CUDA 12.8 |
| B-04 | Depth Anything V2 Large 权重 | 未单独压缩测量 | 1,341,395,338 B（约 1.25 GiB） | `depth_anything_v2_vitl.pth` |
| B-05 | RAFT-Large 权重 | 未单独压缩测量 | 21,106,607 B（约 20.13 MiB） | `raft_large_C_T_SKHT_V2-ff5fadd5.pth` |

B-03 中 `torch` 目录约 4316.85 MiB，约占组件的 95%；OpenCV 约 111.76 MiB，
增强 EXE 约 31.98 MiB。主要体积来自通用运行库，不是业务代码或权重。
已检查 `torch_cuda.dll` 的直接导入：包括 cuSPARSE、cuFFT、cuSOLVER、cuDNN、
cuBLAS/cuBLASLt 和 `torch_cpu.dll`。不能仅因业务代码没有显式调用某库就删除它；
还需核对延迟加载、动态加载和不同推理配置下的依赖。

产物校验索引（产物本身不提交 Git）：

| 文件 | SHA-256 |
| --- | --- |
| `DLSS5Tool-v2.2.0-win64-no-models.zip` | `170fdab302d4bd0e21d70f770bce0211b51ee605c3154c4592052e0e963eb6a7` |
| `DLSS5Tool-v2.2.0-win64-full-models-local-test.zip` | `6ddd326215a68ba707635d8cc569af7a31a966ca479cb821c1f83ce69b21aa2a` |

本次验证：335 项单元测试中 329 项通过、6 项跳过；两个 ZIP 的逐文件 CRC 校验通过；
基础包诊断、缺组件提示、冻结主程序调用完整组件以及 GPU 双模型连续帧推理通过。
GPU 验证设备为 RTX 4070 SUPER，不代表其他显卡和驱动已通过。
现有完整组件的许可归档尚未补齐，完整包仍是本地测试产物，未公开发布。

## 轻量化任务索引

状态约定：已记录 / 待验证 / 实施中 / 已验证 / 不采用。只有证据与验收齐全才标为已验证。

| 编号 | 优先级 | 工作项 | 状态 | 验证或完成依据 |
| --- | --- | --- | --- | --- |
| PKG-001 | P0 | 开发全组件与发行最小依赖分离 | 已记录 | 本文边界；后续修改构建流程按此执行 |
| PKG-002 | P0 | 建立 v2.2.0 体积和功能基线 | 已验证 | B-01～B-05、归档哈希及上述本机验证；不代表轻量化完成 |
| PKG-003 | P0 | 审计增强组件收集清单和 DLL 依赖 | 不采用 | 本轮裁剪收益不足，用户决定放弃该版本；不继续推进 DLL 裁剪 |
| PKG-004 | P0 | 保持现有模型/精度/功能的保守裁剪 | 不采用 | 仅节省约 331 MiB 运行库，用户决定回滚；完整模型包保留原推理组件 |
| PKG-005 | P0 | 将发行文件清单、体积报告和回归接入构建 | 待验证 | 本轮精简构建入口已撤回；后续如需通用发行体积记录另行实施，不自动重启裁剪 |
| PKG-006 | P1 | 评估专用推理后端及模型转换 | 待验证 | 仅在保守裁剪不足时评估 ONNX Runtime 等；核查深度/光流、可调迭代和输入尺寸、设备行为、速度及数值一致性，不承诺目标体积 |
| PKG-007 | P1 | 评估权重轻量化选项 | 待验证 | 小模型、FP16 或量化作为独立显式选项；另测画质/时序/性能，不冒充运行库裁剪、不静默替换默认模型 |
| PKG-008 | P0 | 增强组件及权重的发行许可归档 | 待验证 | v2.1.1 完整版／附加包已归档上游许可原文、依赖 NOTICE 和模型来源；Large 为 CC-BY-NC-4.0。本机打包通过不等于公开分发授权完成 |

PKG-003/004 已放弃，不再按原裁剪路线推进；PKG-008 仍是公开分发前置条件。
PKG-006、PKG-007 属于另行评估的改造，不是本轮记录已授权或已实施的变更。

## 裁剪版验收与后续记录

- 在新输出目录构建；保留开发环境和未裁剪基线，不覆盖原模型、组件及已有产物。
- 基础包继续通过发行隔离检查；不因增强依赖进入开发环境而被隐式收集。
- 验证启动、诊断、DLSS/VSR、预览和图片/视频导出等本次裁剪可能影响的功能。
- 增强包验证仅光流、仅深度、混合、连续帧/重置，以及承诺支持的精度、迭代、尺寸、缓存和执行模式。
- 在没有 Python/PyTorch/CUDA Toolkit 的干净环境验证；本机仅清理 PATH 的测试不能替代干净环境和支持范围内的显卡/驱动测试。
- 比较同素材同设置下的输出、时序、速度和显存；涉及数值变化先明确允许误差，不能仅以“启动成功”验收。
- 保留缺组件、错权重、不支持设备及显存不足时的明确错误；不静默降精度、换模型或退回 CPU。
- 完成归档 CRC、SHA-256、许可检查；同时报告下载和解压体积。更换压缩格式只算下载优化，不算安装体积减少。
- 每次实验按任务编号追加：日期、源码版本、依赖/构建参数、删改清单、前后字节数、验证环境、结果与产物/报告位置。未通过的候选记录原因，不进入发行清单。

## 复打记录：2026-09-09 / PKG-002

当时按 v2.2.0 工作区源码执行 `scripts/build_release.ps1 -SkipInstall`，复用现有构建依赖，未实施
PKG-003/004 的依赖裁剪。产物为 `dist/DLSS5Tool-v2.2.0-win64.zip`，可运行目录为
`dist/DLSS5Tool-v2.2.0/`；不含模型、Torch、增强组件或本索引。

| 项目 | 本次实测 | 相对 B-01 |
| --- | --- | --- |
| ZIP | 230,674,849 B（219.99 MiB） | +1,022,839 B |
| 解压后 | 466,312,918 B（444.71 MiB） | +1,040 B |
| SHA-256 | `8a52bd38401787ddd6425b5176ab73879fa80de8a53155d158af970ca29e8b62` | 新产物校验值 |

本次 ZIP 使用构建脚本的 PowerShell `Compress-Archive -CompressionLevel Optimal`，
与 B-01 的 Python ZIP 压缩实现不同，压缩体积变化不能视为依赖裁剪结果。
验证：335 项测试中 329 项通过、6 项跳过；发行内容隔离及 ZIP 逐文件 CRC 通过；
冻结主程序的 v2 后端基础单帧诊断成功，输出哈希与上一基础包诊断一致。
这是基础包复打，不是增强组件裁剪版，也没有重打完整模型包。

## 复打记录：2026-09-09 / v2.1.1 三种发行形态

按用户决定放弃运行库裁剪后，从已验证的 v2.1.1 基础包、优化推理组件和原始 Large 权重生成三种包，不下载、不替换源码部署组件、不裁剪 Torch。完整版文件清单等于轻量版叠加附加包。ZIP 为 Python ZIP_DEFLATED level 6、ZIP64。

输入：基础包 `dist/DLSS5Tool-v2.1.1/`（隔离检查通过）；组件 `guidance_worker.exe` SHA-256 `ae3d29343f669f8d0741e8fe4673afe3bf49ace9135feacfa1f11e6d8d545732`；`raft_large_C_T_SKHT_V2-ff5fadd5.pth` / `depth_anything_v2_vitl.pth` 未改字节。

| 编号 | 产物 | ZIP 实测 | 解压实测 | 说明 |
| --- | --- | ---: | ---: | --- |
| E-01 | 轻量版 `DLSS5Tool-v2.1.1-win64-lite.zip` | 229,675,288 B（219.04 MiB） | 466,374,724 B（444.77 MiB） | 1220 个文件；GitHub 默认附件名 `DLSS5Tool-v2.1.1-win64.zip`，哈希相同 |
| E-02 | 附加包 `DLSS5Tool-v2.1.1-win64-addon.zip` | 4,299,307,579 B（4.00 GiB） | 6,122,992,988 B（5.70 GiB） | 2413 个文件，仅 `mods/`；分三卷约 1900 MiB |
| E-03 | 完整版 `DLSS5Tool-v2.1.1-win64-full.zip` | 4,528,978,230 B（4.22 GiB） | 6,589,358,904 B（6.14 GiB） | 3632 个文件；轻量＋附加包精确叠加 |

校验值（ZIP SHA-256）：

| 文件 | SHA-256 |
| --- | --- |
| `DLSS5Tool-v2.1.1-win64.zip` / `-lite.zip` | `23a8154307e46340ff6cbcaecf6c6e3fa09e87ee1609bfcb7429fa1566453f5d` |
| `DLSS5Tool-v2.1.1-win64-addon.zip` | `b1a6c340963e954ea9936255bbe11fcee80c7143823d64cd69068e2a12867392` |
| `DLSS5Tool-v2.1.1-win64-full.zip` | `c32c7d38390d30105ecb30a205cb3eae06c51d62b6ee7a4fc1fc4ad972e5f4ef` |

分卷与本机报告位于 `dist/v2.1.1-editions/`（产物不提交 Git）。2026-09-09 本机验证：轻量 ZIP＋附加包解压后文件清单与完整版逐文件一致；冻结轻量版在关闭推理时诊断通过、缺少组件时拒绝启用；完整版与「轻量＋附加包」诊断输出哈希均为 `E5664B85EDD2AA3AA809BADD70943228571EDAC7B73F940EB3B146A0BE654D17`；附加包在 RTX 4070 SUPER 上仅光流／仅深度／混合三种模式均能加载并产出预期非零图。这不是干净环境或全部显卡认证。公开上传前须复核 NVIDIA／CUDA／FFmpeg 条款及 Depth Anything V2 Large 的 CC-BY-NC-4.0。

## 相关文件索引

| 入口 | 用途 |
| --- | --- |
| [CONTRIBUTING.md](../../CONTRIBUTING.md) | 开发与提交约定 |
| [scripts/build_release.ps1](../../scripts/build_release.ps1)、[packaging/DLSS5Tool.spec](../../packaging/DLSS5Tool.spec) | 基础包构建与依赖收集 |
| [scripts/check_release_contents.py](../../scripts/check_release_contents.py)、[tests/test_release_packaging.py](../../tests/test_release_packaging.py) | 基础发行内容隔离及打包契约测试 |
| [scripts/package_editions.py](../../scripts/package_editions.py)、[scripts/verify_editions.py](../../scripts/verify_editions.py)、[scripts/Join-ReleaseArchive.ps1](../../scripts/Join-ReleaseArchive.ps1) | 轻量／完整／附加包、分卷、本机叠加验证与可选分卷合并 |
| [scripts/build_enhancement.py](../../scripts/build_enhancement.py)、[packaging/GuidanceWorker.spec](../../packaging/GuidanceWorker.spec) | 独立增强组件构建，保留完整推理依赖 |
| [mods/README.md](../../mods/README.md) | 用户组件布局、自动检测和模型替换说明 |
| [docs/guidance/ENHANCEMENT_PACK.md](../guidance/ENHANCEMENT_PACK.md)、[docs/guidance/GPU_GUIDANCE.md](../guidance/GPU_GUIDANCE.md) | 历史组件构建与 GPU 验证记录，注意文中日期与适用范围 |
| [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) | 第三方许可与分发边界 |

本索引是开发维护文档，不加入用户发行包；基础包现有根目录开发文档隔离检查应继续拒绝它。
