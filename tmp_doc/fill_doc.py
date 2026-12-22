# -*- coding: utf-8 -*-
"""Fill the Qingdao University of Science and Technology comprehensive training
document with the EduMate phase-1 project content.

Leaves 学院/专业/学号/指导老师/班级/姓名 and the final evaluation table empty.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt

SRC = Path("tmp_doc/综合实训要提交文档.docx")
OUT_DIR = Path("output")
OUT = OUT_DIR / "综合实训要提交文档（已填写）.docx"

TITLE = "基于检索增强生成的高校课程智能学习辅助平台（智课学伴 EduMate）的设计与实现"

CENTER = WD_ALIGN_PARAGRAPH.CENTER
LEFT = WD_ALIGN_PARAGRAPH.LEFT
JUSTIFY = WD_ALIGN_PARAGRAPH.JUSTIFY


def _style_run(run, *, east="宋体", size=Pt(10.5), bold=False):
    run.font.name = "Times New Roman"
    run.font.size = size
    run.font.bold = bold
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:ascii"), "Times New Roman")
    rfonts.set(qn("w:hAnsi"), "Times New Roman")
    rfonts.set(qn("w:eastAsia"), east)


def reset_cell(cell, keep=1):
    """Remove every paragraph after the first `keep` paragraphs."""
    for par in list(cell.paragraphs)[keep:]:
        el = par._element
        el.getparent().remove(el)


def add_par(
    cell,
    segments,
    style,
    *,
    east="宋体",
    size=Pt(10.5),
    align=JUSTIFY,
    indent=True,
    space_before=0,
    space_after=0,
    line=1.0,
    bold=False,
):
    if isinstance(segments, str):
        segments = [(segments, bold)]
    elif isinstance(segments, tuple):
        segments = [segments]
    else:
        segments = [
            item if isinstance(item, tuple) else (item, bold) for item in segments
        ]
    par = cell.add_paragraph(style=style)
    fmt = par.paragraph_format
    fmt.space_before = Pt(space_before)
    fmt.space_after = Pt(space_after)
    fmt.line_spacing = line
    par.alignment = align
    if indent:
        fmt.first_line_indent = Pt(size.pt * 2)
    for text, bold in segments:
        run = par.add_run(text)
        _style_run(run, east=east, size=size, bold=bold)
    return par


def fill_sections(cell, blocks, style, keep=1, **kwargs):
    """blocks: list of paragraph specs; str or list of (text, bold)."""
    reset_cell(cell, keep=keep)
    for block in blocks:
        add_par(cell, block, style, **kwargs)


def set_single_line(cell, text, style, **kwargs):
    reset_cell(cell, keep=0)
    add_par(cell, text, style, **kwargs)


# ---------------------------------------------------------------------------
# document
# ---------------------------------------------------------------------------
doc = docx.Document(str(SRC))
t_task, t_prop, t_mid = doc.tables[0], doc.tables[1], doc.tables[2]

# ============================ 1. 任务书 ============================
# 题目
title_cell = t_task.rows[0].cells[4]
set_single_line(
    title_cell,
    TITLE,
    "任务书表格内容",
    size=Pt(12),
    align=CENTER,
    indent=False,
    bold=True,
)

# 主要任务及目标
fill_sections(
    t_task.rows[5].cells[0],
    [
        "本课题面向高校课程学习中“资料分散、检索困难、答疑不及时、学习反馈缺失”等问题，设计并实现一个面向教师、学生、管理员三类角色的智能学习辅助平台“智课学伴 EduMate”。"
        "平台前端采用 Vue 3 构建单页应用，后端采用 FastAPI 提供业务接口，并以已独立部署的“智元 EduMind”检索增强生成（RAG）服务作为智能问答引擎，"
        "通过 HTTP /v1 接口与 API Key 完成服务化对接，形成“业务平台 + 知识服务”的双服务架构，在不改动知识服务源码的前提下实现课程资料的智能检索与带引用问答。",
        "主要任务包括：",
        ("（1）完成需求分析、总体架构设计与数据库设计，建立用户、角色、权限、课程、章节、知识点、资料、知识库、问答记录、审计日志等核心数据模型；", False),
        ("（2）实现基于 JWT 的认证授权与 RBAC 权限体系，支持学生自助注册、三角色菜单与接口级权限隔离、令牌失效、禁用用户拦截与操作审计留痕；", False),
        ("（3）实现课程全流程管理：教师建课并维护章节与知识点、提交审核，管理员审核、规则化自动审核与批量审核，课程唯一邀请码的生成、轮换与停用，学生凭邀请码加入或由教师按用户名添加；", False),
        ("（4）实现课程资料与个人知识库资料的统一管理：多格式上传（PDF/DOCX/PPTX/图片）、批量上传、章节映射、在线预览、审核后自动索引到 RAG 分组、索引状态跟踪与失败重试、删除时同步清理向量；", False),
        ("（5）实现面向课程资料与个人知识库的范围化智能问答，支持课程、个人库、综合三种检索范围，完成 RAG 引用到平台资料的回映射，持久化问答记录并支持按范围、课程、知识库检索；", False),
        ("（6）实现基于选课关系的基础学习推荐与学生首页聚合，包括热门资料、同章节推荐、知识点相似推荐及推荐理由，并在 Redis 不可用时自动降级；", False),
        ("（7）完成单元测试、集成测试与真实 RAG 联调，使用 Docker Compose 实现 MySQL、Redis、API、Web 四容器一键部署，产出可运行、可演示的 MVP 版本。", False),
        "预期目标：形成阶段一 MVP（tag v0.1.0-phase1），打通“教师建课传资料—管理员审核—学生选课学习—智能问答带引用—学习推荐”的完整业务闭环，"
        "并通过单元测试、集成测试、真实 RAG 联调与 Docker Compose 容器化部署，产出可运行、可演示、可复现的智能学习辅助平台。",
    ],
    "任务书表格内容",
)

# 主要内容
fill_sections(
    t_task.rows[6].cells[0],
    [
        "1. 需求分析与总体设计：分析教师、学生、管理员三类角色的业务需求，梳理功能性与非功能性需求；确定“Vue 3 单页应用 + FastAPI 业务 API + 独立 RAG 知识服务 + MySQL/Redis”的双服务架构；完成数据库概念结构、逻辑结构设计与接口规范设计。",
        "2. 认证授权与权限治理：设计用户—角色—权限三级 RBAC 模型，实现 bcrypt 密码存储、JWT 签发校验、token_version 令牌失效与禁用用户拦截；实现权限依赖注入与接口级鉴权；实现用户管理、角色权限矩阵与审计日志（敏感字段递归脱敏），并实现禁止禁用自己、禁止禁用或降级最后一个管理员等安全约束。",
        "3. 课程与教学资源管理：设计课程—章节—知识点三级结构，实现课程创建、编辑、提交审核与 draft/pending/approved/rejected 审核状态机；实现课程邀请码的生成、轮换、启停与选课关系管理；实现课程资料与个人知识库资料的统一存储模型（以 scope 区分）、章节映射与在线预览。",
        "4. RAG 服务对接与知识索引：封装 RAG 客户端，实现 API Key 鉴权、超时控制、429 限流按 Retry-After 重试、5xx 重试与错误归一化；按“一门课程一个 RAG 分组、一个个人知识库一个 RAG 分组”的策略建立索引；使用 m<资料ID>__ 文件名前缀实现引用回映射；实现索引状态机（pending/indexing/indexed/failed）、失败重试与删除同步。",
        "5. 范围化智能问答：实现课程、个人知识库、综合三种问答范围，按范围组装并去重 RAG group_ids；校验选课关系与知识库归属；把 RAG 返回的来源解析为平台资料、章节、页码、相似度等结构化引用；实现问答记录持久化、历史检索与服务降级。",
        "6. 学习推荐与首页聚合：基于浏览与下载行为计算热度，以最近浏览资料为种子生成同章节与知识点相似推荐并给出中文理由；使用 Redis 缓存热门列表，缓存异常时降级为数据库查询；聚合已选课程、热门资料、推荐与个人资料形成学生首页。",
        "7. 测试、部署与验收：构建基于内存 SQLite 的隔离测试环境，编写单元测试与集成测试，覆盖正向、越权与失败路径；编写真实 RAG 集成测试；使用 Dockerfile 与 Nginx 完成前后端镜像构建与 Compose 编排；编写演示种子脚本、冒烟脚本与项目文档，完成阶段一验收。",
    ],
    "任务书表格内容",
)

# 基本要求
fill_sections(
    t_task.rows[7].cells[0],
    [
        "（1）架构与规范：采用前后端分离架构，后端遵循 API 层—服务层—数据访问层的分层设计，接口统一返回 {code, message, data} 结构，错误码与异常处理统一；前端遵循组件化与状态管理规范。",
        "（2）安全要求：密码使用 bcrypt 加盐哈希存储，禁止明文保存；所有业务接口必须做身份认证与权限校验，越权访问返回 403 或 404；密码、令牌、API Key 等敏感信息不得出现在日志、审计详情与接口响应中；RAG 服务密钥仅保存在本地环境变量，禁止提交到代码仓库。",
        "（3）数据要求：使用关系型数据库持久化业务数据，通过 Alembic 管理数据库版本；学生个人知识库与课程资料必须严格隔离，个人资料仅本人可见可写，教师与管理员不得访问。",
        "（4）质量要求：每个功能阶段必须补充单元测试或集成测试，提交前全量后端测试与前端测试、构建必须全部通过；核心服务覆盖率不低于 80%；不得伪造测试与部署结果。",
        "（5）集成要求：不得修改 RAG 服务源码，仅通过其公开的 /v1 HTTP 接口与 X-API-Key 完成对接；RAG 不可用时，非问答功能必须保持可用，问答需友好降级而非直接报错。",
        "（6）部署要求：提供 Docker Compose 一键启动能力，容器健康检查通过；提供演示账号、示例数据与冒烟脚本，保证第三方可复现运行。",
        "（7）文档要求：输出需求文档、项目流程文档、API 文档、RAG 对接契约文档与演示说明，保证设计与实现可追溯。",
    ],
    "任务书表格内容",
)

# 参考文献
REFS = [
    "[1] Vaswani A, Shazeer N, Parmar N, et al. Attention Is All You Need[C]//Advances in Neural Information Processing Systems 30 (NIPS 2017). 2017: 5998-6008.",
    "[2] Lewis P, Perez E, Piktus A, et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks[C]//Advances in Neural Information Processing Systems 33 (NeurIPS 2020). 2020: 9459-9474.",
    "[3] Gao Y, Xiong Y, Gao X, et al. Retrieval-Augmented Generation for Large Language Models: A Survey[J]. arXiv preprint arXiv:2312.10997, 2023.",
    "[4] Karpukhin V, Oğuz B, Min S, et al. Dense Passage Retrieval for Open-Domain Question Answering[C]//Proceedings of the 2020 Conference on Empirical Methods in Natural Language Processing (EMNLP). 2020: 6769-6781.",
    "[5] Robertson S, Zaragoza H. The Probabilistic Relevance Framework: BM25 and Beyond[J]. Foundations and Trends in Information Retrieval, 2009, 3(4): 333-389.",
    "[6] 李航. 统计学习方法（第2版）[M]. 北京: 清华大学出版社, 2019.",
    "[7] 宗成庆. 统计自然语言处理（第2版）[M]. 北京: 清华大学出版社, 2013.",
    "[8] 车万翔, 郭江, 崔一鸣. 自然语言处理：基于预训练模型的方法[M]. 北京: 电子工业出版社, 2021.",
    "[9] 刘知远, 孙茂松, 林衍凯, 等. 知识表示学习研究进展[J]. 计算机研究与发展, 2016, 53(2): 247-261.",
    "[10] 冯志伟. 自然语言处理简明教程[M]. 上海: 上海外语教育出版社, 2012.",
]
fill_sections(
    t_task.rows[8].cells[0],
    [[(r, False)] for r in REFS],
    "任务书表格内容",
    size=Pt(9),
    indent=False,
    align=LEFT,
    line=1.0,
)

# 进度安排
SCHEDULE = [
    (
        "需求分析与总体设计（P1.1）：完成文献调研与需求分析，确定双服务架构与数据库模型，搭建前后端工程骨架、设计系统与健康检查接口。",
        "2026.10.20—2026.10.21",
    ),
    (
        "认证、权限与管理员治理（P1.2—P1.3）：实现 JWT 认证、RBAC 权限体系、学生自助注册与三角色布局，完成用户管理、角色权限矩阵与审计日志。",
        "2026.10.21—2026.10.23",
    ),
    (
        "课程体系与选课（P1.4）：实现课程/章节/知识点管理与审核状态机、课程邀请码生成与轮换、学生凭码加入与教师添加学生。",
        "2026.10.23—2026.10.24",
    ),
    (
        "课程资料上传、审核与 RAG 索引（P1.5）：实现多格式与批量上传、章节映射、审核、后台索引与失败重试，完成真实 RAG 服务联调。",
        "2026.10.24—2026.10.25",
    ),
    (
        "个人知识库与范围问答（P1.6—P1.7）：实现学生个人知识库与个人资料直接索引，实现课程/个人库/综合三种范围问答、引用回映射与问答记录。",
        "2026.10.25—2026.10.26",
    ),
    (
        "学习推荐与学生首页（P1.8）：实现浏览行为统计、热门/同章节/相似推荐及理由、Redis 缓存降级与学生首页聚合。",
        "2026.10.26—2026.10.27",
    ),
    (
        "部署、演示数据与阶段验收（P1.9）：完成 Dockerfile、Nginx 与四容器 Compose 编排、演示种子、冒烟脚本与阶段一验收，发布 v0.1.0-phase1。",
        "2026.10.27—2026.10.28",
    ),
    (
        "体验优化与索引一致性（P1.9.1）：完成资料章节化浏览、问答引用折叠、已发布课程可编辑、自动与批量审核、资料在线预览及软删除同步 RAG 向量。",
        "2026.10.28—2026.10.28",
    ),
]
for idx, (task_text, dates) in enumerate(SCHEDULE):
    row = t_task.rows[10 + idx]
    set_single_line(row.cells[2], task_text, "任务书表格内容", align=LEFT, indent=False)
    set_single_line(
        row.cells[7], dates, "任务书表格内容", align=CENTER, indent=False, size=Pt(9)
    )

# ============================ 2. 开题报告 ============================
set_single_line(
    t_prop.rows[0].cells[2],
    TITLE,
    "封面论文题目",
    east="黑体",
    size=Pt(14),
    align=CENTER,
    indent=False,
)

fill_sections(
    t_prop.rows[5].cells[0],
    [
        "随着教育数字化的推进，高校课程教学过程积累了大量的讲义、课件、习题与参考文献，但这些资源普遍分散在网盘、课程群与个人电脑中，学生检索困难、教师重复答疑，学习过程也缺乏数据支撑。如何让课程资料“可检索、可问答、可推荐”，成为教育信息化研究与实践的共同关注点。",
        "在技术层面，以 Transformer[1] 为代表的预训练语言模型显著提升了自然语言理解与生成能力，使机器具备了对长文本进行归纳与解释的基础。但大语言模型存在知识滞后与“幻觉”问题，仅依赖参数化知识难以回答课程内部的专有内容。Lewis 等人[2] 提出检索增强生成（Retrieval-Augmented Generation, RAG）范式，将外部文档检索结果作为上下文注入生成过程，使回答可溯源、可更新，有效缓解了幻觉与知识时效性问题。Gao 等人[3] 在综述中进一步把 RAG 归纳为检索、增强、生成三个阶段，并指出分块策略、向量检索与重排序是影响效果的关键环节。在检索侧，Karpukhin 等人[4] 提出的稠密段落检索（DPR）以双塔编码实现语义级召回，相较 BM25[5] 等稀疏检索方法在开放域问答中表现更优，二者结合已成为工程实践中的常见方案。",
        "在应用层面，国外已有面向教学的智能助教与课程问答系统，多依托商用大模型与向量数据库构建，强调多轮对话与学习分析；国内高校与教育科技企业也相继推出智慧教学平台，但普遍存在两类问题：一是平台与知识库强耦合，课程资料更新后需重建索引，维护成本高；二是问答结果缺少与教材、章节的精确对应，教师难以核查答案依据。此外，多数系统侧重“问答”这一单一能力，缺乏课程组织、资料审核、学习推荐与学情反馈的完整闭环。",
        "综上，将 RAG 知识服务与课程业务系统解耦，构建“业务平台 + 知识服务”的双服务架构，在保证课程资料可管可控的前提下提供带引用的智能问答，并结合选课关系与学习行为实现有限范围的个性化推荐，具有明确的立题依据与应用价值。",
    ],
    "开题报告表格内容",
)

fill_sections(
    t_prop.rows[6].cells[0],
    [
        ("（1）双服务架构与接口契约研究。", True),
        "研究业务平台与 RAG 知识服务的职责边界，设计基于 HTTP /v1 接口与 API Key 的对接方式，定义分组创建、文档上传、问答、删除等接口的适配语义与失败处理策略，保证在不修改知识服务源码的前提下稳定集成。",
        ("（2）认证授权与权限模型研究。", True),
        "研究基于 JWT 与 RBAC 的三角色权限体系，解决令牌失效、越权访问、敏感操作审计与管理员自我保护等问题，使权限控制既覆盖页面路由也覆盖接口调用。",
        ("（3）课程资源组织与索引策略研究。", True),
        "研究“课程—章节—知识点”三级内容结构与“课程分组/个人知识库分组”的索引映射关系，设计资料与 RAG 文档的双向标识方案，实现问答引用的精确回映射。",
        ("（4）范围化问答与引用生成研究。", True),
        "研究课程、个人知识库与综合检索三种范围的组合检索策略，以及问答结果的结构化管理、记录留存与故障降级机制。",
        ("（5）学习推荐方法研究。", True),
        "研究基于热度、章节邻近与知识点共现的推荐规则及理由生成方法，并研究缓存降级策略对系统可用性的影响。",
        ("（6）工程可测性与可部署性研究。", True),
        "研究隔离测试环境构建、真实外部服务集成测试、容器化部署与一键启动方案，保证系统可复现、可验收。",
    ],
    "开题报告表格内容",
)

fill_sections(
    t_prop.rows[7].cells[0],
    [
        "（1）总体架构。系统采用“前端单页应用 + 业务 API + 知识服务”的双服务架构。前端使用 Vue 3 + Vite + Element Plus，按角色划分路由与布局，使用 Pinia 管理认证状态、Axios 统一处理请求与 401 登出；后端使用 FastAPI + SQLAlchemy 2.0（异步）+ MySQL 8 + Redis 7，按 API 层、服务层、数据访问层分层，统一响应结构与异常出口；知识服务复用已部署的“智元 EduMind”RAG 服务，仅通过 /v1 接口与 API Key 调用。",
        "（2）数据设计。以用户、角色、权限构成权限域；以课程、章节、知识点、选课关系构成教学域；以资料（以 scope 区分课程资料与个人资料）、知识库构成资源域；以问答记录、浏览记录、审计日志构成行为与治理域。资料表保存 RAG 分组标识与向量文档标识，并通过 m<资料ID>__ 文件名前缀建立与 RAG 文档的双向映射，使引用可回溯到具体资料与章节。",
        "（3）索引设计。一门课程对应一个 RAG 分组，一个个人知识库对应一个 RAG 分组，首次索引时懒创建并持久化分组标识；课程资料须经管理员审核或命中自动审核规则后才进入索引，个人资料上传即索引。这样既保证课程内容可控，又避免个人学习资料被纳入管理流程。",
        "（4）问答设计。先做范围解析与权限校验，再组装并去重 group_ids 调用 RAG 问答接口，最后把返回来源按文件名前缀回映射为平台资料、章节、页码与相似度，形成结构化引用。RAG 超时、限流或不可用时，记录为降级状态并返回友好提示，保证前端仍可正常使用。",
        "（5）推荐设计。以学生已选课程为候选边界，按“浏览量 + 2×下载量”计算热度；以最近浏览资料为种子，分别生成同章节推荐与知识点相似推荐，并生成中文推荐理由；热门列表使用 Redis 缓存 60 秒，缓存异常时自动回退数据库查询。",
        "（6）质量与部署。测试使用内存 SQLite 与依赖注入替换实现隔离，覆盖正向、越权与失败路径；对外部 RAG 采用假客户端与真实集成测试双轨验证；部署使用 Docker Compose 编排 MySQL、Redis、API、Web 四个容器，API 启动时自动执行数据库迁移，并提供冒烟脚本一键验收。",
    ],
    "开题报告表格内容",
)

fill_sections(
    t_prop.rows[8].cells[0],
    [
        "第一阶段（2026.10.20—2026.10.28，共 9 天）按小阶段迭代推进，每个小阶段完成后补充单元测试、运行验证并提交代码：",
        "（1）2026.10.20—10.21：完成需求分析、双服务架构与数据库设计，搭建前后端工程骨架、设计系统与健康检查接口（P1.1）。",
        "（2）2026.10.21—10.23：实现 JWT 认证、RBAC 权限体系、学生自助注册、三角色布局，以及用户管理、角色权限矩阵与审计日志（P1.2—P1.3）。",
        "（3）2026.10.23—10.24：实现课程/章节/知识点管理、审核状态机、邀请码生成与轮换、学生凭码加入与教师添加学生（P1.4）。",
        "（4）2026.10.24—10.25：实现课程资料多格式与批量上传、章节映射、审核、后台索引与失败重试，完成真实 RAG 服务联调（P1.5）。",
        "（5）2026.10.25—10.26：实现学生个人知识库与个人资料直接索引，实现课程/个人库/综合三种范围问答、引用回映射与问答记录（P1.6—P1.7）。",
        "（6）2026.10.26—10.27：实现浏览行为统计、热门/同章节/知识点相似推荐及理由、Redis 缓存降级与学生首页聚合（P1.8）。",
        "（7）2026.10.27—10.28：完成 Dockerfile、Nginx 与四容器 Compose 编排、演示种子、冒烟脚本与阶段一验收，发布 v0.1.0-phase1（P1.9）。",
        "（8）2026.10.28：完成资料章节化浏览、引用折叠、已发布课程可编辑、自动与批量审核、资料在线预览及软删除同步 RAG 向量等体验优化（P1.9.1）。",
    ],
    "开题报告表格内容",
)

# ============================ 3. 中期小结 ============================
MID_EAST = "仿宋_GB2312"
set_single_line(
    t_mid.rows[0].cells[3],
    TITLE,
    "Normal",
    east=MID_EAST,
    size=Pt(14),
    align=CENTER,
    indent=False,
    bold=True,
)

fill_sections(
    t_mid.rows[2].cells[1],
    [
        "截至中期检查，已完成综合实训第一阶段（MVP）的全部计划任务，代码与文档已提交至 GitHub，并发布 v0.1.0-phase1。",
        "1. 工程与架构：完成需求分析、双服务架构设计与数据库设计；搭建 FastAPI + SQLAlchemy 2.0 异步后端与 Vue 3 + Vite + Element Plus 前端工程，统一响应结构、错误码、请求 ID 日志与健康检查；使用 Alembic 管理 8 个业务迁移。",
        "2. 认证与治理：实现 bcrypt 密码存储、JWT 认证、token_version 令牌失效与禁用用户拦截；实现三角色 RBAC 与接口级鉴权；完成学生自助注册；完成用户管理、角色权限矩阵与审计日志（敏感字段递归脱敏），并实现禁止禁用自己与最后一个管理员等约束。",
        "3. 课程与选课：实现课程、章节、知识点三级管理与审核状态机；实现课程唯一邀请码的生成、轮换与启停；实现学生凭邀请码加入与教师按用户名添加/移除学生，并对课程资源做选课校验。",
        "4. 资料与索引：实现课程资料与个人知识库资料的统一模型、单文件与批量（单批不超过 10 个）上传、章节映射、在线预览；实现管理员审核、规则化自动审核与批量审核；实现 RAG 分组懒创建、后台索引、状态跟踪与失败重试，并在删除时同步清理向量。",
        "5. 智能问答：实现课程、个人知识库、综合三种范围的问答，完成选课与归属校验、group_ids 合并去重、引用回映射（资料、章节、页码、相似度）与问答记录持久化及筛选查询；RAG 故障时降级为友好提示并标记 degraded。",
        "6. 推荐与首页：实现浏览/下载计数、热门/同章节/知识点相似推荐及中文理由、Redis 热门缓存与降级，以及学生首页聚合（已选课程、热门资料、推荐、个人资料、近 7 天问答数）。",
        "7. 质量与部署：构建隔离测试环境，后端单元与集成测试 107 项通过、1 项真实 RAG 测试默认跳过（显式开启后通过），前端 20 个测试文件共 36 项测试通过，前端构建成功；完成 Dockerfile、Nginx 与四容器 Compose 编排、演示种子（5 个账号、3 门课程、8 份资料）、冒烟脚本（22 项检查）与项目文档。",
    ],
    "Normal",
    keep=0,
    east=MID_EAST,
    align=JUSTIFY,
)

set_single_line(
    t_mid.rows[3].cells[5],
    "符合。第一阶段计划内容已全部完成并通过测试与部署验收，另增补了自动审核、批量审核、资料在线预览与软删除同步 RAG 等增强功能。",
    "Normal",
    east=MID_EAST,
    align=LEFT,
    indent=False,
)
t_mid.rows[3]._tr.get_or_add_trPr()
for row in (t_mid.rows[3], t_mid.rows[5]):
    tr_pr = row._tr.get_or_add_trPr()
    height = tr_pr.find(qn("w:trHeight"))
    if height is not None:
        height.set(qn("w:hRule"), "atLeast")

fill_sections(
    t_mid.rows[4].cells[1],
    [
        "阶段一的业务功能已全部实现，尚需完成以下收尾与完善工作：",
        "1. 部署生效：P1.9.1 软删除同步 RAG 的代码尚未重建进 Docker 镜像，需重新构建镜像并复验四容器编排、冒烟脚本与降级表现。",
        "2. 功能完善：顶栏消息通知中心（课程审核、资料审核、加入课程、索引失败等提醒），课程删除与归档，学生主动退课，个人资料批量上传。",
        "3. 教学闭环补强：课程修订后的重新审核流程、审核超时提醒，资料替换与版本管理。",
        "4. 质量与文档：补充核心服务覆盖率报告，扩充真实 RAG 回归用例，完善 API 文档与演示手册。",
        "5. 成果整理：完成系统说明书、测试报告与答辩材料的撰写。",
    ],
    "Normal",
    keep=0,
    east=MID_EAST,
    align=JUSTIFY,
)

set_single_line(
    t_mid.rows[5].cells[4],
    "能。阶段一功能已全部实现并通过测试与部署验收，剩余为部署生效与完善性工作，工作量可控，可按计划完成。",
    "Normal",
    east=MID_EAST,
    align=LEFT,
    indent=False,
)

fill_sections(
    t_mid.rows[6].cells[2],
    [
        "1. RAG 服务的实际接口与规划文档不一致：规划为 /rag/* 且返回 {code, message, data}，实际为 /v1/* 并需要 X-API-Key，返回裸结构，且不提供课程、章节等业务元数据。",
        "2. 早期软删除只影响业务可见性，向量仍保留在 RAG 中，已删除的资料仍可能被检索并出现在问答引用里。",
        "3. 部署环境问题：MySQL 8 默认使用 caching_sha2_password 认证，缺少 cryptography 依赖导致后端启动后数据库连接失败、前端登录报 502；Docker 构建时外网 PyPI 访问不稳定，镜像构建超时。",
        "4. 已发布课程结构最初被锁定，教师无法在开课后补充章节与资料映射，影响教学迭代。",
        "5. 课程与资料审核依赖管理员人工在线，存在审核延迟；资料未映射章节时学生难以按章节组织学习。",
    ],
    "Normal",
    keep=0,
    east=MID_EAST,
    align=JUSTIFY,
)

fill_sections(
    t_mid.rows[7].cells[2],
    [
        "1. 以实际接口为准建立适配层：封装 RAG 客户端，统一处理鉴权、超时、429 限流重试与错误归一化，并用 m<资料ID>__ 文件名前缀实现引用回映射；不修改 RAG 源码，契约单独成文并随代码维护。",
        "2. 接入 RAG 新增的删除接口：删除前先删向量，404 视为已删除终态，索引中返回 409，RAG 失败返回 502 且不改动本地状态，保证业务数据与向量索引一致。",
        "3. 补齐 cryptography 依赖并在 README 记录故障排查步骤；Docker 构建支持 PIP_INDEX_URL 构建参数，本地使用国内镜像加速，避免构建超时。",
        "4. 放开已发布课程的结构编辑，改为“修改即时生效”，并新增资料章节映射接口与前端入口，使教师可持续维护课程内容。",
        "5. 引入规则化自动审核（课程需简介完整、章节与知识点齐全；资料需已关联章节且为 PDF/DOCX/PPTX）与批量审核，人工仅做兜底；同时开放审核策略查询接口，在前端明示规则，缩短审核等待时间。",
    ],
    "Normal",
    keep=0,
    east=MID_EAST,
    align=JUSTIFY,
)

OUT_DIR.mkdir(parents=True, exist_ok=True)
doc.save(str(OUT))
print("saved:", OUT.resolve())
