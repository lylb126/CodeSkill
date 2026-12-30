# UX 研究：按不确定性选择最低有效成本的方法
|需要降低的不确定性|首选方法|产出|
|---|---|---|
|用户是谁、任务/痛点是否真实|访谈、观察实际工作流、现有数据/反馈；明确样本限制|已知/假设、任务优先级|
|用户能否找到信息|卡片分类、树测试、首击测试|分类、术语及入口路径证据|
|候选流程是否易理解/成功|同目标、同数据/设备的原型任务测试；不把答案作为指引|完成率、错误、求助、耗时及问题复现|
|界面状态或无障碍|实际浏览器走查、键盘、辅助技术、可选 axe；测试打开/关闭和异常|客观运行证据、人工待检项|
|上线后是否有价值|用户反馈、任务指标与合法可用的行为数据|收益与反例；不把留存/点击强制作为所有产品目标|
测试前定角色/边界、无引导任务、起始/成功证据；实际完成与提示后完成分开。对不同方案控制任务/设备/数据，并注意学习顺序和样本偏差。记录观察与用户原话的依据，不把启发式或合成样本冒充真人。使用内部数据或外部参与者前遵循权限/隐私。小修改优先受影响的短测试，主要流程风险越大才增加研究成本。
## 原始参考（按需）
- [Morville 蜂巢](https://semanticstudios.com/user_experience_design/) 七维体验；[NN/G 启发式](https://www.nngroup.com/articles/ten-usability-heuristics/) 和[可用性](https://www.nngroup.com/articles/usability-101-introduction-to-usability/jn/)；用其决策框架不照搬评分。
- [Sourcegraph 指标](https://github.com/sourcegraph/handbook/blob/main/content/departments/product/design/research/usability-metrics.md) / [测试流程](https://github.com/sourcegraph/handbook/blob/main/content/departments/product/design/research/usability-testing-how-to.md)：真实任务、效果、效率、满意/实用。
- [Ontario Service Design Playbook](https://github.com/ongov/Service-Design-Playbook)、[JupyterLab UX Research](https://github.com/jupyterlab/ux-research)：用户研究、观察、流程、测试记录。
- [Primer 无障碍](https://github.com/primer/design/blob/main/content/guides/accessibility/guidelines.mdx)、[axe-core](https://github.com/dequelabs/axe-core)、[W3C](https://github.com/w3c/wcag)；[GOV.UK 错误提示](https://design-system.service.gov.uk/components/error-message/)：问题与修复路径。
- [HEART](https://research.google/pubs/measuring-the-user-experience-on-a-large-scale-user-centered-metrics-for-web-applications/) 的目标→信号→指标；[Browserbase](https://github.com/browserbase/skills/blob/main/skills/ui-test/references/ux-heuristics.md) 的运行页启发式；不照抄通用阈值。
