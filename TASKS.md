# 高考志愿填报助手开发任务拆分

## 交付目标

使用 `docker compose` 在本地启动完整 MVP：

1. 产品页面：登录、AI 志愿助手、专家视角、政策解读、院校查询、测评中心、会员中心、AK/SK。
2. 后台管理控制台：用户管理、LLM 管理、离线院校数据库、API 管理。
3. 后端 API：认证、测评、推荐、政策、院校库、会员、开放 API、LLM Provider、离线同步任务。
4. 数据层：PostgreSQL + pgvector + Redis。
5. 离线数据层：按 PRD 采用 gaokao-vault 的数据表语义、任务编排能力和 CLI 调用适配。
6. 测试与验证：Gradle 构建、前端 TypeScript 构建、docker compose 后的 PRD 验证脚本。

## 任务清单

| 编号 | 任务 | 验收方式 |
| --- | --- | --- |
| T01 | 创建 Docker Compose 本地栈 | `docker compose ps` 服务健康 |
| T02 | 初始化 PostgreSQL 表结构和种子数据 | API 查询院校、专业、政策有数据 |
| T03 | 实现微信扫码登录本地模拟 | `/api/auth/wechat/mock-login` 返回用户、AK/SK、token |
| T04 | 实现 MBTI 和霍兰德测评 | `/api/assessments/mbti`、`/api/assessments/holland` |
| T05 | 实现 AI 志愿助手 | `/api/assistant/chat` 返回专家视角、政策引用、推荐摘要 |
| T06 | 实现概率计算和三档推荐 | `/api/recommendations` 返回冲/稳/保 |
| T07 | 实现政策解读 | `/api/policies/ask` 返回结论、引用、风险 |
| T08 | 实现院校数据查询 | `/api/v1/schools`、`/api/v1/majors`、招生计划、分数线 |
| T09 | 实现会员与额度 | `/api/membership/me` 返回普通/Plus/Ultra 权益和 AK/SK |
| T10 | 实现开放 API 认证 | AK/SK + HMAC 签名校验 |
| T11 | 实现 LLM Provider 管理 | 后台 API 增删查改 Provider 和路由 |
| T12 | 实现 gaokao-vault 离线同步适配 | 创建增量任务、查看状态、断点恢复、表分页查询 |
| T13 | 实现产品 Web 页面 | 浏览器可操作产品控制台 |
| T14 | 实现后台管理 Web 页面 | 浏览器可操作后台控制台 |
| T15 | 编写自动化测试 | `./gradlew :app:bootJar`、`pnpm build` 通过 |
| T16 | 编写 PRD 验证脚本 | `python scripts/verify_prd.py` 全部通过 |

## 本地运行

```bash
docker compose up -d --build
python scripts/verify_prd.py
```
