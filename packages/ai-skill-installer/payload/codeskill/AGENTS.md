<!-- codeskill:begin -->
# CodeSkill V1.15.3 / UI-UX V1.13.3
只按任务加载 `.agents/skills/<名称>/SKILL.md` 与相关参考；复用已读结论。先查真实调用与影响，再分级：
- 笼统优化/美化：ui-audit 自主走查并给可选范围、推荐与确认，未确认不动正式页面；具体修复按下列分级。
- L0 UI、用户任务与决策语义均不变：不加载 UI/UX。
- L1 单处已知视觉/控件变更：ui-design 或 ui-design-system → 局部 ui-audit；恢复原契约不改规范。
- L2 单页任务/新增页面、L3 跨页任务、L4 共享组件/主题/全局导航：先读 [增量治理](.agents/skills/ui-design/references/iteration.md)，按真实影响选择 ux-design、ui-design、ui-design-system、ui-audit；范围不明或改变正式规范也读。
从零设计仍先 UX → UI 探索与确认 → 组件 → 实现 → 验收。已确认且适用的规范直接继承。重大变化先确认；仅设计/调研不实施。验收不能以候选、自报或截图冒充通过，安全/无障碍不因预算省略。

L3/L4、安装/升级、跨会话、发布、整页优化：必读 [执行治理](codeskill-workflow/GUIDE.md) 对应段；未接入/未分派/未测/排除不算完成。

<!-- codeskill:end -->

## 架构
涉及架构边界、职责、生命周期、并发或显著重构时，按需加载 `.agents/skills/architecture-boundary/SKILL.md`。纯 UI 局部修复不默认加载架构规则。评测与维护任务按需读 docs/MAINTENANCE.md；普通业务任务不读取评分、fixture、历史报告。
