# GitHub UI 产出评测对比与改进 · 2026-12-24
本次研究的是实际生成产物如何评分，不是 Skill 文件结构或 Token 指标。GitHub 星数为本次页面快照（按平台显示值），代表关注度，不等于方法可靠或企业使用量。高度匹配的 UI 科研基准普遍低于通用评测/测试框架，不冒充“万星 UI 专项基准”。

## 1. 高 Star 基础框架（不是 UI 综合质量评分器）
|项目|Star|和我们的关系|
|---|---:|---|
|[Playwright](https://github.com/microsoft/playwright)|103.3k|真实浏览器交互、结果、截图回归；已用于独立证据，不能代替审美与业务判断|
|[Lighthouse](https://github.com/GoogleChrome/lighthouse)|31.4k|性能、可达性等可测结果；优先作为实现维度的适用专项，不能拿它的页面分数当 UI/UX 总分|
|[Promptfoo](https://github.com/promptfoo/promptfoo)|28.8k|统一配置、对照、自动化/CI；可参考测试用例和运行记录方式，不需要重引入一套软件|
|[Harbor](https://github.com/harbor-framework/harbor)|8.4k|隔离 agent 与评估，复现运行；已有 WebGen-Bench adapter（参考其工作流）；不强加 Docker 依赖到我们的日常 Skill|
|[SkillsBench](https://github.com/benchflow-ai/skillsbench)|2.0k|真实任务中比较有/无 Skill 对结果的提升；应将同一模型、项目规范、环境、任务作为控制变量|

## 2. 直接评价 UI 生成产物的专项研究
|项目|Star|强项|局限与取舍|
|---|---:|---|---|
|[Design2Code](https://github.com/NoviScl/Design2Code)|607|真实网页截图→代码，484 样本、另 80 难例；Block-Match/Text/Position/Color/CLIP 分拆视觉结构|适用于批准稿复刻、还原；相似度不是创新、可用性或业务正确性。不用于开放设计唯一评分。原项目标注研究用途，不分发其数据|
|[ArtifactsBench](https://github.com/Tencent-Hunyuan/ArtifactsBenchmark)|284|1825 任务，按任务原子 checklist，将渲染、时间序列截图及源码关联，让多模态判分有证据，先与人工偏好校准|作者自己的实验结果不证明在我们产品也可靠；多模态 judge 无法独自证明真实状态或用户满意|
|[Vision2Web](https://github.com/zai-org/Vision2Web)|89|静态网页、多页交互、全栈三层，视觉/功能分数独立，按 workflow 进行 GUI 验证，193 任务/1255 功能用例|有参考原型偏向实现还原；非商业学术数据许可，借鉴方法，不把数据或原项目直接引入个人产品|
|[WebGen-Bench](https://github.com/mnluzimu/WebGen-Bench)|63|真实网站的自然语言任务及动态交互验证，WebVoyager 执行测试；[Harbor adapter](https://github.com/harbor-framework/harbor/blob/main/adapters/webgen_bench/README.md)|视觉不是唯一指标；不要把 PARTIAL 或无法执行当完整成功|
|[DesignBench](https://github.com/WebPAI/DesignBench)|62|HTML/React/Vue/Angular，生成、编辑、修复三类，900 样本|重点为设计到代码，多框架不是业务任务/UX 的替代；只测我们的实际技术栈|
|[WebDevJudge](https://github.com/lcy2723/WebDevJudge)|15|UI 评审员的元评测，有人类偏好及结构化任务评分树，静态/动态，单产物和 A/B 比较|星数少但研究针对性强；[论文](https://openreview.net/pdf?id=CCSPm6V5EF)明确模型评审核验功能和等价实现仍有显著局限，模型 judge 不能替代人|

## 3. 与现有 V1.0 对比
|方面|现有优点|补强方案|
|---|---|---|
|评价指标|六维100分，权威语义、业务、安全、规范继承、范围、写回比通用截图基准更贴近长期产品|保留权重，不为跟随公开榜单改成纯视觉相似或单一胜率|
|评分粒度|父项 0/0.5/1，证据与 N/A 门槛|每个适用父项事先拆成带权重的原子断言；二值判定，加未测/环境阻碍，不靠“部分好看”拍分数。期望留在评测方|
|视觉|现有 UI 专家审查，适用项目规范|分三种模式：指定批准稿→细粒度视觉还原；开放设计→匿名同相同场景审美/任务盲比；迭代→只对批准差异与未变部分做视觉回归。先冻结模式，不把现有截图当开放设计唯一答案|
|交互|已有真实 Playwright、数据状态、语义反例|固定场景工作流、操作前/过程中/操作后证据（截图/DOM/业务实际结果/日志），多视口、重复快速操作；不能只测按钮存在|
|评委质量|已有独立评审、证据等级、硬门槛、未测范围|以已知正确/故障和等价实现校准 judge；匿名成对并反转左右顺序、一致性记录，争议不强行给单一胜方；客观业务断言优先、人类偏好只作为独立信号|
|Skill增益|已定义无Skill/旧版/新版|生成/增量/修复/仅评审分队列，明确一次交付与指定后续修改轮；相同项目自有规范不随着个人 Skill 被移除。报告绝对质量、通过率、差值、重跑方差、实际成本/通过，未覆盖不排名|

本方案保留 100 分父项、硬失败以及完整证据要求；新增 case 级树状判分和盲评记录。不是安装或运行上述研究项目；不下载、不复制其受限数据集。采用自有业务样例。没有新模型调用，真实 Skill 产出评价仍需可运行 agent。工具底座与评分协议在评测轨道独立于日常 Skill。

## 4. 实际新增并验算
- score_tree.py 继承 V1.0 rubric、profiles 与门槛，冻结 case、stage、visual_mode、父级权重、子级权重、明确预期和证据方法（代码检查、浏览器、视觉对照、专家、真实用户、差异审查、设计契约）。每条叶子 pass/fail/untested/blocked；非满证据只给质量区间，客观浏览器叶不能用纯设计推断代替。阻碍原因保留，若实现本身无法构建出错应记录 fail，不可随意把真实缺陷标 blocked。
- local-border-case.json 示例：将已有局部修复 profile 拆成明确可观察断言，保留同样权重；指定可核验结果但评分键不放执行工作区。新的 case 应使用实际批准稿、真实版本 hash、任务与视口固定，示例中的字面描述不能替代哈希。
- paired_preference.py 在匿名 A/B 材料上计算顺序稳定性、不同评委共识及不确定性，允许 tie。单评委稳定不自动视为共识，模型共识不伪称人类共识；评委必须在独立校准集上对真实缺陷与功能等价反例检查后才使用。这是偏好诊断，不自动提高硬失败产物的 Q 分，也不直接并入 Q。
- tests_v11.py 16 条新策略/计算/控制条件测试通过，V1.0 原 12 条回归通过。没有真实 UI 模型运行或真实评委盲评，仅测试评分算法与正反例约束。
