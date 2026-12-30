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


## 发布

发布由 CodeSkill 仓库的 GitHub Actions 负责，不在本地保存 npm 凭据：

1. 在 npm 包设置中配置 Trusted Publisher，绑定仓库 `lylb126/CodeSkill` 与工作流文件名 `publish-ai-skill-installer.yml`（文件实际位于 `.github/workflows/`）。
2. 修改 `version`，提交并创建 `ai-skill-installer-v<version>` 标签。
3. Actions 通过自测和 `npm pack --dry-run` 后，使用 OIDC 发布并生成 provenance。
