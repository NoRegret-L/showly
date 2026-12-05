# Build123 / 0.9.3.99 — 三维对齐实施计划

## 基线与范围

- 开发起点：已发布 Build122 `750ab9938c20a0a3fe763f9a595f72f58533e49c`（tag `harmonyos-v0.9.3.98-b122`）。
- 新分支：`harmonyos-build123`，仅在此分支开发，不打 tag、不改历史标签、不覆盖已发布构建。
- 版本：versionCode 123 / 0.9.3.99，四处版本配置已同步（app.json5、package.json、entry/oh-package.json5、BuildInfo.ets）。
- Android 上游观察基线：`UPSTREAM_BASELINE = bc77b738346e4a68be53241e4de2a156e2f1215c`，保持不变。
  - 说明：「基线」含两个概念。开发起点=Build122（本分支父提交）；Android 上游观察基线=bc77b738（CI 漂移检测的参照）。二者不可混同；把上游基线设为鸿蒙 SHA 会破坏 `git ls-remote trakt/showly master` 的漂移检测语义。
- 目标：性能对齐优先；业务与数据逻辑严格对齐；界面布局/交互/功能分布对齐；保留同步安全机制；持续优化 CI。

## 差异分析依据（源码级，非臆测）

### 界面 / 交互
- Android `ShowContextMenuViewModel.kt`（`trakt/showly` @ bc77b738）定义 5 组共 10 个动作：
  moveToMyShows / removeFromMyShows、moveToWatchlist / removeFromWatchlist、
  moveToHidden / removeFromHidden、addToTopPinned / removeFromTopPinned、
  addToOnHoldPinned / removeFromOnHoldPinned；由 `ShowContextMenuBottomSheet.kt` 统一呈现。
- 鸿蒙 `TitleMembershipActions.ets` 当前只有「追剧 + 待看」两组常驻按钮，缺隐藏/置顶/暂缓入口。
- 数据层已具备能力：`Index.ets` 内有 `hiddenIndex: Set<string>` 与 `ProgressFlag(pinned/held)`，无需新增权威存储。
- `BUILD122_COLLECTION.md` 明确记录：`Movie hidden conversion and full context-menu parity deferred`。

### 业务
- `BUILD119_COLLECTION_ACTIONS.md`、`BUILD122_COLLECTION.md` 记录的延期项：
  - unwatched-only 目录清理（未观看剧集目录清理）；
  - 原版一步 unhide+join（鸿蒙当前两步，第二步失败会留下已 unhide 状态）；
  - 原子 metadata+pin 提交（鸿蒙当前分离事务 + recovery receipt 兜底）；
  - 普通排队（queued-only）历史完整填充。
- 这几项触碰同步安全红线，须逐项对照 Android Repository/UseCase，不与界面改动混在一次提交。

### 性能
- `Index.ets` 单文件约 98 万字符；`BUILD122_COLLECTION.md` 明确 `No root reactive-state reduction claimed`，
  且 snapshot 校验/序列化/比较/写回仍为 O(N)。
- 已落地：`StableDisplayOrder` 增量排序、per-ID 派生索引、Memo/版本号失效、LazyForEach。

## 分阶段实施（依赖顺序 0 → 1 → 2 → 3 → 4）

### 阶段 0 — 技术准备（本轮完成）
- [x] 从 Build122 创建 `harmonyos-build123`。
- [x] 四处版本配置同步为 0.9.3.99 / 123。
- [x] 本计划文档落盘。
- [ ] workflow 白名单加入 `harmonyos-build123`（push 触发 + publish-preview 的 ref 判断）。
- 验证：读回文件核对；不打 tag、不发布。

### 阶段 1 — 上下文菜单对齐（界面重点）
- 长按弹出式菜单，对齐 Android BottomSheet 交互；补齐隐藏/置顶/暂缓入口。
- 复用 `CollectionActionOwner`、`hiddenIndex`、`ProgressFlag`、版本/账户围栏；不新增权威存储、不扩大 Trakt 写权限。
- 理论依据：Android 5 组 10 动作的行为等价；收益=界面行为对齐，风险=中。
- 验证：34 历史 + 22 专项回归 + 菜单状态组合测试（CI 执行）。

### 阶段 2 — 业务对齐
- 一步 unhide+join；原子 metadata+pin 提交；unwatched-only 目录清理；queued-only 历史填充。
- 理论依据：逐项对照 Android Repository/UseCase 的真实状态转换；收益=消除中间态与 receipt 依赖，风险=高。
- 硬约束：账户隔离、不扩大写权限、未知操作不重发、成员移除与历史删除严格分离、失败可安全恢复、不把部分成功伪装为完整成功。
- 验证：393/10000 各 200 轮、故障注入、账户隔离、持久化恢复（CI 执行）。

### 阶段 3 — 根状态缩减
- `Index.ets` 按页面拆分状态所有权、精准失效，减少响应式状态与重渲染。
- 风险最高（约 98 万字符结构性重构），需单独评估；需全量回归 + 冷路径 CI。
- 本阶段不与其他阶段混做。

### 阶段 4 — CI 提速与发布
- 冷路径（绕过缓存的完整 SDK 下载 + 原生 HAP 编译）验证；阶段耗时记录；SDK Closure Probe；四处版本终检；打 tag 与 Release。
- 不通过跳过测试、降低校验标准或不可信缓存换取提速。

## 测试基线（必须真实执行，禁止以静态检查代替）
- 34 项历史回归、22 项专项回归。
- 393 条与 10000 条数据各 200 轮。
- 多轮生命周期、账户隔离、故障注入、数据持久化与恢复。
- HAP 原生编译、Release 完整性。
- 每轮报告实际执行结果；失败则定位并修复，成功后提供下载地址。

## 同步安全约束（全局，不得破坏）
1. 账户之间严格隔离。
2. 不擅自扩大 Trakt 后台写入授权。
3. 未知操作禁止自动重发。
4. 文件操作保持互斥。
5. OAuth 敏感资料安全存储。
6. 成员关系移除与观看历史删除严格分离。
7. 同步失败必须支持安全恢复。
8. 不将部分完成伪装为完整成功。

## 验收标准
- 以 Android 原版真实行为为准，而非仅功能名称相同。
- 每轮提交前核对：实际修改文件、源码差异、测试结果、版本配置、分支与提交目标。
- 每次改动说明理论依据、性能收益、业务风险与影响范围；不引入无理论依据的经验参数；不以新增代码量作为成果。
