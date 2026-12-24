# EduMate 项目流程（唯一事实源）

> 版本：v1.16（2026-12-24）
> 适用：本科毕业设计 · 双服务架构
> 说明：本文档由批准后的实施计划落库，是项目阶段、产物、测试门禁与验收标准的唯一事实源。
> 每个小阶段完成后，必须更新本文档的状态、产物、测试结果与提交哈希，并随 Git 提交。

## 1. 总体目标

| 阶段 | 定位 | 产物 | 验收 |
|---|---|---|---|
| 第一阶段 | MVP：业务闭环 + RAG 服务化对接 | 可运行 MVP、`v0.1.0-phase1` | 三角色权限隔离；资料索引成功；问答带引用；记录可查；两服务 compose 启动 |
| 第二阶段 | 个性化与完整平台 | 完整平台、评估报告、`v1.0.0` | 推荐随掌握度变化且有理由；看板有数据；管理员可治理；流式 RAG；评估有指标 |

## 2. 执行协议

每个小阶段严格执行：

1. 实现本阶段交付物；
2. 新增/修改单元测试；
3. 运行后端全量 `pytest -q`；
4. 运行前端 `npm run test:unit -- --run` 与 `npm run build`（涉及前端时）；
5. 启动/调用相关服务做运行验证；
6. `git add` → `git commit`（约定式提交）；
7. `git push origin main`；
8. 向用户汇报：产物、测试输出、验证结果、提交哈希、遗留问题；
9. **暂停，等待用户确认后再进入下一阶段**。

任何一步失败必须如实汇报，不跳过测试、不伪造推送成功。

**质量门禁**：后端核心 service 覆盖率目标 80%；每个阶段至少覆盖正向、越权、失败路径；真实 RAG 测试标记 `integration`，默认跳过。

## 3. 进度总览

| 编号 | 阶段 | 状态 | 提交 |
|---|---|---|---|
| P1.1 | 工程骨架、设计系统与登录壳 | 已完成 | `7045b53` · `chore: bootstrap EduMate backend, frontend and local infrastructure` |
| P1.2 | 认证、RBAC 与三角色布局 | 已完成 | `1354042` · `feat(auth): JWT authentication, RBAC and three-role layouts` |
| P1.2b | 学生自助注册 | 已完成 | `a37c2f3` · `feat(auth): student self-registration` |
| P1.3 | 管理员治理：用户、角色、审计 | 已完成 | `0c2110e` · `feat(admin): user, role and audit management` |
| P1.4 | 课程体系、邀请码与选课 | 已完成 | `e4f6464` · `feat(course): course hierarchy, review and enrollment via invite code` |
| P1.5 | 课程资料上传、审核与 RAG 索引 | 已完成 | `6e9c96b` · `feat(material): upload, review and real RAG indexing` |
| P1.6 | 学生个人知识库与资料索引 | 已完成 | `a99239c` · `feat(kb): personal knowledge bases and direct indexing` |
| P1.7 | 问答、引用与问答记录（课程/个人库） | 已完成 | `d4a02ba` · `feat(qa): scoped RAG Q&A with citations and history` |
| P1.8 | 基础推荐与学生首页（已选课程） | 已完成 | `30a4aae` · `feat(recommend): recommendations for enrolled courses and student home` |
| P1.9 | 部署、种子数据与阶段一验收 | 已完成 | `545ad12` · `chore(release): phase 1 deployment, demo data and acceptance docs` |
| P1.9.1 | 软删除同步 RAG 文档删除 | 已完成 | `20e8d4f` · `feat(material): sync RAG document deletion on soft delete` |
| P1.10 | 阶段一收尾：前端阶段残留清理与教师首页 | 已完成 | `f006384` · `chore(phase1): clean up stage leftovers and wire teacher home` |
| P2.1 | 题库与答题 | 已完成 | `eec5752` · `feat(exercise): exercise bank and answering` |
| P2.1.1 | 题库按课程分类与 Word 导入（本地模型辅助） | 已完成 | `309aa5c` · `feat(exercise): course-based bank, word import and local LLM assistance` |
| P2.1.2 | 教师课程管理删除课程 | 已完成 | `6c7d64b` · `feat(course): delete course with cascade cleanup and RAG sync` |
| P2.2 | 行为采集与掌握度 | 已完成 | `11819cd` · `feat(mastery): learning events and knowledge mastery` |
| P2.3 | 个性化推荐 v2 | 已完成 | `c04e3f8` · `feat(recommend): personalized recall, ranking and explanations` |
| P2.4 | 知识图谱与学习路径 | 待开始 | — |
| P2.5 | 教师学情看板 | 待开始 | — |
| P2.6 | 管理员高级治理 | 待开始 | — |
| P2.7 | RAG 流式问答与检索增强 | 待开始 | — |
| P2.8 | 评估实验与完整交付 | 待开始 | — |

## 4. 第一阶段（MVP）细分

### P1.1 工程骨架、设计系统与登录壳

- **目标**：前后端可启动、可测试、可构建，确定视觉与工程基线。
- **交付**：
  - 本文档与 `docs/requirements.md`；
  - 后端配置、日志 request_id、统一 `{code,message,data}` 响应与错误出口、lifespan、CORS；
  - `GET /api/v1/health/live`、`GET /api/v1/health/ready`（检查 DB/Redis）；
  - SQLAlchemy async 基座、Alembic 基线、dev compose（MySQL 3307、Redis 6379）；
  - Vue3 + Vite + Element Plus 设计系统（主色 `#1677ff`、浅蓝白、圆角卡片、220px 侧栏）；
  - AuthLayout、MainLayout、登录页 UI、404、Pinia/Router/Axios 骨架、Vitest；
  - README、CLAUDE.md、`.env.example`、`.gitignore`。
- **测试**：health live/ready；统一 404/422/500；前端挂载、登录表单校验、布局渲染。
- **验证**：`pytest -q`；`npm run test:unit -- --run && npm run build`；mysql/redis healthy；ready 接口返回组件状态。
- **提交**：`chore: bootstrap EduMate backend, frontend and local infrastructure`
- **验收记录（2026-10-22）**：
  - 后端 `pytest -q`：10 passed；`ruff check`：通过；`ruff format --check`：通过。
  - 前端 `npm run test:unit -- --run`：4 个测试文件 / 9 个测试通过；`npm run build`：成功。
  - 运行时：`GET /api/v1/health/live` 200；`GET /api/v1/health/ready` 200（database=ok、redis=ok）。
  - 基础设施：`edumate-mysql`（mysql:8.0，3307）与 `edumate-redis`（redis:7-alpine，6379）均为 healthy；`alembic upgrade head` 已在 MySQL 上成功执行。

### P1.2 认证、RBAC 与三角色布局

- **交付**：用户/角色/权限表与迁移；bcrypt + JWT（`sub/ver/role/iat/exp`）；`/auth/login`、`/auth/me`、`/auth/password`；`get_current_user`、`require_permission`；禁用用户与 `token_version` 失效；三角色菜单/布局/路由守卫；Axios 401 自动登出。
- **测试**：登录成功/失败/禁用；过期/伪造 token；改密后旧 token 失效；角色越权 403；前端 store 持久化、守卫跳转。
- **验证**：三账号分别进入正确端；学生访问管理员接口 403。
- **提交**：`feat(auth): JWT authentication, RBAC and three-role layouts`
- **验收记录（2026-10-23）**：
  - 后端 `pytest -q`：**25 passed**；`ruff check` / `ruff format --check`：通过。
  - 前端 `npm run test:unit -- --run`：**5 个测试文件 / 11 个测试通过**；`npm run build`：成功。
  - 修复记录：`AuthLayout` 原先使用 `<slot />`，导致嵌套登录子路由不渲染、右侧面板为空；已改为 `<router-view />` 并新增 `AuthLayout.spec.js` 回归测试。浏览器实测登录表单正常显示。
  - 数据库：`alembic upgrade head` 在 MySQL 与 SQLite 上均成功；`alembic downgrade base` 在 SQLite 上成功；`scripts/seed.py` 幂等执行成功（3 角色、12 权限、3 演示账号）。
  - 运行时：admin 登录 12 项权限、teacher 5 项、student 2 项；`/auth/me` 正常；`/admin/ping` 对 admin=200、teacher/student=403。
  - 安全：错误密码与未知用户返回同一提示；禁用用户、旧 token、伪造/过期 token 均被拒绝；改密后旧 token 失效。

### P1.2b 学生自助注册

- **目标**：学生可自助创建账号并自动登录；教师/管理员账号仍由管理员创建。
- **交付**：`POST /api/v1/auth/register`；用户名大小写不敏感、唯一性校验；邮箱选填且格式校验；密码 8-64 位；默认 `student` 角色；注册成功直接签发 JWT；登录页“登录 / 注册”切换、确认密码、注册后跳转学生首页。
- **测试**：注册成功并自动登录、默认学生角色、大小写不敏感登录、重复用户名/邮箱 409、密码不一致/弱密码/邮箱格式 422。
- **验证**：浏览器注册新学生 → 自动进入学生首页；重复注册被拒绝。
- **提交**：`feat(auth): student self-registration`
- **验收记录（2026-10-23）**：
  - 后端 `pytest -q`：**30 passed**；`ruff check` / `ruff format --check`：通过。
  - 前端 `npm run test:unit -- --run`：**5 个测试文件 / 16 个测试通过**；`npm run build`：成功。
  - 运行时：注册新学生返回 201、JWT、`student` 角色；用户名大小写不敏感登录成功；重复用户名返回 409。
  - 前端：登录页“登录 / 注册”切换正常，注册后自动进入学生首页；邮箱可选，密码 8-64 位且需二次确认。

### P1.3 管理员治理：用户、角色、审计

- **交付**：用户分页/搜索/创建/编辑/启禁用/角色分配/重置密码；角色权限查看；审计服务与查询；登录成功/失败写审计；禁止禁用自己/最后一个管理员；审计详情脱敏。
- **前端**：用户管理页、角色权限页、审计时间线（对齐参考图）。
- **测试**：重复用户名、非法角色、自我禁用、最后管理员、权限矩阵、审计分页与脱敏。
- **验证**：创建教师 → 改角色 → 禁用 → 查审计闭环。
- **提交**：`feat(admin): user, role and audit management`
- **验收记录（2026-10-23）**：
  - 后端 `pytest -q`：**45 passed**；`ruff check app tests` / `ruff format --check app tests`：通过。
  - 前端 `npm run test:unit -- --run`：**8 个测试文件 / 20 个测试通过**；`npm run build`：成功。
  - 数据库：新增 `audit_logs` 表迁移 `8f7e6d5c4b3a`，已在 MySQL 与 SQLite 测试库验证。
  - 新增接口：`GET /admin/stats`、`GET/POST /admin/users`、`PUT /admin/users/{id}`、`PUT /admin/users/{id}/status`、`POST /admin/users/{id}/reset-password`、`GET /admin/roles`、`GET /admin/audit-logs`；均受 `user:manage` / `role:manage` / `audit:view` 权限保护。
  - 安全：登录成功/失败均写审计；创建/改角色/启禁用/重置密码写审计；密码、token、API Key 等敏感字段递归脱敏；禁止禁用自己；禁止禁用或降级最后一个启用管理员；改角色、禁用、重置密码均递增 `token_version`，旧令牌立即失效。
  - 运行时闭环：管理员登录 → 创建教师 `p13check*` → 改为学生并修改邮箱 → 旧令牌 401 → 禁用后登录 401 → 启用 → 角色矩阵返回 3 角色/12 权限 → 审计日志出现 `auth.login.success/failed`、`user.create/update/disable/enable`；创建审计详情不含密码。
  - 前端：管理员仪表盘接入真实用户/角色/今日操作统计；用户管理页支持搜索、角色/状态筛选、分页、创建、编辑角色与邮箱、重置密码、启禁用；角色权限页展示角色卡片与权限矩阵；审计页以时间线展示操作人、动作、对象、IP、结果与脱敏详情。

### P1.4 课程体系、邀请码与选课

- **交付**：
  - 课程/章节/知识点 CRUD；教师仅操作自己的课程；提交审核；管理员通过/驳回。
  - 课程邀请码：每门课程唯一、可轮换、可启停；仅 `approved` 课程可加入。
  - `course_enrollments`：学生凭邀请码加入；教师按用户名添加/移除学生；重复加入幂等；记录来源（`invite_code` / `teacher_add`）。
  - 学生“我的课程”仅返回已选课程；课程详情、章节、资料访问必须校验已选关系（教师本人/管理员例外）。
- **前端**：教师课程列表/编辑、邀请码展示/复制/轮换、学生名单管理；管理员课程审核；学生“加入课程”输入邀请码与我的课程列表。
- **测试**：课程归属、审核状态机、邀请码唯一/轮换/停用、加入已发布课程、重复加入幂等、教师添加/移除、未选学生访问 403、非本人课程不可编辑。
- **验证**：教师建课并通过审核 → 生成邀请码 → 学生注册后凭码加入 → 我的课程出现该课程；教师也能直接添加学生。
- **提交**：`feat(course): course hierarchy, review and enrollment via invite code`
- **验收记录（2026-10-23，提交 `e4f6464`）**：
  - 后端 `pytest -q`：**51 passed**；`ruff check app tests` / `ruff format --check app tests`：通过。
  - 前端 `npm run test:unit -- --run`：**12 个测试文件 / 24 个测试通过**；`npm run build`：成功。
  - 数据库：新增 `courses`、`chapters`、`knowledges`、`course_enrollments` 四张表，迁移 `b2c3d4e5f6a7` 已在 MySQL 与 SQLite 测试库验证。
  - 新增接口：`GET/POST /courses`、`GET/PUT /courses/{id}`、`POST /courses/{id}/submit`、`POST /courses/{id}/review`、`POST /courses/{id}/invite/rotate`、`PUT /courses/{id}/invite`、`POST /courses/join`、章节/知识点 CRUD、`GET/POST /courses/{id}/students`、`DELETE /courses/{id}/students/{student_id}`。
  - 状态机：`draft/rejected` 可编辑并提交审核；`pending` 锁定；管理员通过后为 `approved`，驳回必须填写意见；仅 `approved` 课程允许加入/添加学生；`approved` 后课程结构锁定。
  - 权限与隔离：教师仅能读写自己的课程；学生仅能访问“已选 + 已发布”课程；学生看到的课程详情不返回邀请码；管理员可查看/审核全部课程。
  - 邀请码：每课程唯一 8 位代码；可轮换、可启停；轮换后旧码立即失效；重复加入幂等；加入来源记录 `invite_code` / `teacher_add`。
  - 审计：`course.create/update/submit/approve/reject/invite.rotate/invite.toggle/join/student.add/student.remove` 写入审计。
  - 运行时闭环：教师创建课程 → 添加章节/知识点 → 提交 → 管理员通过 → 学生凭码加入 → 我的课程出现该课程 → 学生详情不返回邀请码 → 教师名单显示学生 → 新注册学生未加入时访问 403 → 教师按用户名添加后可访问 → 轮换后旧码 404。
  - 前端：教师课程卡片与编辑器（章节、知识点、邀请码、学生名单）、管理员课程审核弹窗、学生“我的课程”与加入课程、学生课程详情页；侧栏在课程子页面保持高亮。

> 说明：当前 `approved` 课程结构锁定，避免审核后内容发生变化；如需修改已发布课程，纳入后续“课程修订/重新审核”能力。运行时验证在本地演示库留下课程 `P1.4 Demo Course 32998` 与学生 `p14student32998`。

### P1.5 课程资料上传、审核与 RAG 索引

- **交付**：课程资料的 multipart 上传（pdf/docx/pptx/png/jpg/jpeg，≤200MB），支持单次最多 10 个文件的批量上传；路径清洗与磁盘存储；RAG client（超时、429 重试、错误归一化）；每课程一个 RAG 分组；管理员审核通过后后台索引；`indexed/failed` 与重试；下载与软删除；RAG 健康检查。仅课程教师可上传，仅已选学生可查看已审核资料。
- **前端**：教师资料上传（单文件/批量）、列表/状态/重试；管理员资料审核。
- **测试**：类型/大小/路径穿越；分组幂等；审核→索引状态机；RAG 成功/失败/429/超时；引用前缀；软删除；未选学生 403。
- **联调**：启动 RAG 容器、注册账号/API Key，上传示例 docx 并确认 `indexed`。
- **提交**：`feat(material): upload, review and real RAG indexing`
- **验收记录（2026-10-23，提交 `6e9c96b`）**：
  - 后端 `pytest -q`：**69 passed**（含批量上传用例）；`ruff check app tests` / `ruff format --check app tests`：通过。
  - 前端 `npm run test:unit -- --run`：**15 个测试文件 / 27 个测试通过**；`npm run build`：成功。
  - 数据库：新增 `materials` 表与 `courses.rag_group_id` 字段，迁移 `c3d4e5f6a7b8` 已在 MySQL 与 SQLite 测试库验证。
  - RAG 接入：本机 RAG 服务实际映射端口 **18000**；通过 `scripts/register_rag_key.py` 注册 `edumate_service` 账号并签发 API Key，Key 仅写入本地 `.env`（已 gitignore）。`GET /materials/rag-health` 返回 `status=ok / reachable=true / auth_ok=true`。
  - 新增接口：`GET/POST /materials`、`GET /materials/{id}`、`GET /materials/{id}/download`、`POST /materials/{id}/review`、`POST /materials/{id}/index/retry`、`DELETE /materials/{id}`、`GET /materials/rag-health`。
  - 上传：PDF/DOCX/PPTX/PNG/JPG/JPEG，单文件 ≤200MB，文件名清洗，磁盘按 `courses/{course_id}/m{material_id}__{filename}` 存储；非课程教师/学生/未发布课程均被拒绝。
  - 批量上传（提交 `712c39a`）：`POST /materials/batch` 支持单次 ≤10 个文件，统一课程/章节/知识点；多文件标题自动取文件名，单文件可自定义标题；返回 `items/succeeded/failed/errors`，部分失败不影响成功文件；类型或大小等批次级校验不通过时整批拒绝、不落库。
  - 索引状态机：上传 `pending` → 管理员通过触发后台索引 `indexing` → `indexed` / `failed`；失败记录 `index_error` 并可由教师重试；索引文件名固定 `m<material_id>__` 前缀，供后续引用回映射。
  - RAG 分组：首次索引按 `edumate-course-{course_id}` 懒创建并持久化 `rag_group_id`；同课程后续资料复用同一分组。
  - 权限：教师仅管理自己课程资料；学生仅能访问已加入且已发布课程中 `approved` 的资料；学生详情不返回 `rag_filename/vector_doc_id/index_error`；软删除后所有角色不可访问文件（2026-10-28 起同步删除 RAG 向量，见 P1.9.1）。
  - 审计：`material.upload/approve/reject/index.retry/delete` 写入审计。
  - 真实联调：使用 `samples/机器学习基础.docx`（37KB）上传 → 管理员通过 → 后台索引 → `indexed`，RAG 分组 `edumate-course-1`（id=12）文档数 1，`vector_doc_id=75`；学生列表可见并成功下载原始文件。另验证驳回资料对学生不可见、软删除后学生不可下载。
  - 批量真实联调（2026-10-23）：一次上传 `机器学习基础.docx` 与 `数据结构与算法基础.docx`，返回 `succeeded=2`，自动标题分别为两个文件名；包含 `bad.exe` 的批次被整批拒绝（422，不落库）。审核通过第一份后索引成功（`vector_doc_id=76`），第二份软删除成功。
  - 前端：教师资料页（课程/审核/索引筛选、上传弹窗、索引状态轮询、失败重试、下载、删除、RAG 健康提示）；管理员资料审核页；学生“学习资料”页与课程详情资料区；管理员导航新增“资料审核”，仪表盘显示真实 RAG 健康状态。

> 说明：2026-10-28 RAG 已提供 `DELETE /v1/kb/groups/{gid}/documents` 接口，EduMate 软删除已改为同步删除向量（见 P1.9.1）；此前版本软删除只影响业务可见性。`samples/` 下示例 docx 与生成脚本已提交。

### P1.6 学生个人知识库与资料索引

- **交付**：
  - `knowledge_bases` 表：owner、名称、描述、RAG 分组、默认库标记、状态；学生可创建、重命名、软删除多个个人知识库；首次进入自动创建“我的知识库”。
  - 资料模型扩展：`scope=course|personal`、`knowledge_base_id`、`owner_id`，课程资料与个人资料共用索引流程。
  - 个人资料上传/列表/下载/软删除/重试索引；个人资料**不经过管理员审核**，但必须做 owner 隔离。
  - 每个个人知识库独立 RAG 分组；文件名仍使用 `m<material_id>__` 前缀以支持引用回映射。
- **前端**：学生“我的知识库”页面（知识库卡片、创建/重命名、上传资料、索引状态、删除），与课程资料明确分区。
- **测试**：默认库创建幂等；owner 隔离（他人不可读写）；分组懒创建；个人资料直接索引；失败重试；软删除；文件类型/大小校验。
- **验证**：学生创建知识库 → 上传自己的学习资料 → 索引成功 → 在问答中选择个人知识库提问并获得引用。
- **提交**：`feat(kb): personal knowledge bases and direct indexing`
- **验收记录（2026-10-23，提交 `a99239c`）**：
  - 后端 `pytest -q`：**75 passed**；`ruff check app tests` / `ruff format --check app tests`：通过。
  - 前端 `npm run test:unit -- --run`：**16 个测试文件 / 28 个测试通过**；`npm run build`：成功。
  - 数据库：新增 `knowledge_bases` 表；`materials` 增加 `scope/knowledge_base_id/owner_id`，`course_id` 改为可空；迁移 `d4e5f6a7b8c9` 已在 MySQL 与 SQLite 测试库验证。
  - 新增接口：`GET/POST /knowledge-bases`、`PUT/DELETE /knowledge-bases/{id}`、`GET/POST /knowledge-bases/{id}/materials`、`DELETE /knowledge-bases/{id}/materials/{material_id}`、`POST /knowledge-bases/{id}/materials/{material_id}/index/retry`。
  - 默认知识库：学生首次访问自动创建“我的知识库”，重复访问不重复创建；默认库不可删除，可重命名。
  - owner 隔离：仅学生本人可读写自己的知识库；其他学生访问知识库 404、访问个人资料 403；教师与管理员同样不能访问个人资料/个人知识库列表。
  - 个人资料：上传即 `approved`，无需管理员审核，直接后台索引；每知识库懒创建 `edumate-kb-{kb_id}` RAG 分组；文件名保持 `m<material_id>__` 前缀；失败可重试；软删除后不可下载。
  - 课程资料与个人资料共用 materials 表，通过 `scope` 区分；`GET /materials` 仅返回课程资料，个人资料只通过知识库接口访问。
  - 前端：学生“我的知识库”页面（知识库卡片、创建/重命名/删除、上传资料、索引状态轮询、失败重试、下载、删除）；侧栏新增入口；管理员审计动作新增知识库/个人资料动作。
  - 真实联调：学生默认知识库 id=1；创建并重命名 `P1.6 算法笔记-已重命名`（id=2）；上传 `samples/数据结构与算法基础.docx` → 直接索引成功，`vector_doc_id=80`，RAG 分组 `edumate-kb-2` 文档数 1；知识库计数 1 份资料 / 1 已索引；下载 200。另一学生访问该库 404、访问资料 403；管理员访问均 403。

> 说明：2026-10-28 起删除知识库会先同步删除其全部个人资料的 RAG 向量，再软删除并阻断访问（见 P1.9.1）；默认知识库不可删除。个人知识库资料不进入管理员资料审核列表。

### P1.7 问答、引用与问答记录（课程/个人库）

- **交付**：
  - `POST /qa/ask` 支持 `scope=course|personal|all`、`course_id`、`knowledge_base_id`。
  - 校验学生已选课程 / 知识库 owner；按范围组装 RAG `group_ids`（课程分组 + 个人库分组）。
  - 保存问题、答案、引用、耗时、hit、范围；引用映射资料/章节/页码/相似度，区分课程资料与个人资料。
  - `GET /qa/history` 支持按课程/知识库过滤；RAG 故障友好降级；资料未就绪提示。
- **前端**：学生 AI 问答页（范围选择器、气泡、引用卡、加载态、降级提示）、问答记录页。
- **测试**：课程未选 403、他人知识库 403/404、`all` 分组合并、`hit=false`、429/502/超时、引用映射、历史归属、未就绪 409。
- **验证**：学生分别对课程资料、个人知识库提问，答案引用正确来源。
- **提交**：`feat(qa): scoped RAG Q&A with citations and history`
- **验收记录（2026-10-23，提交 `d4a02ba`）**：
  - 后端 `pytest -q`：**83 passed**；`ruff check app tests` / `ruff format --check app tests`：通过。
  - 前端 `npm run test:unit -- --run`：**18 个测试文件 / 30 个测试通过**；`npm run build`：成功。
  - 数据库：新增 `qa_records` 表，迁移 `e5f6a7b8c9d0` 已在 MySQL 与 SQLite 测试库验证。
  - 新增接口：`POST /qa/ask`、`GET /qa/history`。
  - 范围：`scope=course` 必填 `course_id`；`personal` 必填 `knowledge_base_id`；`all` 至少选择其一。课程分组与个人知识库分组合并去重后传给 RAG。
  - 权限：课程问答校验已选且已发布课程；个人问答仅限知识库 owner；教师/管理员访问个人知识库问答 403/404；历史记录仅本人可见。
  - 引用：按 `^m(\d+)__(.+)$` 从 RAG `sources[].file_name` 回映射 materials，输出资料 ID、标题、原始文件名、页码、片段、相似度、课程/章节或个人知识库名称，并区分课程资料与个人资料。
  - 状态：成功写入 `status=success`；RAG 超时/429/502/连接失败等降级为友好提示并写 `status=degraded`，HTTP 仍返回 200 供前端展示；`hit=false` 保留给前端提示“未找到依据”。
  - 历史：支持按 `course_id` / `knowledge_base_id` / `scope` 过滤与分页；未就绪课程或个人库返回 409。
  - 前端：学生 AI 学伴页（课程/个人库/综合范围切换、课程与知识库选择、聊天气泡、引用卡、加载动画、降级/未找到依据标签、建议问题）；问答记录页（范围/课程/知识库筛选、答案、引用、状态、分页）。
  - 真实联调：课程范围提问“什么是监督学习？”`hit=true`，返回课程资料引用（含 m4/m6）；个人知识库提问“数据结构的基础知识包括哪些内容？”`hit=true`，返回个人资料 m11 的多页引用；综合范围同时返回课程与个人资料引用；历史记录 total=3 且 `scope=personal` 过滤正确。

> 说明：当前为同步单轮问答（RAG 无状态），流式/多轮上下文属于 P2.7；RAG 调用超时上限 300 秒，失败时以 degraded 记录而不是抛 5xx。

### P1.8 基础推荐与学生首页（已选课程）

- **交付**：已选课程内的热门、同章节、相似资料推荐 + 理由；个人知识库最近资料；浏览/下载计数；Redis 可选缓存与降级；学生首页聚合已选课程、热门资料、推荐。
- **前端**：学生首页课程卡片 + 热门资料 + 推荐区块（对齐参考图），无已选课程时展示加入课程引导。
- **测试**：排序稳定、章节过滤、相似度、无数据兜底、跨课程隔离、仅已发布且已索引、未选课程不出现。
- **验证**：新学生加入课程后看到课程与热门资料；浏览后出现同章节/相似推荐及理由。
- **提交**：`feat(recommend): recommendations for enrolled courses and student home`
- **验收记录（2026-10-23，提交 `30a4aae`）**：
  - 后端 `pytest -q`：**93 passed**；`ruff check app tests` / `ruff format --check app tests`：通过。
  - 前端 `npm run test:unit -- --run`：**19 个测试文件 / 33 个测试通过**；`npm run build`：成功。
  - 数据库：新增 `material_views` 表（user_id + material_id 唯一，记录最近浏览时间），迁移 `f6a7b8c9d0e1` 已在 MySQL 与 SQLite 测试库验证。
  - 新增接口：`GET /recommendations`、`GET /home/overview`、`POST /materials/{material_id}/view`；下载同时记录浏览时间。
  - 推荐范围：只使用学生已选、且课程 `approved`、资料 `approved` 且 `index_status=indexed` 的课程资料；未选课程、待审核、未索引资料一律不进入候选。
  - 热门：按 `view_count + download_count * 2` 排序，依次以浏览数、创建时间、ID 稳定排序；理由包含浏览/下载次数，无行为时标记“新上架资料”。
  - 同章节：以学生最近浏览（或显式 `material_id`）为种子，推荐同课程同章节、不同知识点的资料；相似：推荐共享同一知识点的资料；三类均带中文理由；同章节与相似互斥，首页统计按唯一资料去重。
  - 缓存：热门列表使用 Redis（`edumate:recommend:hot:{user}:{course}:{limit}`，TTL 60s）；Redis 不可用或关闭时自动跳过，所有缓存异常吞掉并降级为数据库查询。
  - 学生首页：聚合已选课程卡片、热门资料、同章节/相似推荐及理由、个人知识库最近资料、近 7 天问答数、个人资料数；无课程时展示加入课程引导；`average_mastery` 预留为 `null`，阶段二接入。
  - 前端：重写学生首页为动态数据（课程、热门、推荐、个人资料），点击资料先记录浏览再进入课程详情；新增首页单元测试。
  - 真实联调：学生首页返回 2 门已选课程、4 条热门、个人知识库最近资料；教师向“数据结构”课程上传 3 份带章节/知识点关联的资料并经管理员审核、真实索引完成后，学生浏览 m12 → 同章节推荐 m14（理由“同属「1.绪论」”）、相似推荐 m13（理由“共享知识点「1.1数据结构基础」”）；Redis 中可见 `edumate:recommend:hot:3:0:5` 缓存键。

> 说明：推荐只覆盖课程内已索引资料；跨课程相似仅限学生已选课程；热门缓存 TTL 60 秒，浏览后个性化分组即时重新计算；浏览明细表每个“学生+资料”只保留最近一条，行为事件明细与掌握度建模属于 P2.2。

### P1.9 部署、种子数据与阶段一验收

- **交付**：前后端 Dockerfile、Nginx、完整 compose、示例 docx、演示种子（5 账号、3 课程、邀请码、选课关系、章节/知识点、已审核资料、示例个人知识库、可选 RAG 索引）、冒烟脚本、README/CLAUDE、`docs/{requirements,api,rag-contract}.md`、演示脚本；tag `v0.1.0-phase1`。
- **测试**：全量 pytest、前端 Vitest/build、真实 RAG 集成测试、compose 冒烟。
- **验证**：完成第 9 节阶段一验收流程。
- **提交**：`chore(release): phase 1 deployment, demo data and acceptance docs`
- **验收记录（2026-10-27，提交 `545ad12`）**：
  - 后端 `pytest -q`：**101 passed, 1 skipped**（默认真实 RAG 测试跳过）；`ruff check` / `ruff format --check`：通过。
  - 前端 `npm run test:unit -- --run`：**20 个测试文件 / 36 个测试通过**；`npm run build`：成功。
  - 部署产物：`deploy/Dockerfile.api`、`deploy/Dockerfile.web`、`deploy/nginx.conf`、`deploy/start-api.sh`、完整 `docker-compose.yml`、`.dockerignore`；API 镜像 400MB、Web 镜像 78MB。
  - Compose：`docker compose up -d --build` 后 `edumate-api`、`edumate-web`、`edumate-mysql`、`edumate-redis` 均为 healthy；API 启动自动执行 Alembic 迁移；Nginx `/api/` 反代、SPA fallback、`/healthz` 正常。
  - 种子数据：`scripts/seed_demo.py` 幂等创建 5 个账号（admin/teacher/teacher2/student/student2）、3 门已发布课程（邀请码 AI2026AA、DS2026BB、PY2026CC）、章节/知识点、4 条选课关系、6 份课程资料、2 份个人知识库资料；`--with-rag` 后 8 份资料全部 `indexed`。
  - 冒烟：`scripts/smoke_phase1.py` 22 项检查全部通过，覆盖健康、三角色登录、管理员治理、教师课程/资料、学生首页/课程/资料/推荐/知识库/问答历史、真实 RAG 健康、Web SPA 与 Nginx 健康。
  - Web 代理：`http://127.0.0.1:8080/api/v1/auth/login` 200，`/student/home` SPA 200。
  - 真实 RAG：`RUN_RAG_TESTS=1 pytest -m integration tests/integration/test_rag_live.py` 通过（健康、建组、上传、提问）。
  - 降级验收：停止 RAG 容器后，学生首页/课程/资料/推荐/知识库均 200；问答返回 HTTP 200 + `status=degraded`，RAG 恢复后健康正常。
  - 文档：新增 `docs/api.md`、`docs/rag-contract.md`、`docs/demo.md`；README/CLAUDE 更新 Docker 部署、演示数据、冒烟与端口说明。
  - 发布：tag `v0.1.0-phase1`。

### P1.9.1 软删除同步 RAG 文档删除

- **背景**：RAG 服务新增 `DELETE /v1/kb/groups/{gid}/documents/{did}` 与按 `file_name` 删除接口。RAG 知识库是派生索引，本地软删除不同步会导致已删资料继续被检索和引用。
- **交付**：
  - `RagClient.delete_document()`、`delete_document_by_name()`：DELETE 请求复用 429/5xx 重试；404 视为已删除终态，不视为失败。
  - 资料软删除：正在索引返回 409；优先按 `vector_doc_id` 删除，缺失/404 时按 `rag_filename` 兜底；成功后清空 `vector_doc_id`；RAG 失败返回 502 且不改变本地状态。
  - 知识库软删除：先删除库内全部个人资料向量（任一失败则整体不落库），再软删除知识库；正在索引返回 409。
  - 审计：`material.delete` 记录 `vector_doc_id/rag_vector_deleted`；`knowledge_base.delete` 记录 `material_count/rag_synced`。
  - 文档：更新 `docs/rag-contract.md`、`docs/api.md`、README/CLAUDE 约定。
- **测试**：RAG 客户端按 id/文件名删除与 404 幂等；课程资料删除调用 RAG 并清空 doc id；RAG 失败阻断删除；索引中 409；个人资料删除与知识库级联删除；知识库 RAG 失败回滚。
- **验证**：本地/真实 RAG 环境删除已索引资料后，文档列表不再包含对应文件，问答不再引用；RAG 停止时删除返回 502 且资料仍可访问。
- **约束**：本次不重建 Docker 镜像，部署重建留待用户确认。
- **提交**：`feat(material): sync RAG document deletion on soft delete`
- **验收记录（2026-10-28，提交 `20e8d4f`）**：
  - 后端 `pytest -q`：**107 passed, 1 skipped**（新增 6 个删除相关测试）；`ruff check` / `ruff format --check`：通过。
  - 前端 `npm run test:unit -- --run`：**20 个测试文件 / 36 个测试通过**；`npm run build`：成功；删除确认文案更新为“同步清理 RAG 向量”。
  - 真实 RAG 联调（分组 26）：上传 `m999__verify.docx` → `doc_id=116` → 按 id 删除 `True`，重复删除 `False`，文档列表 `[]`；重新上传得 `doc_id=117` → 按文件名删除 `True`，重复删除 `False`，文档列表 `[]`。
  - 未执行 `docker compose build/up`，现有容器仍运行 P1.9 镜像；代码需在下次确认后重建生效。

### P1.10 阶段一收尾：前端阶段残留清理与教师首页

- **背景**：阶段一验收后发现教师首页仍为静态占位（含 `P1.4 接入` / `P1.5 接入` / `P1.6 接入` / `阶段二接入` 字样），占位页、路由描述与角色权限页残留阶段开发用语，导航仍保留未交付模块入口，顶栏搜索框与通知按钮无任何行为。
- **交付**：
  - 教师首页接入真实接口（复用 `GET /courses`、`GET /materials`，无后端改动）：我的课程（含已发布数）、待审核资料、选课人次、已索引资料（索引失败数量在提示中展示）；最近动态合并最近课程与最近资料并按时间倒序展示，带状态标签与跳转。
  - `PagePlaceholder` 移除 `phase` 标签与“对应阶段”表述，占位页、路由 meta（习题练习/学情看板/系统配置）与角色权限页统一改为中性“功能开发中”文案。
  - 导航下架未交付入口（学生习题练习、教师学情看板、管理员系统配置），路由保留为直接访问时的占位页；管理员首页快捷入口由“系统配置”改为“资料审核”；教师首页动作区只保留创建课程、上传资料。
  - 移除顶栏无行为的搜索框与通知铃铛；新增 `web/tests/TeacherHomeView.spec.js`，`roles.spec.js` 增加“导航不暴露未交付模块”断言；README 进度与端口表述同步更新。
- **测试**：前端 `npm run test:unit -- --run`：**21 个测试文件 / 40 个测试通过**（新增 4 个）；`npm run build`：成功；后端 `pytest -q`：**107 passed, 1 skipped**（无后端改动，回归确认）。
- **提交**：`chore(phase1): clean stage leftovers and wire teacher home`

**阶段一完成定义**：学生可自助注册；三角色可登录且权限隔离；管理员管用户/审核/查审计；教师建课、生成邀请码、添加学生、传资料、提审；学生凭邀请码或教师添加进入课程；资料审核后索引成功；学生可创建个人知识库并上传资料；学生可对课程/个人知识库提问并获得引用；记录可查；基础推荐有结果；RAG 停止时非问答功能正常；compose 一键启动。

## 5. 第二阶段（完整平台）细分

### P2.1 题库与答题

- **交付**：
  - 新表 `exercises`（题干、题型、选项、正确答案、关键词、解析、难度、章节/知识点关联、软删除）与 `answer_records`（学生作答、得分、是否正确，(exercise_id, student_id) 唯一约束）；迁移 `a1b2c3d4e5f6`。
  - 教师/管理员题库接口：`GET/POST /exercises`、`GET/PUT/DELETE /exercises/{id}`；教师仅管理自己的课程，管理员可查看全部；写操作写入审计 `exercise.create/update/delete`。
  - 学生练习接口：`GET /exercises/practice`（仅已选且已发布课程，支持课程/章节/知识点/题型/关键字与 `only_wrong`/`only_unanswered`，返回 `summary`）、`GET /exercises/mistakes`、`POST /exercises/{id}/submit`；未作答时不返回答案、关键词与解析。
  - 自动判分：单选/判断 100 或 0；多选全对 100、少选且无错选 50、错选 0；简答按关键词命中比例计分，≥60 判对并返回命中关键词；每题仅可提交一次，重复提交 409，非法答案 422 不落库。
  - 前端：教师「题库管理」页（筛选、表格、新建/编辑弹窗、按题型切换选项/答案/关键词、删除确认）；学生「习题练习」页（统计卡、课程/章节/题型筛选、全部/未作答/错题本、四种题型作答控件、提交后展示答案解析与命中关键词）；恢复学生习题练习与教师题库管理导航入口。
  - 演示数据：`scripts/seed_demo.py` 幂等写入 3 门课程共 9 道示例习题（覆盖四种题型）。
- **测试**：后端 `pytest -q`：**135 passed, 1 skipped**（新增 28 个：判分单测 15 + 集成 13）；`ruff check app tests`：通过；前端 `npm run test:unit -- --run`：**23 个测试文件 / 45 个测试通过**（新增 `TeacherExercisesView.spec.js`、`StudentPracticeView.spec.js`，更新 `roles.spec.js`）；`npm run build`：成功。
- **验证**：迁移在临时 SQLite 上验证 upgrade/downgrade，并在本地 MySQL 执行 `alembic upgrade head`；本地 8011 端口启动后端完成真实联调：教师创建四种题型 → 学生练习列表答案隐藏 → 单选 100、重复提交 409、多选少选 50、判断错误 0、简答 67 且命中关键词 → 错题本与筛选正确 → 编辑成功 → 审计记录出现 `exercise.create/update`；演示种子脚本幂等写入 9 道习题。
- **提交**：`feat(exercise): exercise bank and answering`

### P2.1.1 题库按课程分类与 Word 导入（本地模型辅助）

- **背景**：题库扁平列表不便于按课程管理；学生端需要先进入课程再练习；简答题没有关键词时也应能正常导入与判分，可接入本地 Ollama 辅助。
- **交付**：
  - 新增课程总览接口：`GET /exercises/courses`（教师自己创建的课程，管理员全部；各题型数量与最近更新时间）、`GET /exercises/practice/courses`（学生已加入且已发布课程的题量/已作答/答对/错题）。
  - Word 导入：仅 `.docx`（≤5MB、≤200 题）；`GET /exercises/import/template` 下载模板、`POST /exercises/import/preview` 解析预览（不落库）、`POST /exercises/import` 确认导入；解析器 `app/services/exercise_docx.py` 支持编号/选项/答案/解析/难度/关键词与题型标记，省略标记时自动推断题型；重复题干跳过、错误题逐题反馈不阻断其余导入；模板示例文件 `samples/题库导入模板.docx`；导入写审计 `exercise.import`。
  - 简答题关键词可留空（手动创建与导入均不强制）；无关键词时导入阶段调用本地 Ollama 生成关键词（`keywords_source=llm`），模型不可用仍可导入（`none`）。
  - 本地 Ollama 客户端 `app/services/llm_client.py`：`OLLAMA_BASE_URL/OLLAMA_MODEL/OLLAMA_TIMEOUT_SECONDS/OLLAMA_ENABLED`（Docker 默认 `host.docker.internal:11434`），超时/失败静默降级；无关键词简答作答时优先模型语义判分，失败回退参考答案相似度（忽略空白与标点）；提交响应新增 `grading_source`（`exact/keyword/llm/similarity`）与 `grading_feedback`。
  - 前端重构：学生 `/student/practice` 课程类目页 → `/student/practice/:courseId` 课程练习；教师 `/teacher/exercises` 课程类目页 → `/teacher/exercises/:courseId` 课程题库；题库页新增「下载导入模板」「导入 Word 题库」（上传 → 解析预览可导入/重复/需修正 → 确认导入 → 结果汇总）；学生作答后的题目保留原题选项，标注“我的选择 / 正确答案”并区分正确/错误样式。
  - Vite 代理目标支持 `VITE_API_PROXY_TARGET` 环境变量（默认 `http://127.0.0.1:8001`），便于绕开本机端口冲突。
- **测试**：后端 `pytest`：**162 passed, 1 skipped**（新增 Word 解析单测、LLM 响应解析单测、导入/预览/权限/重复/总览/无关键词判分集成测试）；`ruff check` / `ruff format --check`：通过；前端 `npm run test:unit -- --run`：**25 个测试文件 / 51 个测试通过**（新增课程类目页、导入预览/确认、作答后选项保留等用例）；`npm run build`：成功。
- **验证**：容器 HTTP 接口真实联调——5 题 Word 文档预览/导入（含 1 道无关键词简答由本地 Ollama 提取关键词 `['带标签数据','输入到输出映射','无标签数据','发现结构']`），重复导入跳过 5；手动创建无关键词简答由 Ollama 判分 95 分并返回评分理由（1.0 秒）；学生练习/错题/概览统计、教师课程题库计数同步正确；测试题已软删除。
- **提交**：`feat(exercise): course-based bank, word import and local LLM assistance`

### P2.1.2 教师课程管理删除课程

- **背景**：教师在课程管理页缺少删除入口，误建的草稿或不再使用的课程无法清理。
- **交付**：
  - 接口：`DELETE /courses/{id}`（权限复用 `course:create`，教师仅可删除自己的课程，管理员可删除任意课程）；待审核课程返回 `409`；课程有学生加入时需 `?confirm=true`（否则 `409`）；课程资料处于 `indexing` 时返回 `409`。
  - 级联清理：章节、知识点、选课、资料（含 `material_views`、上传文件与 RAG 向量）、习题与答题记录一并删除；`qa_records` 保留并将 `course_id` 置空；响应返回 `removed` 统计；审计记录 `course.delete`（含删除前资源计数与 RAG 向量清理数）。
  - RAG 一致性：删除前逐个清理课程已索引资料的 RAG 文档（沿用资料删除的 404 幂等规则）；RAG 删除失败返回 `502` 且不删除本地课程，恢复后可重试。
  - 前端：「课程管理」卡片新增「删除」按钮（待审核状态不显示）；无学生加入的课程二次确认，已有学生加入的课程需输入课程名称确认；审计页新增“删除课程”标签。
  - 权限描述由“课程创建”更新为“课程管理（创建、编辑与删除自己的课程）”。
- **测试**：后端新增 `tests/integration/test_course_delete.py`（草稿删除与子表清理、权限与待审核锁定、已发布需确认与完整级联、RAG 删除失败回滚、索引中拒绝）；前端 `TeacherCoursesView.spec.js` 新增删除确认、课程名输入校验、取消不删除、待审核无删除按钮用例。
- **提交**：`feat(course): delete course with cascade cleanup and RAG sync`

### P2.2 行为采集与掌握度

- **交付**：
  - 新表 `learning_events`（student_id、event_type、course_id、material_id、exercise_id、knowledge_id、knowledge_base_id、dedup_key、payload_json，`(student_id, dedup_key)` 唯一）与 `knowledge_mastery`（student_id、knowledge_id、course_id、mastery、attempt_count、correct_count、study_count、last_event_at、last_event_type，`(student_id, knowledge_id)` 唯一）；迁移 `b3c4d5e6f7a8`。
  - 行为采集：学生浏览/下载资料（同一资料按天去重）、调用 `POST /materials/{id}/complete` 标记资料学完（每份资料一次，幂等）、提交习题（每题一次）、AI 问答（每条问答记录一次）；仅记录学生行为，事件与业务动作同事务提交；课程删除时随课程级联清理。
  - 掌握度模型：`app/services/mastery_service.py` 纯函数 `bkt_update`（学习 0.10、失误 0.15、猜测 0.25、先验 0.25）与 `study_boost`（完成资料学习转移）；答题按 `is_correct` 更新 `attempt_count/correct_count`（题目需关联 `knowledge_id`）；资料完成关联知识点则更新该点，仅关联章节则更新该章全部知识点；未评估知识点返回冷启动默认值 0.25 且 `observed=false`；等级 `weak<0.4` / `medium<0.7` / `strong>=0.7` / `unobserved`。
  - 接口：`GET /mastery`（学生本人，支持 `course_id`；返回 summary、课程/章节/知识点明细（mastery/percent/level/observed/答题与学习次数）与最近 10 条学习行为）；`POST /materials/{id}/complete`；`GET /materials` 学生视角新增 `completed_by_me`；`GET /home/overview` 的 `stats` 接入真实 `average_mastery` 并新增 `knowledge_count/observed_knowledge_count/weak_knowledge_count`。
  - 前端：学生导航新增「学习掌握度」（`/student/mastery`：课程筛选、统计卡、章节知识点进度条与等级、最近学习行为）；章节资料页与学习资料页新增「标记学完」按钮及已学完状态；学生首页新增「平均掌握度」统计卡。
- **测试**：后端 `pytest`：**176 passed, 1 skipped**（新增 `tests/unit/test_mastery_bkt.py` 5 个 BKT/边界/等级单测与 `tests/integration/test_mastery.py` 4 个集成测试：冷启动与权限、答题事件与掌握度升降、资料浏览/下载/完成去重与章节规则、问答事件与课程删除清理）；`ruff check` / `ruff format --check`：通过；前端 `npm run test:unit -- --run`：**26 个测试文件 / 60 个测试通过**（新增 `MasteryView.spec.js`，更新学生首页/资料页/导航用例）；`npm run build`：成功。
- **验证**：迁移在临时 SQLite 验证 upgrade/downgrade；临时 SQLite + 真实 uvicorn（8012）HTTP 冒烟：冷启动平均掌握度 0.25 → 答对 1 题并完成关联资料后知识点掌握度 0.5781 → 0.6203（答题 1 次、完成资料 1 次、等级巩固中），未评估知识点保持 0.25，最近行为为完成资料/浏览资料/习题作答，首页 `average_mastery=0.4351`、`observed_knowledge_count=1`，学生资料列表 `completed_by_me=true`，教师访问 `/mastery` 返回 403。（Docker 守护进程当时未运行，容器未重建；启动容器后启动脚本会自动执行迁移。）
- **提交**：`feat(mastery): learning events and knowledge mastery`

### P2.3 个性化推荐 v2

- **交付**：
  - 新表 `recommend_logs`（student_id、request_id、variant、material_id、course_id、knowledge_id、channel、rank、score、reason、feedback、feedback_at；`(student_id, request_id, material_id)` 唯一）；迁移 `c4d5e6f7a8b9`。
  - 排序引擎 `app/services/recommend_ranker.py`（纯函数）：`assign_variant` 按学生 ID 稳定分桶；`merge_candidates` 按渠道优先级合并多渠道命中；`score_candidate` 规则打分（渠道权重 薄弱 45 / 相似 34 / 个人 30 / 同章节 26 / 热门 20 × 相关度 + 对数热度 10 + 30 天新鲜度 8 + 实验组多渠道加成 4）；`rank_candidates` 同分按资料 ID 稳定排序；`diversify` 按同课程最多 2 条贪心重排。
  - 召回渠道（限定已选且已发布课程与本人个人知识库）：`hot`、`same_chapter`、`similar`、`weak_knowledge`（掌握度 <40% 且已有答题/学习记录，按薄弱程度提升相关度）、`personal`（本人已索引个人资料）；统一排除已标记学完资料、已 `dislike` 资料与种子资料；未发布、未索引、未选课程资料不会进入候选。
  - 接口：`GET /recommendations` 保留旧版 `seed/groups/total` 并新增 `items`（含 `channel/channel_label/channels/reason/score/rank`）、`variant`、`request_id`，每次请求按展示项写入 `recommend_logs`；`POST /recommendations/feedback`（`click/like/dislike`，`dislike` 后永久排除，缺日志时补写手动日志，需学生权限与资料可见性）；`GET /home/overview` 的 `recommendations` 同步返回 `items/variant/request_id`，旧版 `stats.recommendation_count` 口径保持不变。
  - A/B：默认 `RECOMMEND_AB_ENABLED=true`、`RECOMMEND_AB_TREATMENT_PERCENT=50`；A 组仅使用热门/同章节/相似渠道，B 组额外启用薄弱知识点与个人知识库召回及多渠道加成；分组随响应和日志返回。
  - 前端：学生首页「为你推荐」新增「个性化推荐」列表（渠道标签、课程/知识库、理由、推荐度分数），支持点击记录 `click`、「有用」与「不感兴趣」（移出当前列表并后续排除）；原有热门与同章节/相似分组保留。
- **测试**：后端 `pytest`：**189 passed, 1 skipped**（新增 `tests/unit/test_recommend_ranker.py` 8 个分桶/合并/排序/多样性/新鲜度/标签单测与 `tests/integration/test_recommend_v2.py` 5 个集成测试：薄弱召回与日志、A/B 渠道差异、反馈排除与记录、冷启动与学完排除、首页个性化透出）；`ruff check` / `ruff format --check`：通过；前端 `npm run test:unit -- --run`：**26 个测试文件 / 61 个测试通过**（更新 `StudentHomeView.spec.js` 覆盖个性化列表、点击/有用/不感兴趣反馈）；`npm run build`：成功。
- **验证**：迁移在临时 SQLite 验证 upgrade/downgrade（`recommend_logs` 表与 8 个索引创建/删除正常）；本地 MySQL `alembic upgrade head` 到 `c4d5e6f7a8b9`；同步代码至 `edumate-api` 容器并重建镜像，`edumate-web` 更新前端产物；真实 HTTP 冒烟（8080 API）：学生答错知识点习题变薄弱 → B 组返回 `weak_knowledge` 置顶并写入日志；A 组不含薄弱/个人渠道；个人资料可被 B 组召回；点击/有用/不感兴趣反馈生效且不感兴趣后不再推荐；已学完资料被排除；新学生冷启动返回空列表；教师调用反馈返回 403。
- **提交**：`c04e3f8` · `feat(recommend): personalized recall, ranking and explanations`

### P2.4 知识图谱与学习路径

- `knowledge_edges`、环检测、拓扑排序、按掌握度动态调整；教师维护先修关系；学生路径可视化。
- 测试：环检测、拓扑序、先修约束、重规划、课程边界。
- 提交：`feat(path): knowledge graph and adaptive learning path`

### P2.5 教师学情看板

- 课程概览、掌握率柱状图、薄弱点排行、问题分布饼图；统计范围限定课程已选学生；ECharts；课程教师/管理员可见；CSV 导出。
- 测试：聚合口径、空数据、日期边界、越权。
- 提交：`feat(analytics): teacher learning analytics dashboard`

### P2.6 管理员高级治理

- 细粒度角色权限、系统配置、审计高级查询/导出、数据备份、健康监控、A/B 配置；敏感值脱敏；可选 Prometheus `/metrics`。
- 测试：权限即时生效、最后管理员保护、配置脱敏、备份产物、审计过滤。
- 提交：`feat(admin): fine-grained RBAC, config, backup and monitoring`

### P2.7 RAG 流式问答与检索增强

- 后端 SSE 代理 `/qa/ask/stream`（保持课程/个人知识库范围参数）；前端流式回答/停止/引用渐显；`/v1/rag/retrieve` 引用增强；索引批量/重试；指标记录。
- 测试：SSE delta/done/error、断流、429、引用映射、前端流式渲染。
- 提交：`feat(qa): streaming answers and enhanced retrieval`

### P2.8 评估实验与完整交付

- ≥20 问评测集；Recall@5、引用准确率、hit 率、延迟；推荐 NDCG@10；`docs/evaluation.md`；完整 compose、演示脚本、答辩材料；tag `v1.0.0`。
- 测试：指标计算、评估可重复、全量回归。
- 提交：`chore(release): evaluation, full deployment and v1.0.0`

## 6. 固定验收流程（阶段一）

1. `docker compose up -d --build`：四容器 healthy；`GET /api/v1/health/ready` 返回 DB/Redis/RAG 状态。
2. 新学生访问登录页 → 切换“注册” → 创建账号 → 自动登录进入学生首页。
3. 管理员登录 → 建/禁用用户 → 分配角色 → 审核课程与资料 → 审计日志出现记录。
4. 教师登录 → 建课“人工智能基础入门” → 章节/知识点 → 提交审核 → 管理员通过 → 获取邀请码 → 上传示例 docx → 管理员通过 → 后台索引状态 `indexed`。
5. 学生凭邀请码加入课程（或教师按用户名添加）→ 我的课程出现该课程 → 对课程资料提问 → 答案 + 引用 → 记录可查。
6. 学生创建个人知识库 → 上传自己的学习资料 → 索引成功 → 选择个人知识库提问 → 引用指向个人资料。
7. 学生首页展示已选课程、热门资料与推荐（带理由）。
8. RAG 停止：问答友好降级，首页/课程/推荐/审计正常。
9. 全量测试与构建通过；推送成功；tag `v0.1.0-phase1`。

## 7. 变更记录

| 日期 | 版本 | 变更 |
|---|---|---|
| 2026-10-22 | v1.0 | 初始流程落库；16 个小阶段；确认 RAG 适配现有 `/v1` API |
| 2026-10-23 | v1.1 | 新增学生自助注册（P1.2b）；新增课程邀请码/教师拉人/选课（P1.4）；新增学生个人知识库（P1.6）；原问答/推荐/部署顺延为 P1.7-P1.9，共 18 个小阶段 |
| 2026-10-23 | v1.2 | 完成 P1.3 管理员治理：用户管理、角色权限矩阵、审计日志与脱敏、最后管理员保护；新增 `audit_logs` 迁移 |
| 2026-10-23 | v1.3 | 完成 P1.4 课程体系、审核流、邀请码与选课；新增课程/章节/知识点/选课表与课程审计动作；已发布课程结构锁定 |
| 2026-10-23 | v1.4 | 完成 P1.5 资料上传、审核与真实 RAG 索引；新增 materials 表、课程 rag_group_id、RAG 客户端与健康检查；RAG 本机端口确认为 18000 |
| 2026-10-23 | v1.5 | P1.5 增强（`712c39a`）：教师课程资料支持批量上传（≤10 个/批），新增 `/materials/batch`，前端上传弹窗支持多选与部分失败反馈 |
| 2026-10-23 | v1.6 | 完成 P1.6 学生个人知识库：默认库自动创建、owner 隔离、独立 RAG 分组、个人资料直接索引与重试/软删除；materials 扩展 scope |
| 2026-10-23 | v1.7 | 完成 P1.7 范围问答：课程/个人库/综合检索、引用回映射、RAG 降级、问答历史与前端问答/记录页；新增 qa_records |
| 2026-10-23 | v1.8 | 完成 P1.8 基础推荐与学生首页：已选课程内热门/同章节/相似推荐及理由、浏览与下载计数、Redis 热门缓存降级、个人知识库最近资料、学生首页聚合；新增 material_views |
| 2026-10-26 | v1.8.1 | 体验优化：学生课程资料并入章节页；问答引用折叠；教师可维护已发布课程并映射资料章节；角色权限页收窄；新增课程/资料自动审核（人工兜底）与批量审核 |
| 2026-10-26 | v1.8.2 | 新增学生资料在线预览：PDF/图片原生预览，DOCX/PPTX 前端解析，预览不增加下载次数；新增资料 preview 接口与预览弹窗 |
| 2026-10-27 | v1.9 | 完成 P1.9 部署与阶段一验收：Dockerfile/Nginx/完整 compose、5 账号/3 课程演示种子、幂等--with-rag 索引、冒烟脚本、API/RAG/演示文档；发布 tag `v0.1.0-phase1` |
| 2026-10-28 | v1.10 | P1.9.1 软删除同步 RAG：资料/知识库删除调用 RAG DELETE，404 幂等，索引中 409，RAG 失败 502 不落库；清理 `vector_doc_id` 并扩展删除审计；RAG 契约/API/README/CLAUDE 同步更新 |
| 2026-12-24 | v1.11 | 阶段一收尾（P1.10）：教师首页接入真实课程/资料数据并清理 P1.x/阶段二占位；占位页、路由、角色权限页文案去阶段化；下架未交付导航入口；移除顶栏无效搜索与通知；补教师首页与导航契约单测 |
| 2026-12-24 | v1.12 | 完成 P2.1 题库与答题：新增 `exercises`、`answer_records` 迁移；教师题库 CRUD 与权限隔离；学生练习、自动判分（单选/多选/判断/简答关键词）、重复提交 409、错题本；教师题库管理页与学生习题练习页；演示种子新增 9 道示例习题 |
| 2026-12-24 | v1.13 | P2.1.1 题库增强：学生/教师按课程类目进入；新增课程总览接口；Word（.docx）题库导入（模板下载、解析预览、确认导入、重复跳过、逐题错误、审计 `exercise.import`）；简答关键词可空；接入本地 Ollama 辅助关键词提取与语义判分（不可用自动降级相似度）；作答后保留原题选项并标注我的选择/正确答案；Vite 代理支持 `VITE_API_PROXY_TARGET` |
| 2026-12-24 | v1.14 | P2.1.2 课程删除：教师课程管理新增删除按钮与 `DELETE /courses/{id}`；待审核课程锁定、有学生加入需名称确认、索引中拒绝；级联清理章节/知识点/选课/资料与 RAG 向量/习题/答题记录并清理上传文件，问答记录保留；RAG 失败 502 不落库；审计 `course.delete` |
| 2026-12-24 | v1.15 | 完成 P2.2 行为采集与掌握度：新增 `learning_events` 与 `knowledge_mastery` 迁移；采集资料浏览/下载/完成、习题作答、问答行为并幂等去重；简化 BKT + 完成资料规则提升 + 冷启动先验 25%；新增 `GET /mastery`、`POST /materials/{id}/complete`，资料列表返回 `completed_by_me`，学生首页接入 `average_mastery`；前端新增「学习掌握度」页、资料「标记学完」与首页掌握度统计卡 |
| 2026-12-24 | v1.16 | 完成 P2.3 个性化推荐 v2：新增 `recommend_logs` 迁移；`recommend_ranker` 纯函数实现薄弱知识点/热门/同章节/相似/个人知识库五路召回合并、规则打分、同课程最多 2 条多样性重排与 A/B 分桶；`GET /recommendations` 增加 `items/variant/request_id` 并写展示日志；新增 `POST /recommendations/feedback`（点击/有用/不感兴趣，不感兴趣永久排除）；排除已学完资料；首页「为你推荐」新增个性化列表与反馈按钮 |
