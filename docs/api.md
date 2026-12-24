# EduMate API 参考

- 基础地址：`http://127.0.0.1:8001/api/v1`（本地）或 `http://localhost:8080/api/v1`（Docker Web）
- 交互文档：`/docs`、`/openapi.json`
- 认证：除登录、注册、健康检查外，均需 `Authorization: Bearer <JWT>`
- 请求追踪：可传 `X-Request-ID`，响应头会回显；未传时自动生成

## 统一响应

成功：

```json
{ "code": 0, "message": "ok", "data": {} }
```

失败：

```json
{ "code": 1004, "message": "资料不存在", "data": null }
```

常见错误码：`1001` 参数错误、`1002` 未认证、`1003` 无权限、`1004` 不存在、`1005` 冲突、`2001` 认证失败、`5030` 服务未就绪、`5000` 服务器错误。

## 认证与用户

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/auth/register` | 学生自助注册，成功后返回 token |
| POST | `/auth/login` | 用户名密码登录 |
| GET | `/auth/me` | 当前用户与角色权限 |
| PUT | `/auth/password` | 修改密码，旧 token 失效 |

JWT 载荷包含 `sub/ver/role/iat/exp`；角色变更或改密会递增 `token_version`。

## 管理员

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/admin/stats` | 用户、角色、审计统计 |
| GET | `/admin/users` | 用户分页、搜索、角色/状态筛选 |
| POST | `/admin/users` | 创建教师/管理员/学生 |
| PUT | `/admin/users/{id}` | 编辑用户/角色 |
| PUT | `/admin/users/{id}/status` | 启用/禁用 |
| POST | `/admin/users/{id}/reset-password` | 重置密码 |
| GET | `/admin/roles` | 角色与权限矩阵 |
| GET | `/admin/review-policy` | 自动审核开关与规则 |
| GET | `/admin/audit-logs` | 审计日志分页/筛选 |

保护规则：不能禁用自己，不能禁用最后一个管理员。

## 课程、章节与选课

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/courses` | 角色化课程列表 |
| POST | `/courses` | 教师创建课程 |
| GET | `/courses/{id}` | 课程详情（含章节/知识点） |
| PUT | `/courses/{id}` | 编辑课程（草稿/驳回/已发布） |
| DELETE | `/courses/{id}` | 永久删除课程；支持 `?confirm=true`（已有学生加入时必须传）；返回清除数量统计 |
| POST | `/courses/{id}/submit` | 提交审核；符合规则时自动发布 |
| POST | `/courses/{id}/review` | 管理员通过/驳回 |
| POST | `/courses/batch/review` | 批量通过/驳回 |
| GET/POST | `/courses/{id}/chapters` | 章节列表/创建 |
| PUT/DELETE | `/courses/{id}/chapters/{chapter_id}` | 章节修改/删除 |
| GET/POST | `/courses/{id}/chapters/{chapter_id}/knowledges` | 知识点列表/创建 |
| PUT/DELETE | `/courses/{id}/chapters/{chapter_id}/knowledges/{knowledge_id}` | 知识点修改/删除 |
| POST | `/courses/join` | 学生凭邀请码加入 |
| GET/POST | `/courses/{id}/students` | 学生名单与教师添加 |
| DELETE | `/courses/{id}/students/{student_id}` | 移出学生 |
| POST | `/courses/{id}/invite/rotate` | 轮换邀请码 |
| PUT | `/courses/{id}/invite` | 启停邀请码 |

学生只能访问已选且 `approved` 的课程；教师只能管理自己的课程。

删除课程规则：
- 待审核（`pending`）课程锁定，返回 `409`；有资料处于 `indexing` 时返回 `409`。
- 课程已有学生加入（`student_count > 0`）时需传 `confirm=true`，否则返回 `409`。
- 删除会级联清除章节、知识点、选课、资料（含 `material_views`、上传文件与对应 RAG 向量）、习题与答题记录；`qa_records` 保留并将 `course_id` 置空。
- 已索引资料会先调用 RAG 删除接口；RAG 不可用时返回 `502`，课程与本地数据保持不变，恢复后可重试；该删除不可恢复。
- 成功返回 `removed` 统计（章节、知识点、资料、习题、答题记录、学生、RAG 向量数），并写入审计 `course.delete`。

## 课程资料

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/materials` | 资料列表，支持 `course_id/chapter_id/status/index_status/keyword` |
| POST | `/materials` | 单文件上传（multipart） |
| POST | `/materials/batch` | 批量上传（≤10 个） |
| GET | `/materials/{id}` | 资料详情 |
| PUT | `/materials/{id}/mapping` | 关联/取消章节与知识点 |
| POST | `/materials/{id}/review` | 管理员审核 |
| POST | `/materials/batch/review` | 批量审核 |
| POST | `/materials/{id}/index/retry` | 重试 RAG 索引 |
| DELETE | `/materials/{id}` | 软删除并同步删除 RAG 向量；索引中返回 409，RAG 不可用返回 502 |
| POST | `/materials/{id}/complete` | 学生标记资料已学完（幂等）；首次完成按规则更新关联知识点掌握度 |
| POST | `/materials/{id}/view` | 记录浏览 |
| GET | `/materials/{id}/preview` | 在线预览（inline，不计下载） |
| GET | `/materials/{id}/download` | 下载（计下载次数） |
| GET | `/materials/rag-health` | RAG 健康状态 |

支持类型：PDF、DOCX、PPTX、PNG、JPG、JPEG；单文件上限 200MB。自动审核仅覆盖关联章节的 PDF/DOCX/PPTX。学生调用资料列表时每项额外返回 `completed_by_me`（是否已标记学完）。

## 个人知识库

| 方法 | 路径 | 说明 |
|---|---|---|
| GET/POST | `/knowledge-bases` | 我的知识库列表/创建；首次访问自动创建默认库 |
| PUT/DELETE | `/knowledge-bases/{id}` | 重命名/软删除（默认库不可删）；删除前同步清理该库全部 RAG 向量 |
| GET/POST | `/knowledge-bases/{id}/materials` | 个人资料列表/上传 |
| DELETE | `/knowledge-bases/{id}/materials/{material_id}` | 删除个人资料 |
| POST | `/knowledge-bases/{id}/materials/{material_id}/index/retry` | 重试索引 |

个人知识库按 `owner_id` 隔离，教师与管理员也不能访问。

## AI 问答

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/qa/ask` | 课程/个人库/综合范围问答 |
| GET | `/qa/history` | 本人问答记录与筛选 |

`scope` 取值：`course`（必填 `course_id`）、`personal`（必填 `knowledge_base_id`）、`all`（至少一个）。RAG 故障降级为 HTTP 200 + `status=degraded`，不会返回 5xx。

## 推荐与首页

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/recommendations` | 旧版分组（`groups.hot/same_chapter/similar`）+ 个性化列表 `items`、`variant`、`request_id` |
| POST | `/recommendations/feedback` | 推荐反馈：`{material_id, action: click/like/dislike, request_id?}` |
| GET | `/home/overview` | 学生首页聚合（`recommendations.items/variant/request_id` 同步返回） |

推荐只使用已选、已发布且 `index_status=indexed` 的课程资料，以及学生本人已索引的个人知识库资料。热门列表使用 Redis 缓存，Redis 故障自动降级。

个性化 v2：

- **召回渠道**：`hot` 热门、`same_chapter` 同章节、`similar` 相似、`weak_knowledge` 薄弱知识点（掌握度 <40% 且已有学习/答题记录）、`personal` 个人知识库；排除本人已标记学完、已点“不感兴趣”和当前种子资料。
- **排序与多样性**：规则打分（渠道权重 45/34/30/26/20 + 相关度 + 对数热度 + 30 天新鲜度 + 实验组多渠道加成），同分按资料 ID 升序；随后按“同课程最多 2 条”贪心重排。
- **A/B**：按学生 ID 稳定分桶，默认 50% 对照（A：仅 `hot/same_chapter/similar`）与 50% 实验（B：额外启用 `weak_knowledge`、`personal` 与多渠道加成）；`RECOMMEND_AB_ENABLED`、`RECOMMEND_AB_TREATMENT_PERCENT` 可调。
- **日志与反馈**：每次请求按展示项写入 `recommend_logs`（`request_id/variant/channel/rank/score/reason`）；`click` 记录点击，`like` 记录正向反馈，`dislike` 使该资料不再出现在后续推荐中。
- 响应项包含 `channel/channel_label/channels/reason/score/rank`；每位学生仅可访问已选课程与本人资料，越权返回 403。

## 题库与练习

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/exercises` | 教师/管理员题库列表，支持 `course_id/chapter_id/knowledge_id/type/keyword` 与分页 |
| POST | `/exercises` | 创建习题（单选/多选/判断/简答） |
| GET | `/exercises/courses` | 课程题库总览（教师：自己创建的课程；管理员：全部），含各题型数量与最近更新时间 |
| GET | `/exercises/practice/courses` | 学生练习课程总览：已加入且已发布课程的题量、已作答、答对、错题 |
| GET | `/exercises/practice` | 学生练习列表（仅已选且已发布课程），支持 `course_id/chapter_id/knowledge_id/type/keyword/only_wrong/only_unanswered`，返回 `summary` |
| GET | `/exercises/mistakes` | 学生错题本，仅返回已作答且未答对的题目，支持 `course_id` |
| GET | `/exercises/{id}` | 习题详情；学生未作答时不返回答案与解析 |
| PUT | `/exercises/{id}` | 更新习题（教师仅限自己的课程） |
| DELETE | `/exercises/{id}` | 软删除习题，保留历史答题记录 |
| POST | `/exercises/{id}/submit` | 学生提交答案；每题仅可提交一次，重复提交返回 409 |
| GET | `/exercises/import/template` | 下载标准 Word 导入模板（.docx 附件） |
| POST | `/exercises/import/preview` | 解析 Word 并预览识别结果（不落库）；multipart 字段：`file`、`course_id`、可选 `chapter_id/knowledge_id` |
| POST | `/exercises/import` | 确认导入 Word 题库；返回 `imported/skipped/failed/llm_keywords/items` |

题型与判分：

| 题型 | `type` | 答案格式 | 判分规则 |
|---|---|---|---|
| 单选 | `single` | 选项标识，如 `"A"` | 选对 100 分，否则 0 分 |
| 多选 | `multiple` | 选项标识数组，如 `["A","C"]` | 全对 100 分；少选且无错选 50 分；错选 0 分 |
| 判断 | `judge` | `"true"` / `"false"` | 正确 100 分，否则 0 分 |
| 简答 | `short` | 文本（≤2000 字） | 有 `keywords`：按命中比例计分，≥60 判对；无关键词：优先本地 Ollama 语义判分，模型不可用时按参考答案相似度计分，≥60 判对 |

- 选择题 `options` 为 `[{key, text}]`，选项标识为单个大写字母（2-8 个选项，前端编辑器最多 6 个）；简答题 `correct_answer` 为参考答案，`keywords` 为可选判分关键词数组（创建/导入均不强制）。
- 学生练习列表在未作答时不返回 `correct_answer/keywords/analysis`；作答后返回 `my_answer/my_score/is_correct/matched_keywords/submitted_at`，提交接口额外返回 `grading_source`（`exact/keyword/llm/similarity`）与 `grading_feedback`（模型判分理由，可为空）。
- 题库写操作记录审计 `exercise.create` / `exercise.update` / `exercise.delete`；Word 导入记录 `exercise.import`（含导入/跳过/失败数与模型提取关键词数）。

### Word 题库导入格式（仅 .docx）

- 仅支持 `.docx`（不支持旧版 `.doc`），单文件 ≤5MB，单次 ≤200 道题；损坏文件、无题目文档返回 422。
- 每题以编号开头（`1.` / `1、` / `(1)` / `第1题`），选项以 `A.` `B.` 开头；`答案：`（或 `【答案】`）、`解析：`、`关键词：`、`难度：` 为指令行。
- 题型可写 `（单选题）` 等标记，也可省略由规则推断：有选项且单字母答案 → 单选；多字母答案（`AC`/`A、C`）→ 多选；无选项且答案为 正确/错误/对/错/√/× → 判断；其余无选项 → 简答。
- 简答题可不写 `关键词：`，仍会导入；确认导入时调用本地 Ollama 为缺关键词的简答题提取关键词（返回 `keywords_source=llm`），模型不可用时照样导入（`keywords_source=none`），作答时按模型语义或相似度判分。
- 同一文档内或与原题库重复的题干标记为 `duplicate/skipped` 跳过；结构错误题目标记 `error/failed` 并给出原因，不影响其余题目导入。
- 配置项：`OLLAMA_BASE_URL`（Docker 内 `http://host.docker.internal:11434`）、`OLLAMA_MODEL`、`OLLAMA_TIMEOUT_SECONDS`、`OLLAMA_ENABLED`；模型不可用自动降级，不阻塞导入与答题。

## 行为采集与掌握度

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/mastery` | 学生本人掌握度总览，支持 `course_id` 过滤；返回 `summary`、按课程/章节/知识点明细与 `recent_events` |
| POST | `/materials/{id}/complete` | 学生标记资料已学完（幂等）；返回 `completed/created/mastery_updated` |

- 采集范围：学生浏览资料、下载资料（同一资料同一天去重）、标记完成资料（每份资料一次）、提交习题（每题一次）、AI 提问（每条问答一次）；仅记录学生行为，写入 `learning_events`，`(student_id, dedup_key)` 唯一。
- 掌握度：`knowledge_mastery` 按 `(student_id, knowledge_id)` 唯一；先验 25%，答对/答错按简化 BKT（学习 10%、失误 15%、猜测 25%）更新；完成资料按规则小幅提升（关联知识点则更新该点，仅关联章节则更新该章全部知识点）；未评估知识点返回默认值且 `observed=false`。
- 等级：`weak`（<40%，待加强）、`medium`（40%–70%，巩固中）、`strong`（≥70%，已掌握）、`unobserved`（未评估）。
- 课程删除时相关 `learning_events` 与 `knowledge_mastery` 记录随课程级联清理；`GET /home/overview` 的 `stats` 同时返回 `average_mastery`、`knowledge_count`、`observed_knowledge_count`、`weak_knowledge_count`。

## 健康检查

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/health/live` | 进程存活 |
| GET | `/health/ready` | 数据库必需、Redis 可选；返回组件状态 |
