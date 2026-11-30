# 文件级更新（schema 1）

状态：v2.2.0 首次引入；本地打包不等于已上传发布。旧便携包不具备此功能，须先手动安装 v2.2.0。不得用同一版本号重发不同内容并指望版本比较触发更新。

## 分发方案

后续任意旧版本直达最新版的方案见 [通用更新器设计](UNIVERSAL_UPDATER_DESIGN_20261116.md)，
目前已有 [Velopack 可选实验接入与验证](VELOPACK_VALIDATION_20261116.md)，尚未切换正式发行，
不改变下述 schema 1 的行为或 `previous-release` 打包策略。

采用**明确源版本 → 目标版本、明确 lite/full 的变化文件包**，不是二进制差分，也不是任意本地状态的逐文件 CDN 同步。相同依赖无需重新传输；全部变化文件集中成单个 ZIP 容器，扩展名为 `.dlssupdate`，避免旧更新器将它误选成完整 ZIP。跨多版本升级需发布直达目标版本的包；没有匹配包就回退手动整包升级，不自动串联升级链。

既有逐文件 SHA-256 清单理念被复用，生成器从两套已验证、只读的正式解压目录重新取清单，确保所用字节与实际包一致。完整包等于轻量包叠加同版本附加组件，故轻量＋附加包也匹配 full；不需要凭目录名推测发行版。

两个端点都必须含 `DLSS5Update.exe`；没有助手的旧包只能先手动安装新发行包。组件协议、依赖兼容性仍须通过发行测试，不能只凭程序版本号推断兼容。禁止从用户正在使用的安装目录生成基线。

## 构建与上传（不自动发布）

### 固定打包工作流（防遗漏）

当前生效的精简执行清单见 [本地打包与发布操作规程](RELEASE_PLAYBOOK.md)；下文保留完整机制说明与历史版本上下文。

v3.1.7 已完成本地三形态打包、冻结程序实机自检与真实升级验收，七个必需附件已按维护者授权上传至 GitHub 草稿（ID `463367066`，本地构建提交 `33a8232`，远端暂关联既有提交 `f87aa77` 待授权推送），远端大小/SHA256 与正文核验通过；保持草稿未公开发布。详见 [v3.1.7 打包记录](V317_PACKAGING_20261130.md)。

上一正式版为 **v3.1.6**（已于 2026-11-22 公开发布），GitHub 附件摘要、整包与 lite/full 解压基线均重新核验。本次仅生成 **v3.1.6 → v3.1.7** 的 lite/full 两种增量，均由 v3.1.6 的旧冻结更新助手实际安装通过；v3.1.7 新基线已验收登记。

历史构建及升级记录见 [v3.1.6](V316_PACKAGING_20261122.md)、[v3.1.5](V315_PACKAGING_20261116.md)、[v3.1.3](V313_PACKAGING_20261111.md)、[v3.1.2](V312_PACKAGING_20261110.md) 和 [v3.1.1](V311_PACKAGING_20261028.md)。下文旧版本示例保留为工作流说明；实际支持范围始终读取 `packaging/update-policy.json`。

维护者于 2026-10-28 确认：后续默认只上传安装包、分卷和必需增量包。
`Join-ReleaseArchive.ps1`、`RELEASE_NOTES_vX.Y.Z.md`、`SHA256SUMS.txt` 及打包报告保留在本地；
不自动将这些辅助文件作为 GitHub 附件，也不自动删除历史已上传附件。SHA256 校验和上传集合检查保持必需。
发布正文的「下载选择」固定采用 [维护者认可的模板](RELEASE_NOTES_TEMPLATE.md)，仅保留四类下载条目。维护者于 2026-11-10 删除了其后的手动换 DLL 和分卷解压两段固定说明，后续发布不再自动附加。
维护者在正式发布后修改网页正文时，将认可文案同步到源说明及后续模板；既有正式归档、基线与历史附件保持原样，后续新包再生成一致的文案副本。

维护者于 2026-09-19 将 `packaging/update-policy.json` 的支持策略定为 `previous-release`：
**每次只为上一个正式版本生成 lite/full 两个增量包**，更早版本使用整包升级，不自动串联升级链。
v3.0.3 的源版本是正式 v3.0.2，基线为 `E:/dist/DLSS5Tool/v3.0.2/editions`。
该目录的 lite ZIP、full/addon 分卷已与 GitHub 正式 v3.0.2 附件 SHA256 对齐，并逐文件核验了归档、清单和解压目录，见 [v3.0.3 打包记录](V303_PACKAGING_20261020.md)。
历史 v3.0.0 → v3.0.1 增量的本地字节与线上摘要不一致，不用作新基线；证据见
[v3.0.1 正式基线核验](v302-20261019/v301-official-baseline-check.json)。不能仅凭这一差异认定旧升级失败的原因。
v2.2.0/v2.2.1 已退出本次支持范围，不恢复其已删除目录；v2.2.0 仍是更新器首次引入版本。
后续版本不允许缺少增量包却完成打包。此工作流在**本地三形态打包入口**执行，GitHub Actions 的测试发现机制会运行工作流单测，但不会自动发布。

1. 更新目标版本资源和 Release notes，阅读卫生守则、检查容量、登记任务目录。
2. 主程序构建前先做只读基线检查，例如准备 v3.0.3 时：

   ```powershell
   .venv/Scripts/python.exe -B scripts/release_updates.py --preflight-version v3.0.3
   ```

3. 通过 `scripts/build_release.ps1` 构建新基础包（复用 `.venv`，选择全新输出），然后使用
   `scripts/package_editions.py --base ... --component ... --models ... --licenses ... --output ...`
   完成三形态打包。**无需额外手动调用差异包脚本**：入口默认读取策略，先核验选中基线的实际文件，
   再构建完整包及选中的上一个正式版本到当前 `APP_VERSION` 的 lite/full `.dlssupdate`。
4. 增量包自动进入 `github-assets`、`SHA256SUMS.txt`，同时写入
   `package-report.json` 的 `incremental_updates`（源版本、形态、大小、SHA）及 `README-UPLOAD.txt` 必传列表。
   任一形态生成或校验失败，命令失败，不打印 `DONE`。失败目录不能上传，不能删策略条目来绕过失败。
5. 打包入口自动执行最后一道检查；手动上传前再次运行：

   ```powershell
   .venv/Scripts/python.exe -B scripts/release_updates.py --check-upload "新发行目录/github-assets"
   ```

   检查器核对策略与报告覆盖的旧版本集合，以及每个版本的 lite/full 附件、SHA、大小、清单版本/形态和 SHA256SUMS。
   上传仍需维护者确认，上传后核对 GitHub API 附件 digest。
6. 新版完成冻结程序、组件与升级验收后，将其版本和正式 `editions` 路径加入策略 `baselines`，
   使下一次发版仅选该版作为增量源。当前目标自身的登记不影响本次上传集合复验；
   不自动将尚未验证的候选登记为基线，也不自动删除旧目录。

路径迁移时可重复传 `--update-baseline "旧版editions新位置"`（预检和三形态打包均支持）。
参数只能重定位策略选中的版本，不能拿另一版本覆盖。`previous-release` 不因文件缺失自动回退到更老基线。

**首次例外**：重建 v2.2.0 时必须显式传 `--initial-update-baseline`（预检和三形态打包都传）。
仅策略中的首个更新器版本允许此例外，后续版本使用会报错。已有 v2.2.0 发行包保持原样；
它早于此工作流，没有 `incremental_updates` 字段，不应用新检查器为其补造历史成功记录。
历史命令记录保留用于追溯；如重新构建首次基线，须补此参数并使用全新输出。

### 底层单包工具（维护与测试用）

先阅读 `docs/development/REPOSITORY_HYGIENE.md`，检查磁盘和 tmp 容量，登记任务目录与峰值。复用已有 `.venv`。基础构建入口 `scripts/build_release.ps1` 会调用 `scripts/build_update_helper.ps1` 将独立 one-file 助手放到主 EXE 旁；不复制主程序的 `_internal` 给助手。助手不依赖系统 Python、Torch 或系统安装脚本。

以下工具由上述工作流自动调用；仅在独立维护/测试时手动使用，不能代替三形态打包和上传集合检查。完成两个端点的冻结程序/组件验证后，可针对单个形态运行（路径和版本为占位符）：

```powershell
.venv/Scripts/python.exe -B scripts/build_file_update.py `
  --before "已验证旧版轻量目录" --after "已验证新版轻量目录" `
  --from-version vX.Y.Z --to-version vX.Y.N --edition lite `
  --output "tmp/任务-日期/update-lite"
```

full 使用两套对应的完整目录、`--edition full` 和新的输出目录。生成器拒绝覆盖输出或将输出放进输入目录；它只读取输入，直接写变化文件 ZIP，不复制运行环境。生成前打印估算体积和剩余空间，至少保留预计峰值＋15 GiB 余量；发布者仍须核查仓库 tmp 总量。超出客户端 2 GiB 单附件支持范围时停止，保留整包方案，不发布失败候选。

输出：

- `DLSS5Tool-vX.Y.Z-to-vX.Y.N-win64-lite.dlssupdate`（或 full）；
- `update-report.json`：实际 SHA-256、大小、变化/移除文件数量、未发布标记。

只将通过验收的 `.dlssupdate` 加到**目标版本** GitHub Release，保留现有轻量 ZIP、完整分卷、附加包作为新安装和失败兜底。必需源版本由策略维护，差异生成和上传目录收集已自动化，但不自动上传。检查 GitHub Release API 返回此附件的 `digest=sha256:...` 与本地报告一致；若没有合法 SHA-256、没有精确版本/形态名称或 URL 不属于本仓库此 tag，客户端不自动安装，转整包。此首版以官方仓库 HTTPS/API 附件摘要为信任根，不宣称具备独立签名、抵御仓库账号被攻陷的能力。

## 校验与受管范围

`manifest.json` 含 `schema/from/to/edition/before/after`；两个完整文件清单均记录 `{size, sha256}`。`payload/` 只能包含 after 中新增/变化的文件，before 独有文件视作待移除的官方旧文件。

客户端先校验整个下载的官方 SHA-256，再验证清单、严格路径、Windows 大小写冲突、设备名、ADS、越界、归档条目、解压体积与每个文件 SHA-256。仅根目录明确文件白名单、`_internal/`、`licenses/`、`mods/README.md` 可受管；full 额外管理 `mods/enhancement/`、`mods/models/`、附加包说明。设置/队列/输出、`mods/nvngx_dlssnr.dll` 等不在受管范围。未知文件不主动删除；自定义文件与新官方路径冲突时拒绝覆盖。目录联接、符号链接、硬链接均拒绝参与更新。

下载后及安装前检查运行文件基线，包括未变化的运行依赖。源码新增以下**未发布**的文件分类策略
（[最终修复与完整校验范围](UPDATER_FILE_POLICY_20261116.md)）：

- README、更新日志、使用说明、许可证、第三方声明及附加包说明不作为本地安装一致性的前提，
  不论本次发行是否改动它们。本地缺失、清空、编辑、换行变化或安装期间编辑均不触发整体拒绝/回滚。
- 未改过的官方文档随增量更新、备份或移除；本地有修改、主动删除或新路径碰到已有文档时保留原状态。
  只有需要同步文档时才读取本地字节来决定是否保留；匹配失败或文档读写失败不阻断运行文件更新。
- 分类覆盖受管路径中的 Markdown/RST/PDF，以及明确命名的 README、LICENSE、NOTICE、COPYING、
  AUTHORS、许可文本及附加包说明；不跳过整个 `_internal`、`licenses`、mods 或所有 TXT。
  程序、助手、DLL/PYD、Python 代码、模型、运行配置、组件 JSON 和依赖元数据仍严格校验。
- 本地目录、链接、重解析点和硬链接仍按路径安全规则拒绝。正式发行基线、完整清单、下载摘要、
  payload（包括被保留文档的 payload）及实际参与事务的回滚备份继续校验，不删减正式清单来绕过旧客户端。

已发布的 v3.1.3/v3.1.4 不含上述规则；旧主程序与旧助手都可能阻断更新。
只重打目标增量包或删清单项无法修复旧客户端。受 Issue #14 影响时，关闭程序并备份本地 README，
从官方 v3.1.3 整包仅恢复 `mods/README.md` 后重试；或使用 v3.1.5 对应形态整包升级。
不要清空整个 mods、覆盖自定义 DLL/模型、修改正式基线或减弱下载摘要校验。

既有运行库兼容例外是
`_internal/nvngx_dlssnr.dll`：当官方 before/after 清单中该文件完全相同时，允许本地为不同的非空普通文件，
并原位保留；不覆盖、不迁移，也不改动 `mods` 中的版本。安装完成时仍核对其与安装前的实际内容一致。
该文件缺失、为空、为目录或链接，或本次发行需更换/移除它时，不适用例外；其他运行文件的缺失或修改仍停止更新。
正式发行基线预检、下载摘要、payload、更新助手及回滚备份校验不放宽。
运行库自定义仍推荐放 `mods`。自定义外置组件目录需人工升级；新安装/移除本地组件导致形态变化也会停止。

此兼容逻辑必须同时包含在主程序和更新助手中。已安装的旧版（包括原版 v2.2.2）仍执行旧校验，
仅重新打目标版本的增量包不能修复旧客户端；这类用户当前需恢复官方旧版内置 DLL（自用版本保留到 `mods`），
或使用对应形态的新整包升级。不得修改正式旧版基线或删减增量清单来绕过旧校验。

## 安装事务与恢复

用户确认下载后只写 `.dlss5-update`。安装前第二次确认；父进程完全退出且取得安装互斥锁后，助手重新校验运行基线，选择本次实际要写的文件，复制其旧字节到备份并刷盘，逐次记录写入意图，再使用同盘临时文件替换。安装结束检查目标运行文件，文档不参与安装后强制一致性校验；成功显示提示并由用户手动重启，不自动运行下载的主程序。

状态：`failed`（准备未完成/未替换）→ `ready` → `waiting` → `applying` → `complete`；出错进入 `rolled_back` 或 `recovery_needed`。助手文件来自已安装旧版，不执行归档中的脚本。安装前 120 秒未等到父进程退出则恢复 ready；同安装目录通过 Windows 命名互斥锁防止并发 GUI/助手，事务目录另有进程锁。

普通 I/O 错误会回滚已经尝试替换的文件；不可恢复错误保留日志和备份。进程异常退出后的 `applying` 状态会阻止 GUI 启动。关闭主程序和其他助手后，按真实绝对路径执行：

```powershell
& "安装目录/.dlss5-update/DLSS5Update.exe" --root "安装目录" --recover
```

中断在 waiting 时只恢复为 ready，不修改程序；中断在 applying 时按已刷盘的 `journal.json` 回滚。恢复可重试，备份校验失败或路径变成链接时拒绝恢复并报告。不保证在硬盘损坏/掉电破坏文件系统时总能自动恢复，也不替代旧完整包保留策略。

成功备份不自动删除；用户下次更新时明确确认后清理。仅 `complete/rolled_back/ready/failed` 可清理；正在安装或待恢复时禁止清理。未确认不创建第二套候选。取消下载可能保留暂存，同样确认后清理。请勿删除整个程序目录或用户 mods。

## 验证入口

正式打包还应先核对 GitHub Release API 的附件摘要，再对真实源版本执行安装验收：
`scripts/verify_release_baseline.py` 核验正式附件与基线，
`scripts/verify_release_upgrade.py --before ... --after ... --asset ... --edition lite --output ...`
在全新的任务副本中运行旧版冻结助手，检查目标、备份及用户文件保留；full 必须独立执行一次。
一次只保留一个安装验证副本，归档小报告后再按仓库卫生守则清理；不要在正式旧基线上运行安装。
同一命令加 `--case used-install`，可验证缺失的 `mods/README.md` 及改过的 `README.md` 在升级后保持原状。
加 `--case damaged-executable`，可验证旧助手在受管主程序于准备后受损时拒绝更新，
并核对安装文件、替换日志和备份目录。每种场景使用全新的输出目录。

`scripts/build_update_helper.ps1` 在冻结后强制执行两个合成事务：lite 缺失文档、full 修改文档，
目标版本同时修改 README、更新日志、许可、声明和使用说明；同时验证旧内置自定义 DLL、mods DLL、设置及回滚备份。
主构建的 `-SkipTests` 不会跳过此门禁，
任一失败都中断构建。验收目录位于已登记的构建 WorkDirectory 内；重建时使用新目录或先安全清理
本任务旧探针，不能复用一份旧成功报告。`probe_file_update.py` 的 `--readme-state`
另支持 official/empty/crlf，`--edition` 指定 lite/full；这些检查不依赖 Python assert 开关。

发行验收必须分别记录：干净旧版升级、使用过的旧安装（说明缺失/修改）、执行代码受损拒绝、
以及旧助手兼容边界。旧版不支持文档例外时，记录安全拒绝与恢复官方文档/整包升级路径，不能将
新源码或新助手的通过结果当成已发布旧客户端已修复。源码定向测试由现有 CI 自动发现；
`--check-upload` 和干净基线升级通过不能代替上述兼容性验收。

```powershell
.venv/Scripts/python.exe -B -m unittest tests.test_delta_update tests.test_update_helper tests.test_gui_updates tests.test_updater tests.test_release_packaging tests.test_i18n
.venv/Scripts/python.exe -B scripts/probe_file_update.py --helper "助手 EXE" --output "全新任务内探针目录"
```

单测覆盖版本/形态、摘要、额外归档条目、非法路径、冲突、自定义数据、全量基线、本地/暂存修改、取消、磁盘不足、替换失败回滚、进程中断恢复和 Windows 互斥/父进程等待；GUI 契约测试确认双重确认、忙碌不退出、助手就绪后才退出。冻结助手探针只使用合成字节，不能代替正式发行 GUI/GPU、真实版本差异包及干净机器验证。

2026-09-20 源码兼容性验证：上述六个测试模块加 `tests.test_release_updates` 共 99 项通过。
新增覆盖 lite/full 保留旧用户内置运行库（含与 mods 并存）、缺失/空文件/目录/硬链接拒绝、
官方运行库变化时保持严格校验、安装中变动检测及失败回滚。只读检查现有 v2.2.2 → v2.3.0
的 lite/full 增量清单，确认运行库 before/after 相同且不在 payload 中；未修改这些发行产物，未重建冻结客户端。
