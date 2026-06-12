# 高考志愿填报助手

本项目是根据 `docs/PRD.md` 实现的本地可运行版本，默认技术栈已切换到参考项目 `Snailclimb/interview-guide` 同类 AI 实现路线：

- 后端：Spring Boot 4.1.0、Java 21 虚拟线程、Spring AI 2.0.0-RC2、Spring AI Agent Utils 0.7.0、PostgreSQL + pgvector、Redis + Redisson、Tika、iText、MapStruct、SpringDoc、DashScope SDK、AWS S3 SDK。
- 前端：React 18.3、TypeScript 5.6、Vite 5.4、Tailwind CSS 4.1、React Router 7.11、Framer Motion、Recharts、Lucide React、React Big Calendar、React Virtuoso、pnpm 10.26。

## 本地启动

```bash
docker compose up -d --build
```

访问：

- 产品页面：http://localhost:5173
- 后台管理控制台：http://localhost:5173/admin
- OpenAPI 文档：http://localhost:8000/swagger-ui.html

## 验证 PRD

```bash
python3 scripts/verify_prd.py
```

脚本会检查：

- 微信扫码登录本地模拟、用户档案、AK/SK
- MBTI、霍兰德
- AI 志愿助手、专家视角、政策引用
- 概率模型、位次分析、冲稳保推荐
- 会员体系、Plus/Ultra 周/月计费
- 开放 API、AK/SK + HMAC
- LLM Provider 管理
- gaokao-vault 离线数据同步适配、任务状态、断点恢复、表分页查询
- 产品页面和后台页面可访问

## 技术实现说明

后端 AI 相关结构按参考项目逻辑拆分为 Provider Registry、Skill 资源加载、Advisor Pipeline、RAG 检索和 OpenAI 兼容模型路由：

- `LlmProviderRegistry`：从数据库读取 Provider、模型、健康状态、路由标签。
- `SkillResourceService`：按 classpath 加载专家 `SKILL.md`，用于专家视角预置 skill。
- `AdvisorPipeline`：按任务类型组合政策、测评、专家和日志 advisor。
- `RagService`：从 PostgreSQL 政策表检索引用，pgvector 表结构由本地栈预留。
- `GaokaoService`：聚合登录、测评、志愿对话、政策、概率、会员和开放 API。

## gaokao-vault 集成说明

PRD 要求离线数据获取和存储完全采用 `https://github.com/lifefloating/gaokao-vault.git`。

本地 MVP 实现了后端适配层：

- `POST /api/admin/offline-sync/jobs` 创建 `gaokao-vault crawl --mode incremental` 任务。
- `GET /api/admin/offline-sync/jobs` 查看执行情况。
- `POST /api/admin/offline-sync/jobs/{job_id}/resume` 恢复断点任务。
- `GET /api/admin/offline-db/tables/{table}/rows` 分页查询离线表。

生产环境可将适配层的模拟执行替换为真实 `gaokao-vault` Docker/CLI 调用；本地版本保留相同命令、任务状态、`content_hash`、表结构语义和验证路径。
