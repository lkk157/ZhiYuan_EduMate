# 智课学伴 EduMate

基于 FastAPI 与 RAG 的 AI 个性化学习与课程教学平台（本科毕业设计，双服务架构）。

- **EduMate 主服务**：用户/权限、课程体系、资料元数据、问答记录、推荐、学情与治理。
- **知源 RAG 服务**（已有，独立部署）：文档解析、向量检索与 LLM 生成，通过 `/v1` HTTP API 接入。

> 当前进度：**阶段一（P1.1–P1.10）已完成并收尾，tag `v0.1.0-phase1`；阶段二 P2.1 题库与答题（含 P2.1.1 课程分类与 Word 导入、P2.1.2 课程删除）、P2.2 行为采集与掌握度、P2.3 个性化推荐 v2 已完成**。三角色权限、课程/资料审核与真实 RAG 索引、选课与邀请码、个人知识库、带引用问答、资料在线预览、自动审核与批量审核均已交付；P1.9.1 已支持软删除同步清理 RAG 向量，P1.10 完成前端阶段残留清理与教师首页真实数据接入；P2.1 新增教师题库管理与学生练习/判分/错题本；P2.2 新增学习行为采集、简化 BKT 知识点掌握度与「学习掌握度」页面；P2.3 新增多路召回、规则排序、多样性重排、推荐日志、A/B 分流与首页个性化反馈。`docker compose up -d --build` 可一键启动，演示数据与冒烟脚本已通过验收。完整阶段计划见 [docs/project-flow.md](docs/project-flow.md)，需求见 [docs/requirements.md](docs/requirements.md)，API 见 [docs/api.md](docs/api.md)。

## 技术栈

| 层 | 选型 |
|---|---|
| 后端 | Python 3.11、FastAPI、SQLAlchemy 2.0 async、Alembic、Pydantic v2 |
| 数据 | MySQL 8.0（宿主端口 3307）、Redis 7（可选缓存） |
| 认证 | JWT + passlib[bcrypt] |
| 前端 | Vue 3 + Vite + Element Plus + Pinia + Vue Router + Axios + ECharts |
| 测试 | pytest + pytest-asyncio + httpx；Vitest + Vue Test Utils |
| 部署 | Docker + Docker Compose |

## 目录

```
app/               FastAPI 后端
  core/            配置、日志、错误、中间件、缓存
  db/              SQLAlchemy 基座与模型
  api/v1/          路由
  services/        RAG 客户端、索引、问答、推荐等
  schemas/         Pydantic
tests/             pytest（unit / integration）
web/               Vue 3 前端
docs/              项目流程、需求、API、RAG 契约、评估
scripts/           种子数据、冒烟、RAG Key 注册
deploy/            Dockerfile / Nginx
samples/           示例课程文档
```

## 本地启动

### 1. 环境变量

```bash
cp .env.example .env
# 按需修改 SECRET_KEY、数据库密码、RAG_API_KEY
```

### 2. 后端

```bash
# 已有 .venv（Python 3.11）
.venv/Scripts/python.exe -m pip install -e ".[dev]"
docker compose up -d mysql redis
.venv/Scripts/python.exe -m alembic upgrade head
.venv/Scripts/python.exe -m uvicorn app.main:app --reload --port 8001
```

- 健康检查：<http://127.0.0.1:8001/api/v1/health/live>
- 就绪检查：<http://127.0.0.1:8001/api/v1/health/ready>
- API 文档：<http://127.0.0.1:8001/docs>

初始化演示账号：

```bash
# 仅 RBAC 三角色账号
.venv/Scripts/python.exe scripts/seed.py

# 完整阶段一演示数据：5 账号、3 课程、章节/知识点、选课、资料、个人知识库
.venv/Scripts/python.exe scripts/seed_demo.py --with-rag
```

| 账号 | 角色 | 密码 |
|---|---|---|
| `admin` | 管理员 | `SEED_DEMO_PASSWORD`（默认 `EduMate@2026`） |
| `teacher` / `teacher2` | 教师 | 同上 |
| `student` / `student2` | 学生 | 同上 |

学生也可以在登录页切换到“注册”，自助创建学生账号并自动登录。教师与管理员账号仍由管理员创建。

> 演示密码仅用于本地开发，部署前务必修改 `SEED_DEMO_PASSWORD` 并重新执行 `seed_demo.py --reset-passwords`。

### 3. 前端

```bash
cd web
npm install
npm run dev          # http://localhost:5173
# 可选：后端不在 127.0.0.1:8001 时，在 web/.env.local 设置 VITE_API_PROXY_TARGET（如 http://127.0.0.2:8001）
```

### 4. 测试与构建

```bash
# 后端
.venv/Scripts/python.exe -m pytest -q

# 前端
cd web
npm run test:unit -- --run
npm run build
```

## Docker Compose 一键启动

先停止占用 8001 的本地后端进程，再执行：

```bash
cp .env.example .env
# 修改 SECRET_KEY、MYSQL_PASSWORD、SEED_DEMO_PASSWORD，填入 RAG_API_KEY
docker compose up -d --build
docker compose exec edumate-api python scripts/seed_demo.py --with-rag
```

- Web：<http://localhost:8080>
- API：<http://localhost:8001>
- Nginx 将 `/api/` 反向代理到 `edumate-api:8000`，上传上限 210MB，问答代理超时 310 秒。
- MySQL/Redis 由 compose 启动；RAG 服务不包含在 EduMate compose 内，容器通过 `host.docker.internal:18000` 访问宿主 RAG。
- 上传文件保存在 `uploads_data` 卷，MySQL/Redis 数据分别保存在 `mysql_data`、`redis_data` 卷。

冒烟检查：

```bash
docker compose exec edumate-api python scripts/smoke_phase1.py \
  --base-url http://127.0.0.1:8000 --web-url http://edumate-web --with-rag
```

更多演示步骤见 [docs/demo.md](docs/demo.md)，API 见 [docs/api.md](docs/api.md)，RAG 契约见 [docs/rag-contract.md](docs/rag-contract.md)。

## RAG 服务

RAG 项目位于 `D:\python\ClaudeProject\ZhiYuan_EduMind`，EduMate **不修改其源码**，仅通过 HTTP 调用。

```bash
cd D:/python/ClaudeProject/ZhiYuan_EduMind
docker compose up -d api
# 本机 compose 将容器 8000 映射到宿主 18000：
# 等待 http://127.0.0.1:18000/healthz 返回 {"status":"ok"}
```

EduMate 使用 `X-API-Key` 鉴权。首次接入时运行：

```bash
.venv/Scripts/python.exe scripts/register_rag_key.py --base-url http://127.0.0.1:18000
```

脚本会注册 `edumate_service` 账号、签发 API Key，并只写入本地 `.env`（已 gitignore），不会提交仓库。

示例资料位于 `samples/`，可通过 `scripts/generate_samples.py` 重新生成。

## 端口约定

| 服务 | 端口 |
|---|---|
| EduMate API | 8001 |
| Vite 开发服务器 | 5173 |
| RAG API | 18000（容器内 8000） |
| MySQL | 3307（容器内 3306） |
| Redis | 6379 |
| Docker Web | 8080 |

## 资料在线预览

- 学生可在“学习资料”和章节资料页点击“预览”在线查看资料，无需先下载。
- PDF 与图片使用浏览器原生预览；DOCX 使用 `docx-preview`、PPTX 使用 `pptx-preview` 在浏览器内解析渲染。
- 预览接口 `GET /api/v1/materials/{id}/preview` 以 inline 方式返回原文件，并校验课程选课/个人库归属。
- 预览会记录浏览行为，但**不会增加下载次数**；预览弹窗内可直接下载原文件。

## 删除与向量一致性

- 删除课程资料或个人资料时，EduMate 会同步调用 RAG 的文档删除接口，先清理向量再落库软删除。
- 优先按 `vector_doc_id` 删除；文档 id 缺失或返回 404 时按 `rag_filename` 兜底；404 视为已删除。
- 正在索引的资料或知识库返回 409；RAG 不可用时返回 502，本地数据保持不变，恢复后重试即可。
- 删除知识库会先清理其全部个人资料向量；删除成功后在审计中记录 `rag_vector_deleted` / `rag_synced`。

## 审核机制

- **自动审核（默认开启）**：`AUTO_REVIEW_ENABLED=true`。
  - 课程：简介非空、至少 1 个章节和 1 个知识点、章节标题不重复时，提交后自动发布。
  - 资料：课程已发布、资料关联章节、类型为 PDF/DOCX/PPTX 时，上传后自动通过并后台索引；图片资料仍需人工审核。
  - 不符合规则的课程/资料进入待审核队列，由管理员人工处理。
  - 自动审核记录审计动作 `course.auto_approve` / `material.auto_approve`。
- **人工兜底**：管理员审核页展示自动审核规则说明；课程和资料均支持勾选后批量通过/驳回，驳回必须填写意见。
- **已发布课程维护**：教师可继续修改章节、知识点和课程信息，修改即时生效；课程不需要重新提交审核。
- **课程删除**：教师在「课程管理」卡片点击「删除」可永久删除课程；待审核课程锁定不可删除，已有学生加入的课程需输入课程名称确认。删除会同时清除章节、知识点、资料（含 RAG 向量与上传文件）、习题、选课与答题记录，问答历史保留但不再关联课程；若课程资料正在索引或 RAG 删除失败（502），课程不会被删除，可稍后重试。
- **资料章节映射**：教师可在资料列表“关联章节”中调整资料所属章节；学生课程页按章节查看资料。

## 题库与答题

- 教师端「题库管理」先按自己创建的课程分类展示题库概况（题量、各题型数量、最近更新），点击课程进入该课程题库，可新建/编辑/删除习题，也可通过 Word（仅 `.docx`）批量导入并自动识别题目。
- 导入流程：下载导入模板 → 上传 `.docx` → 解析预览（逐题显示题型、答案、重复与错误原因）→ 确认导入；重复题干自动跳过，错误题目不影响其余题目导入；`samples/题库导入模板.docx` 为示例模板。
- 学生端「习题练习」先展示已加入课程的练习概况（题量、已作答、答对、错题与进度），点击课程进入课程练习；支持章节与题型筛选、「全部习题 / 未作答 / 错题本」，作答后保留原题选项并标注“我的选择 / 正确答案”，同时展示得分、正确答案与解析，错题自动进入错题本。
- 判分规则：单选、判断选对 100 分；多选全对 100 分、少选 50 分、错选 0 分；简答有 `keywords` 时按关键词命中比例计分（≥60 分判对），无关键词时优先调用本地 Ollama 大模型做语义判分，模型不可用时按参考答案相似度计分。
- 本地大模型为可选增强：`OLLAMA_BASE_URL`（Docker 内默认 `host.docker.internal:11434`）、`OLLAMA_MODEL`（默认 `qwen2.5:7b-instruct-q4_K_M`）、`OLLAMA_ENABLED`；导入时会为缺关键词的简答题自动提取关键词，模型不可用时不影响导入与答题。
- 每题仅可提交一次，重复提交返回 409；`scripts/seed_demo.py` 会为 3 门课程写入 9 道示例习题。

## 行为采集与掌握度

- **行为事件**（`learning_events`）：仅记录学生行为，包括浏览资料、下载资料（同一资料同一天只记一次）、标记完成资料（每份资料一次）、提交习题（每题一次）、AI 问答（每条问答记录一次）；通过 `(student_id, dedup_key)` 幂等去重，事件与业务操作同事务提交，课程删除时随课程级联清理。
- **掌握度**（`knowledge_mastery`）：每个学生 × 知识点一条记录。答题按简化 BKT 更新（先验 25%、学习概率 10%、失误 15%、猜测 25%），答对提升、答错下降；标记完成资料按规则小幅提升（关联知识点则只提升该点，仅关联章节则提升该章全部知识点）；未评估知识点返回冷启动默认值 25% 且 `observed=false`。
- **等级**：`weak` 待加强（<40%）、`medium` 巩固中（40%–70%）、`strong` 已掌握（≥70%）、`unobserved` 未评估。
- **接口**：`GET /mastery`（学生本人，支持 `course_id`，返回总览、课程/章节/知识点明细与最近 10 条学习行为）、`POST /materials/{id}/complete`（幂等标记学完并更新掌握度）；`GET /materials` 学生视角返回 `completed_by_me`；`GET /home/overview` 的 `stats` 接入真实 `average_mastery`、`observed_knowledge_count`、`weak_knowledge_count`。
- **前端**：学生端新增「学习掌握度」页（课程筛选、平均掌握度/已评估/待加强/课程数统计、章节知识点进度条与等级、最近学习行为）；章节资料页与学习资料页新增「标记学完」按钮；学生首页新增「平均掌握度」统计卡。

## 个性化推荐 v2

- **召回**：已选且已发布课程内的热门、同章节、相似资料，加上薄弱知识点资料（掌握度 <40% 且已有学习/答题记录）与个人知识库已索引资料；统一排除本人已标记学完、已点「不感兴趣」与当前种子资料，未发布/未索引/未选课程资料不会出现。
- **排序**：`app/services/recommend_ranker.py` 纯函数规则打分（渠道权重 + 相关度 + 对数热度 + 30 天新鲜度 + 多渠道命中加成），同分按资料 ID 稳定排序；多渠道命中时保留优先级最高的渠道（薄弱知识点 > 个人知识库 > 相似 > 同章节 > 热门）并记录全部渠道。
- **多样性重排**：贪心重排，同一课程最多连续保留 2 条，超出上限的候选按分数顺序补齐。
- **理由模板**：每条推荐都带渠道标签与理由，例如“薄弱知识点 · 「监督学习」掌握度 32%，建议优先巩固”“个人知识库 · 来自「我的笔记库」”。
- **推荐日志与反馈**：`recommend_logs` 记录每次请求的 `request_id / variant / 渠道 / 排名 / 分数 / 理由`；`POST /recommendations/feedback` 支持 `click / like / dislike`，`dislike` 后该资料不再被推荐。
- **A/B 分流**：按学生 ID 稳定分桶（默认 50% 对照组 A / 50% 实验组 B）；A 组仅使用热门/同章节/相似渠道，B 组额外启用薄弱知识点与个人知识库召回及多渠道加成；分组随响应与日志返回，可用 `RECOMMEND_AB_ENABLED`、`RECOMMEND_AB_TREATMENT_PERCENT` 调整。
- **前端**：学生首页「为你推荐」新增「个性化推荐」列表，展示渠道、理由与推荐度分数，支持点击（记录点击反馈）、「有用」与「不感兴趣」。

## 故障排查

- **前端登录返回 502**：通常是 EduMate 后端未启动或已退出，Vite 代理 `127.0.0.1:8001` 失败。确认后端进程存在，并访问 <http://127.0.0.1:8001/api/v1/health/live>；如未启动，重新执行后端启动命令。
- **`/health/ready` 返回 `database=error`**：检查 MySQL 容器（`docker compose up -d mysql redis`）。若后端日志出现 `'cryptography' package is required for sha256_password or caching_sha2_password`，执行 `.venv/Scripts/python.exe -m pip install -e ".[dev]"` 安装依赖后重启后端。MySQL 8 默认使用 `caching_sha2_password`，`cryptography` 已在项目依赖中声明。
- **端口占用**：EduMate API 固定 8001，RAG 占用 8000/宿主 18000，MySQL 3307，Redis 6379；修改端口时同步更新 `.env` 与 Vite 代理。

## 开发约定

- 每个小阶段：实现 → 单测 → 全量测试 → 验证 → 提交 → 推送 → 汇报。
- 推送前必须通过 `pytest -q`、`npm run test:unit -- --run`、`npm run build`。
- 统一响应 `{code,message,data}`；错误走 `app/core/errors.py`。
- 所有资源查询必须校验归属；学生只能访问已发布内容。
- 不修改 `ZhiYuan_EduMind` 源码，只通过 HTTP 集成。
