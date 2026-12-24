# 组件库/设计工具研究（仅研究/选型时读）
- [shadcn 官方 DESIGN.md 工作流](https://github.com/shadcn-ui/ui/blob/main/skills/shadcn/design-system.md)：从设计目标映射主题与组件变体，再核验组件展示页；[官方 Skill](https://github.com/shadcn-ui/ui/blob/main/apps/v4/content/docs/%28root%29/skills.mdx) 读取项目配置及实际基础库，避免猜 API。
- [Figma Code Connect](https://github.com/figma/code-connect) 和 [设计体系规则](https://github.com/figma/mcp-server-guide/blob/main/figma-power/steering/create-design-system-rules.md)：设计组件链接真实代码和属性；无 Figma 也可使用本地映射表，不要求付费能力。
- [Google Stitch React Components](https://github.com/google-labs-code/stitch-skills/blob/main/plugins/stitch-build/skills/react-components/SKILL.md)：从设计图和源码抽取规则并构建可复用组件，不直接照搬生成代码。
- [Mantine Styles API](https://mantine.dev/styles/styles-api/) 和 [Mantine Select](https://mantine.dev/core/select/)；[React Aria Components](https://github.com/adobe/react-spectrum/tree/main/packages/react-aria-components)：现有有样式库优先正式主题/slot 扩展；无样式行为基础允许完整自定义，仍需自行设计状态。
- [Style Dictionary](https://github.com/style-dictionary/style-dictionary)：一套 Token 输出多端适配；小项目简单变量即可。
- [Storybook](https://github.com/storybookjs/storybook) 和 [Playwright visual comparisons](https://github.com/microsoft/playwright/blob/main/docs/src/test-snapshots-js.md)：独立状态示例和可复现渲染比较。
