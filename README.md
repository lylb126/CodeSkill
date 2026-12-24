# CodeSkill

个人可复用的 AI 工程技能仓库。与具体业务项目解耦，按需加载，不将评测资料加载到日常任务上下文。

## 当前版本
- UI/UX：V1.13 候选基线，含 UX、UI、设计系统、审查四个入口。
- 产出评测：V1.1，独立于运行时，真实产出基线仍未完成。
- 架构：既有 architecture-boundary，保留原始内容。
- 调研、业务、前端、后端、数据库方向后续逐步建设，不以空壳冒充完成。

| 目录 | 用途 |
|---|---|
| .agents/skills | AI 日常运行时 |
| AGENTS.md | 简短分流 |
| tests、regression | 结构、可执行正反例和浏览器回归 |
| evaluation | 固定评分规则、单测、盲评工具 |
| benchmarks | 冻结任务、素材、模型对照运行器 |
| reports/baseline | 可公开的历史证据，不是新模型实测 |
| docs/MAINTENANCE.md | 开发、验收、发布流程 |

## 快速检查
```sh
python -m pip install -r requirements-test.txt
npm ci --ignore-scripts
python -m playwright install chromium
python ci.py --stage all
python benchmarks/evaluate.py
```
最后一条仅预览真实模型实验计划，不发送请求。自动 CI 不调用模型、不读取个人密钥。详细见 [维护说明](docs/MAINTENANCE.md) 和 [产出评分](evaluation/README.md)。
