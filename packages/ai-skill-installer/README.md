# ai-skill-installer

统一安装 CodeSkill、UI/UX Skills 和 VideoSkill 的 npm CLI。

## 安装

```bash
npx ai-skill-installer init
```

默认安装到当前项目，包含：

- CodeSkill 路由规则与执行治理
- `ux-design`、`ui-design`、`ui-design-system`、`ui-audit`
- `architecture-boundary`
- `video-production-director`

已有项目规则不会被覆盖。检测到冲突时会保留原文件并退出非零；确认差异后才使用 `--force`。

```bash
npx ai-skill-installer init --target ./my-project --dry-run
npx ai-skill-installer init --only videoskill
npx ai-skill-installer init --force
```

## 验证

```bash
npx ai-skill-installer --self-test
npm pack --dry-run
```

本包只包含通用 Skill、路由规则和执行治理，不包含项目私有素材、账户信息、密钥或模型凭证。
