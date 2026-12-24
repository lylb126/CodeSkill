---
name: ui-design-system
description: "提炼维护 DESIGN.md 与设计 Token，或将设计规范映射到实际 UI 库和共享组件及状态；不用于纯功能或无关样式调整。"
---
# 体系提炼与组件落地
读取项目现有规范及实际消费的主题、Token、共享组件和代表页面。优先原有标准；没有标准时标为候选。共享或存量体系变更读 [增量治理](../ui-design/references/iteration.md) 的继承、影响范围与差异写回；局部恢复原契约不重写规范。
每条规范建立证据：角色、值、来源、范围、是否复用、可信度。孤立或偶然的样式不升级为全局标准。只有截图时不声称精确 Token；有源码或 DOM 时验证实际计算样式。
读取 [references/schema.md](references/schema.md)，输出可执行 DESIGN.md 及语义 Token 映射；变更组件角色/状态/视觉含义时按 [语义](../ui-audit/references/semantics.md) 核对真实用途。全局规范与页面/主题例外分离；不改写未授权业务源码。通过实际渲染抽查对应项，记录未知而非猜测。

## 按需组件契约
新控件、库选择/适配、主题迁移或新页面/改版涉及未验收组件时，读取 [references/component-contract.md](references/component-contract.md)，先验证所选组件及状态，再在页面中复用。现有已验收组件仅按需读取其映射，不重建体系。无用户批准，不迁移现有 UI 库。
