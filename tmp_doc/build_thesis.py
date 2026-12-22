"""按《综合实训论文模板》生成智课学伴 EduMate 论文初稿。

模板结构：封面 / 中文摘要 / 英文摘要 / 目录 / 正文 / 参考文献与附录 / 致谢（共 6 节）。
策略：直接在模板上替换内容，保留分节、页眉、样式与页面设置。
"""

from pathlib import Path

import docx
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = Path(r"C:\Users\Lkk\Desktop\综合实训论文模板.docx")
OUT = ROOT / "output" / "综合实训论文（初稿）.docx"
FIG = ROOT / "output" / "figs"

TITLE_CN_1 = "基于检索增强生成的高校课程智能学习辅助平台"
TITLE_CN_2 = "（智课学伴 EduMate）的设计与实现"
TITLE_EN = (
    "DESIGN AND IMPLEMENTATION OF A COLLEGE COURSE INTELLIGENT LEARNING "
    "ASSISTANT PLATFORM BASED ON RETRIEVAL-AUGMENTED GENERATION"
)

CN_FONT = "宋体"
EN_FONT = "Times New Roman"
HEI = "黑体"
KAI = "楷体"

doc = docx.Document(str(TEMPLATE))
body = doc.element.body
paras = doc.paragraphs


AFTER_TABLE = {"value": False}


# ---------------------------------------------------------------- 基础工具
def style_run(run, size=12, bold=False, east=CN_FONT, latin=EN_FONT, underline=False, italic=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.underline = underline
    run.font.italic = italic
    run.font.name = latin
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), latin)
    rFonts.set(qn("w:hAnsi"), latin)
    rFonts.set(qn("w:eastAsia"), east)


def clear_paragraph(p):
    for r in list(p.runs):
        r._element.getparent().remove(r._element)


def set_text(p, text, **kwargs):
    clear_paragraph(p)
    run = p.add_run(text)
    style_run(run, **kwargs)
    return run


def insert_after(anchor_p, text=None, style="Normal", indent=True, size=12, bold=False,
                 east=CN_FONT, latin=EN_FONT, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
                 line=1.25, before=0, after=0, page_break=False, keep_with_next=False):
    """在 anchor_p 之后插入一段，返回新段落。"""
    p = doc.add_paragraph(style=style)
    anchor_p._p.addnext(p._p)
    pf = p.paragraph_format
    pf.first_line_indent = Pt(24) if indent and style == "Normal" else None
    pf.line_spacing = line
    if before is not None:
        pf.space_before = Pt(before)
    if after is not None:
        pf.space_after = Pt(after)
    pf.alignment = align
    pf.widow_control = True
    if page_break:
        pf.page_break_before = True
    if keep_with_next:
        pf.keep_with_next = True
    if text:
        run = p.add_run(text)
        style_run(run, size=size, bold=bold, east=east, latin=latin)
    return p


def insert_before(anchor_el, text=None, style="Normal", indent=True, size=12, bold=False,
                  east=CN_FONT, latin=EN_FONT, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
                  line=1.25, before=0, after=0, page_break=False, keep_with_next=False):
    if AFTER_TABLE["value"]:
        AFTER_TABLE["value"] = False
        if before is None:
            before = 8
    p = doc.add_paragraph(style=style)
    anchor_el.addprevious(p._p)
    pf = p.paragraph_format
    pf.first_line_indent = Pt(24) if indent and style == "Normal" else None
    pf.line_spacing = line
    if before is not None:
        pf.space_before = Pt(before)
    if after is not None:
        pf.space_after = Pt(after)
    pf.alignment = align
    pf.widow_control = True
    if page_break:
        pf.page_break_before = True
    if keep_with_next:
        pf.keep_with_next = True
    if text:
        run = p.add_run(text)
        style_run(run, size=size, bold=bold, east=east, latin=latin)
    return p


def shade(cell, color="F2F4F8"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def insert_table(anchor_el, header, rows, widths, caption_cn, caption_en):
    # 表题（表上方）
    cap = insert_before(anchor_el, None, style="Normal", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER,
                        line=1.0, before=6, after=2, keep_with_next=True)
    r = cap.add_run(caption_cn)
    style_run(r, size=10.5, bold=True)
    cap_en = insert_before(anchor_el, None, style="Normal", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER,
                           line=1.0, before=0, after=4, keep_with_next=True)
    r = cap_en.add_run(caption_en)
    style_run(r, size=10.5)

    table = doc.add_table(rows=len(rows) + 1, cols=len(header))
    table.style = doc.styles["Table Grid"]
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    anchor_el.addprevious(table._tbl)

    for ci, w in enumerate(widths):
        for row in table.rows:
            row.cells[ci].width = Cm(w)

    def fill(cell, text, bold=False):
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf = p.paragraph_format
        pf.first_line_indent = None
        pf.line_spacing = 1.15
        pf.space_before = Pt(2)
        pf.space_after = Pt(2)
        run = p.add_run(text)
        style_run(run, size=10.5, bold=bold)
        cell.vertical_alignment = 1

    for row in table.rows:
        trPr = row._tr.get_or_add_trPr()
        cant = OxmlElement("w:cantSplit")
        trPr.append(cant)
    head_trPr = table.rows[0]._tr.get_or_add_trPr()
    head_trPr.append(OxmlElement("w:tblHeader"))

    for ci, h in enumerate(header):
        fill(table.rows[0].cells[ci], h, bold=True)
        shade(table.rows[0].cells[ci])
    for ri, row in enumerate(rows, start=1):
        for ci, val in enumerate(row):
            fill(table.rows[ri].cells[ci], val)

    AFTER_TABLE["value"] = True


def insert_figure(anchor_el, path, caption_cn, caption_en, width_cm=14.2):
    holder = insert_before(anchor_el, None, style="Normal", indent=False,
                           align=WD_ALIGN_PARAGRAPH.CENTER, line=1.0, before=6, after=2,
                           keep_with_next=True)
    holder.add_run().add_picture(str(path), width=Cm(width_cm))
    cap = insert_before(anchor_el, None, style="Normal", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER,
                        line=1.0, before=0, after=0, keep_with_next=True)
    r = cap.add_run(caption_cn)
    style_run(r, size=10.5, east=KAI)
    cap_en = insert_before(anchor_el, None, style="Normal", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER,
                           line=1.0, before=0, after=6)
    r = cap_en.add_run(caption_en)
    style_run(r, size=10.5)


# ---------------------------------------------------------------- 封面
cover_title_1 = paras[9]
clear_paragraph(cover_title_1)
r1 = cover_title_1.add_run("题  目   ")
style_run(r1, size=16, bold=True, east=HEI)
r2 = cover_title_1.add_run(TITLE_CN_1)
style_run(r2, size=16, east=HEI, underline=True)

cover_title_2 = paras[10]
clear_paragraph(cover_title_2)
r3 = cover_title_2.add_run(TITLE_CN_2)
style_run(r3, size=16, east=HEI, underline=True)

# ---------------------------------------------------------------- 中文摘要
paras[22]  # 题目行 1
set_text(paras[22], TITLE_CN_1, size=16, bold=False, east=HEI)
set_text(paras[23], TITLE_CN_2, size=16, bold=False, east=HEI)

note_cn = paras[25]
assert note_cn.text.strip().startswith("(三号"), note_cn.text
note_cn._p.getparent().remove(note_cn._p)

ABSTRACT_CN = [
    "随着高校课程资源数字化程度不断提高，教师上传的课件、讲义与参考材料数量迅速增长，学生在课后自学中普遍面临资料分散、"
    "检索依赖关键词、疑问难以及时得到解答等问题。以通用大语言模型直接作答虽能缓解答疑压力，但其回答缺乏课程依据，"
    "容易出现事实性错误，且无法给出可核查的来源，难以满足课程教学对准确性的要求。检索增强生成（Retrieval-Augmented "
    "Generation，RAG）通过在生成前检索外部知识并注入上下文，使模型回答建立在给定资料之上，为上述问题提供了可行的技术路径。",
    "本文以高校课程学习为应用场景，设计并实现了一个基于检索增强生成的课程智能学习辅助平台（智课学伴 EduMate）。"
    "平台采用业务服务与检索服务分离的双服务架构：业务服务基于 FastAPI 构建异步接口，负责认证授权、课程与选课、"
    "资料管理与审核、个人知识库、问答编排与学习推荐；检索服务沿用已有的 RAG 服务，仅通过 /v1 系列 HTTP 接口以 API Key "
    "方式调用，不修改其源码。系统建立了“教师建课—管理员审核—学生选课学习—范围化问答—学习推荐”的完整业务闭环，"
    "实现了课程、章节、知识点三级结构管理与邀请码选课；课程资料经上传、章节关联、审核后进入后台索引，"
    "并以“m{资料编号}__原文件名”的命名规则与向量文档一一对应；学生可在课程资料、个人知识库或两者合并的范围内提问，"
    "系统依据文件名前缀将检索片段回映射为具体资料、章节与页码，形成可核查的引用；个人知识库按所有者隔离，"
    "与课程资料在数据层面严格区分。",
    "系统同时实现了 JWT 认证与基于角色的权限控制、关键操作审计与敏感字段脱敏、课程与资料的自动审核及批量审核、"
    "索引失败重试与删除时的向量同步清理、基于浏览与下载行为的课程内推荐，并使用 Docker Compose 完成四个服务的容器化部署。"
    "测试结果表明，后端 107 项单元与集成测试、前端 36 项组件测试全部通过，部署冒烟测试 22 项全部通过；"
    "在检索服务停止的情况下，除问答外的功能均正常可用，问答接口按降级策略返回友好提示，验证了系统的可用性与容错能力。"
    "本平台将课程资源、检索增强问答与学习推荐整合于统一的教学流程之中，可为高校课程教学提供可追溯、可治理的智能学习支持。",
]

set_text(paras[26], ABSTRACT_CN[0], size=12)
anchor = paras[26]
for text in ABSTRACT_CN[1:]:
    anchor = insert_after(anchor, text, size=12)

kw = paras[27]
clear_paragraph(kw)
r = kw.add_run("关键词：")
style_run(r, size=14, bold=True, east=HEI)
r = kw.add_run("检索增强生成；智能学习平台；FastAPI；Vue 3；容器化部署")
style_run(r, size=12, east=CN_FONT)

# ---------------------------------------------------------------- 英文摘要
set_text(paras[29], TITLE_EN, size=16, bold=True, latin=EN_FONT, east=EN_FONT)

ABSTRACT_EN = [
    "Course resources grow rapidly in universities, yet students still face scattered materials, keyword-only retrieval and "
    "delayed answers. General-purpose large language models relieve the answering workload, but their replies are not "
    "grounded in course materials and lack verifiable sources. Retrieval-Augmented Generation (RAG) grounds answers in given "
    "documents by retrieving external knowledge before generation.",
    "This thesis designs and implements EduMate, a course-oriented intelligent learning assistant platform based on RAG. A "
    "FastAPI business service handles authentication and permissions, course and enrollment management, material upload and "
    "review, personal knowledge bases, question answering orchestration and recommendation, while the retrieval service "
    "reuses an existing RAG service invoked only through /v1 HTTP interfaces with an API key. The two form a closed loop of "
    "course construction, review, enrollment and scoped answering. Materials are uploaded, linked to chapters, reviewed and "
    "indexed in background tasks, and the rule \"m{material_id}__{original_name}\" maps each record to its vector document. "
    "Students may ask within course materials, personal knowledge bases or both, and fragments are traced back to "
    "materials, chapters and pages as citations.",
    "The system also implements JWT authentication with permission codes, auditing with field redaction, index retry, vector "
    "cleanup on soft deletion, view-based recommendation and containerized deployment. Tests show that 107 backend and 36 "
    "frontend tests pass and 22 smoke checks succeed after deployment; when the retrieval service stops, every function "
    "except question answering still works, which verifies fault tolerance.",
]
set_text(paras[31], ABSTRACT_EN[0], size=12, latin=EN_FONT, east=EN_FONT)
anchor = paras[31]
for text in ABSTRACT_EN[1:]:
    anchor = insert_after(anchor, text, size=12, latin=EN_FONT, east=EN_FONT)

# 英文题目、ABSTRACT 标题与关键词三处间距沿用模板双倍值（46.8/31.2/31.2pt），
# 会把摘要挤到第二页只剩两行，这里与中文摘要页统一为 15.6pt
GAP = Pt(15.6)
paras[29].paragraph_format.space_after = GAP
paras[30].paragraph_format.space_after = GAP
paras[33].paragraph_format.space_before = Pt(10)

kw_en = paras[32]
clear_paragraph(kw_en)
r = kw_en.add_run("KEY WORDS: ")
style_run(r, size=14, bold=True, latin=EN_FONT, east=EN_FONT)
r = kw_en.add_run("retrieval-augmented generation, intelligent learning platform, FastAPI, Vue 3, containerized deployment")
style_run(r, size=12, latin=EN_FONT, east=EN_FONT)

# ---------------------------------------------------------------- 目录
note_toc = paras[35]
assert note_toc.text.strip().startswith("(三号"), note_toc.text
toc_anchor = paras[49]._p  # 目录节的节尾段落
for p in paras[36:49]:
    p._p.getparent().remove(p._p)
note_toc._p.getparent().remove(note_toc._p)

TOC = [
    (1, "前言", 1),
    (1, "1绪论", 2),
    (2, "1.1研究背景与意义", 2),
    (2, "1.2国内外研究现状", 2),
    (3, "1.2.1检索增强生成技术研究现状", 3),
    (3, "1.2.2智能学习平台研究与应用现状", 3),
    (3, "1.2.3现有平台存在的主要问题", 3),
    (2, "1.3本文主要研究内容", 4),
    (2, "1.4论文组织结构", 4),
    (1, "2相关技术基础", 5),
    (2, "2.1后端开发技术", 5),
    (3, "2.1.1FastAPI 与异步 Web 服务", 5),
    (3, "2.1.2SQLAlchemy 与数据持久化", 5),
    (2, "2.2前端开发技术", 6),
    (2, "2.3检索增强生成技术", 6),
    (3, "2.3.1文本切分与向量检索", 6),
    (3, "2.3.2检索增强生成流程", 7),
    (2, "2.4容器化部署技术", 7),
    (1, "3系统需求分析", 8),
    (2, "3.1可行性分析", 8),
    (2, "3.2角色与业务流程分析", 8),
    (2, "3.3功能需求分析", 9),
    (3, "3.3.1学生端功能需求", 9),
    (3, "3.3.2教师端功能需求", 9),
    (3, "3.3.3管理员端功能需求", 10),
    (2, "3.4非功能需求分析", 10),
    (1, "4系统设计", 11),
    (2, "4.1总体架构设计", 11),
    (2, "4.2功能模块设计", 12),
    (2, "4.3数据库设计", 12),
    (3, "4.3.1概念结构设计", 12),
    (3, "4.3.2逻辑结构设计", 13),
    (2, "4.4关键机制设计", 14),
    (3, "4.4.1认证与权限控制设计", 14),
    (3, "4.4.2课程审核与邀请码选课设计", 14),
    (3, "4.4.3资料索引与状态机设计", 15),
    (3, "4.4.4范围化问答与引用回映射设计", 16),
    (3, "4.4.5学习推荐设计", 16),
    (1, "5系统实现", 17),
    (2, "5.1开发与运行环境", 17),
    (2, "5.2认证与权限模块实现", 17),
    (2, "5.3课程与选课模块实现", 18),
    (2, "5.4资料管理与索引模块实现", 19),
    (2, "5.5智能问答模块实现", 19),
    (2, "5.6学习推荐模块实现", 20),
    (2, "5.7系统部署实现", 21),
    (1, "6系统测试", 22),
    (2, "6.1测试环境与测试方法", 22),
    (2, "6.2功能测试", 22),
    (2, "6.3接口与集成测试", 23),
    (2, "6.4异常与降级测试", 23),
    (2, "6.5测试结果分析", 24),
    (1, "7结论（总结）", 25),
    (1, "参考文献", 26),
    (1, "附录", 27),
    (1, "致谢", 28),
]


def add_field_run(p, instr, kind):
    r = OxmlElement("w:r")
    if kind == "begin":
        fc = OxmlElement("w:fldChar")
        fc.set(qn("w:fldCharType"), "begin")
    elif kind == "separate":
        fc = OxmlElement("w:fldChar")
        fc.set(qn("w:fldCharType"), "separate")
    elif kind == "end":
        fc = OxmlElement("w:fldChar")
        fc.set(qn("w:fldCharType"), "end")
    else:
        fc = OxmlElement("w:instrText")
        fc.set(qn("xml:space"), "preserve")
        fc.text = instr
    r.append(fc)
    p._p.append(r)
    return r


toc_paras = []
for idx, (level, text, page) in enumerate(TOC):
    p = insert_before(toc_anchor, None, style=f"toc {level}", indent=False,
                      align=WD_ALIGN_PARAGRAPH.LEFT, line=1.25, before=0, after=0)
    p.paragraph_format.tab_stops.add_tab_stop(Cm(16.2), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    run = p.add_run(f"{text}\t{page}")
    style_run(run, size=12 if level > 1 else 12, bold=level == 1, east=CN_FONT)
    toc_paras.append(p)

# 目录域：begin + instr + separate 放在首段开头，end 放在末段末尾
first = toc_paras[0]._p
begin = OxmlElement("w:r")
begin.append(OxmlElement("w:fldChar"))
begin[-1].set(qn("w:fldCharType"), "begin")
instr_r = OxmlElement("w:r")
instr = OxmlElement("w:instrText")
instr.set(qn("xml:space"), "preserve")
instr.text = ' TOC \\o "1-3" \\h \\z \\u '
instr_r.append(instr)
sep = OxmlElement("w:r")
sep.append(OxmlElement("w:fldChar"))
sep[-1].set(qn("w:fldCharType"), "separate")
# 移除之前误插入的 instr/separate
for r in list(first.findall(qn("w:r"))):
    if r.find(qn("w:fldChar")) is not None or r.find(qn("w:instrText")) is not None:
        first.remove(r)
pPr = first.find(qn("w:pPr"))
base = 1 if pPr is not None else 0
first.insert(base, begin)
first.insert(base + 1, instr_r)
first.insert(base + 2, sep)

for level, indent_cm in ((1, 0.0), (2, 0.74), (3, 1.48)):
    st = doc.styles[f"toc {level}"]
    st.font.size = Pt(12)
    st.font.bold = level == 1
    pf = st.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing = 1.25
    pf.first_line_indent = Cm(indent_cm) if indent_cm else None

last = toc_paras[-1]._p
end_r = OxmlElement("w:r")
end_fc = OxmlElement("w:fldChar")
end_fc.set(qn("w:fldCharType"), "end")
end_r.append(end_fc)
last.append(end_r)

# ---------------------------------------------------------------- 正文
body_anchor = paras[81]._p  # 正文节尾（含 sectPr）
start = paras[50]._p
children = list(body)
i_start = children.index(start)
i_end = children.index(body_anchor)
for el in children[i_start:i_end]:
    body.remove(el)

# 前言
insert_before(body_anchor, "前言", style="Heading 1", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER,
              line=1.25, before=0, after=12)
insert_before(body_anchor,
              "随着教育数字化转型的持续推进，高校课程教学已从单一的课堂讲授扩展到线上资源、课后练习与自主学习的组合形态。"
              "教师在教学过程中积累了大量的课件、讲义、实验指导书与参考文献，这些材料通常以 Word、PDF 或演示文稿的形式"
              "分散存放在课程群、网盘与教学平台中。学生在课后复习时，往往需要在多个位置反复查找，遇到概念不清或前后文不一致"
              "的内容也难以快速定位到原始出处。与此同时，教师需要重复回答大量相似的提问，答疑工作占据了相当的课后时间。",
              size=12)
insert_before(body_anchor,
              "以大语言模型为代表的生成式人工智能在自然语言理解与生成方面表现出较强的能力，若直接用于课程答疑，"
              "可以显著降低响应时间。但通用模型的知识来源于训练语料，既无法覆盖某门课程的具体讲义，也无法保证与教师给定的"
              "口径一致，回答中容易出现看似合理却与课程内容不符的表述，且不提供可追溯的依据。检索增强生成（Retrieval-Augmented "
              "Generation，RAG）通过在生成之前从外部知识库检索相关片段并注入上下文，使模型的回答受到给定资料的约束，"
              "同时把引用来源一并返回，为答案提供了核查路径[1-2]。",
              size=12)
insert_before(body_anchor,
              "本文即围绕这一思路，将课程资料的组织、审核、索引与检索问答纳入同一条业务流程，设计并实现面向高校课程学习的"
              "智能辅助平台。平台不重新训练模型，而是在业务系统中承担“资料治理”和“问答编排”的职责，"
              "把检索与生成交给已有的检索增强服务完成，从而在有限的开发周期内获得可用的智能答疑能力。",
              size=12)

# 第 1 章
insert_before(body_anchor, "1绪论", style="Heading 1", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER,
              line=1.25, before=0, after=12, page_break=True)
insert_before(body_anchor, "1.1研究背景与意义", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "近年来，教育部持续推进教育信息化与一流课程建设，线上线下混合式教学成为高校课程的常见形态。课程资源的形式"
              "由纸质教材扩展到演示文稿、微课视频、代码示例与在线文档，资源数量与更新频率均明显提高。资源丰富的同时，"
              "新的问题随之出现：一是资源组织方式仍以文件为单位，缺少与章节、知识点的显式关联，学生很难判断某份材料对应"
              "哪一部分内容；二是平台检索多为文件名或标题的关键词匹配，学生描述不清概念时便无法命中；三是答疑依赖教师或助教"
              "在线，反馈存在明显延迟，学生在自学时段获得的帮助有限。",
              size=12)
insert_before(body_anchor,
              "生成式人工智能的出现改变了答疑的技术条件。以 Transformer[1] 为骨架的预训练语言模型在阅读理解、摘要与问答"
              "任务上表现良好，能够在秒级时间内给出成段回答。但直接使用通用模型存在两个难以回避的缺陷：其一是事实性错误，"
              "模型可能编造课程中并不存在的定义、公式或结论；其二是不可追溯，学生无法判断答案来自哪一份材料，教师也无法核查"
              "回答是否符合教学要求。Lewis 等[2] 提出的检索增强生成把参数化记忆与非参数化检索结合，先检索再生成，"
              "在知识密集型任务上同时改善了准确性与可解释性，这为课程场景下的智能答疑提供了直接的技术依据。",
              size=12)
insert_before(body_anchor,
              "从教学实践看，本课题的意义体现在三个方面。对教师而言，课程资料经过审核与索引后可以持续为学生提供答疑服务，"
              "重复性提问被系统吸收，教师可以把精力集中在教学设计上；对学生而言，问答结果带有资料、章节与页码引用，"
              "既可以直接核对原文，也便于形成以问题为线索的复习路径；对教学管理而言，课程、资料、问答与浏览行为都被结构化"
              "记录，为后续的学情分析与教学改进提供了数据基础。",
              size=12)

insert_before(body_anchor, "1.2国内外研究现状", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor, "1.2.1检索增强生成技术研究现状", style="Heading 3", indent=False, line=1.25)
insert_before(body_anchor,
              "检索增强生成的技术路线可以概括为“检索器 + 生成器”。检索侧早期以 BM25[5] 等稀疏检索为主，"
              "依靠词项匹配与统计权重计算相关性，实现简单、可解释性强，但对同义改写与语义相近的表述不敏感。"
              "Karpukhin 等[4] 提出的稠密段落检索（DPR）使用双塔编码器把问题与段落映射到同一向量空间，"
              "通过内积近似计算语义相似度，在开放域问答上明显优于稀疏方法，也使向量数据库成为检索系统的基础设施。"
              "国内教材与专著对统计学习方法、统计自然语言处理以及基于预训练模型的处理方法作了系统梳理[6-8]，"
              "为理解检索与生成的原理提供了基础。",
              size=12)
insert_before(body_anchor,
              "生成侧则依赖预训练语言模型。Lewis 等[2] 将检索到的段落拼接进提示词，让模型在给定证据的条件下生成答案，"
              "并验证了端到端微调与冻结模型两种模式；Gao 等[3] 的综述进一步从检索时机、检索粒度与增强方式三个维度"
              "对现有工作进行了归类，指出检索质量、上下文长度与噪声控制是影响效果的关键因素。工程实践中，"
              "文档解析、分块策略、嵌入模型选择与重排环节往往比模型本身更能决定最终效果，这也是本文在业务侧"
              "重视资料命名与章节关联的原因。",
              size=12)

insert_before(body_anchor, "1.2.2智能学习平台研究与应用现状", style="Heading 3", indent=False, line=1.25)
insert_before(body_anchor,
              "智能学习平台的发展大致经历了三个阶段。早期平台以资源管理为核心，提供课程目录、文件上传与下载；"
              "随后加入作业、测验与讨论区，形成较为完整的教学过程管理；近年来开始引入学习行为统计与推荐算法，"
              "尝试根据学生的浏览与练习记录推送内容。国内高校普遍部署了自建或采购的教学平台，功能覆盖课程建设、"
              "作业提交与成绩管理，部分平台提供基于关键词的资料检索。",
              size=12)
insert_before(body_anchor,
              "在智能答疑方面，已有平台多采用两种方案：一是基于常见问题库的检索式答疑，答案固定、维护成本高；"
              "二是接入通用大模型提供开放问答，回答质量依赖提示词，缺少与课程资料的绑定。少数系统尝试把课程文档"
              "向量化后做语义检索，但通常只覆盖单一课程或单一文件类型，缺少资料审核、索引状态跟踪与权限隔离，"
              "难以直接用于多课程、多角色的教学场景。",
              size=12)

insert_before(body_anchor, "1.2.3现有平台存在的主要问题", style="Heading 3", indent=False, line=1.25)
insert_before(body_anchor,
              "综合上述现状，面向课程教学的智能辅助平台仍需解决以下问题。第一，资料与课程结构脱节。文件以平铺列表呈现，"
              "未与章节、知识点建立关联，学生难以按学习进度定位资料。第二，回答缺少依据。通用模型给出的结论无法回溯到"
              "原始材料，教师不敢将其作为正式答疑渠道。第三，资料治理流程缺失。上传即生效的模式使质量参差的材料直接进入"
              "检索库，且索引失败、删除后残留等问题没有处理机制。第四，权限与数据隔离不足。课程资料与学生的个人资料混放，"
              "容易出现越权访问。第五，部署与运维门槛较高，多组件手工配置导致环境不一致。本文的系统设计即针对这五个问题展开。",
              size=12)

insert_before(body_anchor, "1.3本文主要研究内容", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "本文的主要工作包括以下六个方面。",
              size=12)
insert_before(body_anchor,
              "（1）双服务架构设计。将业务系统与检索服务解耦，业务系统只通过 /v1 系列 HTTP 接口以 API Key 方式调用检索服务，"
              "不修改其源码；检索服务不可用时业务系统按降级策略处理，保证课程学习等核心功能不受影响。",
              size=12)
insert_before(body_anchor,
              "（2）认证授权与治理能力。实现基于 JWT 的登录认证、三角色权限体系与关键操作审计，支持账号禁用、"
              "改密后旧令牌即时失效、最后一个管理员保护等安全约束。",
              size=12)
insert_before(body_anchor,
              "（3）课程结构与选课机制。建立课程、章节、知识点三级结构，设计草稿、待审核、已通过、已驳回的审核状态机，"
              "以唯一且可轮换的邀请码支持学生加入课程，并允许教师按用户名直接添加学生。",
              size=12)
insert_before(body_anchor,
              "（4）资料全生命周期管理。支持多格式、批量上传与章节关联，资料经审核后由后台任务写入检索服务，"
              "记录索引状态并支持失败重试，删除时同步清理向量文档。",
              size=12)
insert_before(body_anchor,
              "（5）个人知识库与范围化问答。学生可建立多个个人知识库并按所有者隔离，问答支持课程、个人、综合三种范围，"
              "系统把检索片段回映射为资料、章节与页码，形成可核查引用并保存问答记录。",
              size=12)
insert_before(body_anchor,
              "（6）学习推荐与工程化交付。依据浏览与下载行为在已选课程内生成热门、同章节与相似资料推荐，"
              "并以容器编排方式完成部署、演示数据初始化与冒烟验收。",
              size=12)

insert_before(body_anchor, "1.4论文组织结构", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "全文共分七章。第一章介绍研究背景、国内外现状与主要工作；第二章说明系统所使用的后端、前端、检索增强与容器化"
              "技术；第三章从可行性、角色流程、功能与非功能四个角度完成需求分析；第四章给出总体架构、模块划分、数据库与"
              "关键机制的设计；第五章描述各模块的具体实现；第六章说明测试环境、用例设计与测试结果；第七章总结工作并指出"
              "不足与改进方向。",
              size=12)

# 第 2 章
insert_before(body_anchor, "2相关技术基础", style="Heading 1", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER,
              line=1.25, before=0, after=12, page_break=True)
insert_before(body_anchor, "2.1后端开发技术", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor, "2.1.1FastAPI 与异步 Web 服务", style="Heading 3", indent=False, line=1.25)
insert_before(body_anchor,
              "FastAPI 是基于 ASGI 的 Python Web 框架，使用类型注解声明请求与响应模型，由 Pydantic 完成参数校验与序列化[11]。"
              "其依赖注入机制可以把数据库会话、当前用户、权限校验等横切逻辑声明为函数依赖，在路由函数执行前统一完成，"
              "既减少了重复代码，也使权限控制在接口层面形成强制约束。框架原生支持 async/await，"
              "在等待数据库或外部 HTTP 服务返回时可以释放事件循环，适合本系统中大量存在的 I/O 等待场景。"
              "接口文档由框架自动生成，便于前后端联调与验收。",
              size=12)
insert_before(body_anchor, "2.1.2SQLAlchemy 与数据持久化", style="Heading 3", indent=False, line=1.25)
insert_before(body_anchor,
              "SQLAlchemy 2.0 提供声明式映射与统一的查询构造能力，其异步扩展配合 asyncmy 驱动可访问 MySQL 8.0。"
              "本系统使用异步会话管理请求级事务，通过 selectin 加载策略显式预加载关联对象，避免异步环境下隐式懒加载引发的"
              "异常；数据库结构变更由 Alembic 以版本化迁移脚本管理，保证开发环境、测试环境与容器环境的一致性。"
              "测试阶段则切换为内存 SQLite，使单元测试不依赖外部数据库。",
              size=12)

insert_before(body_anchor, "2.2前端开发技术", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "前端采用 Vue 3 组合式 API 构建单页应用，使用 Vite 完成开发与打包，界面组件基于 Element Plus，"
              "状态管理使用 Pinia，路由使用 Vue Router，HTTP 请求封装于 Axios[12]。路由守卫在进入页面前检查登录状态与角色，"
              "Axios 拦截器统一附加令牌并在收到 401 时清理本地状态并跳转登录页。页面按学生、教师、管理员三类角色组织，"
              "共享同一套布局与设计变量，保证视觉一致。",
              size=12)

insert_before(body_anchor, "2.3检索增强生成技术", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor, "2.3.1文本切分与向量检索", style="Heading 3", indent=False, line=1.25)
insert_before(body_anchor,
              "检索增强的第一步是把文档转化为可检索的片段。文本与知识的向量表示是语义检索的前提，"
              "知识表示学习为此提供了统一的建模思路[9]；文档解析、中文分词与段落切分等基础处理直接影响片段质量[10]。"
              "系统接受的文档包括 PDF、DOCX、PPTX 与图片，"
              "解析后按语义边界切分为若干文本块，再经嵌入模型编码为向量并写入向量库。检索时把问题编码为同维度向量，"
              "通过近似最近邻搜索取相似度最高的若干片段。分块大小与重叠长度需要权衡：块过大会引入无关内容，"
              "块过小则丢失上下文。由于分块与嵌入由检索服务内部完成，业务系统只需保证送入的文档本身结构清晰、"
              "命名可辨识，因此本文在上传环节即建立了资料与章节的关联以及可回溯的文件命名规则。",
              size=12)
insert_before(body_anchor, "2.3.2检索增强生成流程", style="Heading 3", indent=False, line=1.25)
insert_before(body_anchor,
              "完整的检索增强流程包含查询理解、召回、上下文组装与生成四个环节。查询理解阶段可对问题做改写或扩展，"
              "召回阶段在指定知识范围内取回候选片段，组装阶段把片段按相关度排序后拼接为提示上下文，"
              "生成阶段由语言模型在上下文约束下输出答案。与纯生成方式相比，该流程的优势在于答案受限于检索到的证据，"
              "并可以把引用片段一并返回。本系统的问答接口在召回前增加了业务侧的权限与范围校验，"
              "只把学生有权访问的知识分组交给检索服务，从源头避免了越权检索。",
              size=12)

insert_before(body_anchor, "2.4容器化部署技术", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "Docker 通过镜像把应用及其依赖打包为可移植单元，Compose 则用声明式文件描述多个服务的网络、卷、"
              "环境变量与启动顺序。本系统将后端、前端、数据库与缓存四个服务编排在一起，前端镜像采用多阶段构建，"
              "先在 Node 环境完成打包，再把静态文件交给 Nginx 托管；后端镜像在启动脚本中先执行数据库迁移，"
              "迁移成功后再启动应用。服务之间通过健康检查与依赖声明控制启动顺序，上传文件通过数据卷持久化，"
              "从而使整套系统可以在一条命令下完成部署。",
              size=12)

# 第 3 章
insert_before(body_anchor, "3系统需求分析", style="Heading 1", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER,
              line=1.25, before=0, after=12, page_break=True)
insert_before(body_anchor, "3.1可行性分析", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "技术可行性方面，系统所用技术均为成熟的开源方案：后端 FastAPI 与 SQLAlchemy 在生产环境已有大量应用，"
              "前端 Vue 3 生态完善，检索能力复用已有的检索增强服务，通过 HTTP 接口调用即可，无需重新训练模型，"
              "开发风险可控。数据规模方面，单门课程的资料数量通常在数十份量级，MySQL 与向量库均可轻松承载。",
              size=12)
insert_before(body_anchor,
              "经济可行性方面，系统全部基于开源软件构建，部署在普通服务器或教学实验机上即可运行；"
              "检索服务与业务服务分离，硬件可按需扩展，避免了一次性的大额投入。对学校而言，平台可复用于多门课程，"
              "边际成本较低。",
              size=12)
insert_before(body_anchor,
              "操作可行性方面，三类角色的操作路径均围绕其日常教学习惯设计：教师建课与上传资料的操作与常见网盘类似，"
              "管理员审核以列表加批量操作为主，学生端以课程卡片与聊天式问答为主，学习成本较低。系统同时提供"
              "演示数据与初始化脚本，便于在答辩与试运行阶段快速搭建环境。",
              size=12)

insert_before(body_anchor, "3.2角色与业务流程分析", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "系统包含学生、教师、管理员三类角色，各角色的职责与典型操作如表 3-1 所示。角色之间通过课程建立联系："
              "教师创建课程并维护其结构，管理员对课程与资料进行审核，学生凭邀请码或被教师添加后进入课程，"
              "在课程范围内使用资料与问答服务。",
              size=12)
insert_table(
    body_anchor,
    ["角色", "主要职责", "典型操作"],
    [
        ["学生", "课程学习与资料使用", "注册登录、邀请码选课、按章节浏览资料、在线预览、范围化提问、查看问答记录、管理个人知识库"],
        ["教师", "课程建设与教学管理", "创建课程、维护章节与知识点、批量上传资料、关联章节、查看选课学生、提交审核"],
        ["管理员", "平台治理与内容审核", "用户管理、角色权限查看、课程与资料审核、批量审核、审计日志查询"],
    ],
    [2.2, 4.2, 9.6],
    "表3-1 系统角色与主要职责",
    "Tab. 3-1 Roles and main responsibilities of the system",
)

insert_before(body_anchor, "3.3功能需求分析", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor, "3.3.1学生端功能需求", style="Heading 3", indent=False, line=1.25)
insert_before(body_anchor,
              "学生端以“选课—学习—提问—沉淀”为主线。学生可自助注册账号，注册后默认获得学生角色；"
              "通过教师提供的邀请码加入课程，也可由教师在名单中直接添加。进入课程后，学生按章节查看该章节下的资料，"
              "支持在线预览与下载；在问答页面可选择课程资料、个人知识库或两者合并作为检索范围，"
              "提交问题后获得带引用的回答，引用可展开查看资料标题、章节、页码与原文片段。"
              "学生还可以创建多个个人知识库，上传自己的笔记与参考资料并直接建立索引，用于个人复习场景。"
              "此外，学生可查看历史问答记录，并在首页看到已选课程、热门资料与基于浏览行为的推荐。",
              size=12)
insert_before(body_anchor, "3.3.2教师端功能需求", style="Heading 3", indent=False, line=1.25)
insert_before(body_anchor,
              "教师端以课程建设为中心。教师可创建课程并填写简介，维护章节与知识点，提交审核；"
              "课程通过审核后，系统生成唯一邀请码，教师可复制、轮换或停用邀请码，也可按用户名添加或移除学生。"
              "资料管理支持单个与批量上传，文件类型限定为 PDF、DOCX、PPTX 与常见图片格式，单文件不超过 200 MB，"
              "上传时需指定所属章节，以便学生在章节页按进度查看。教师可查看每份资料的审核状态与索引状态，"
              "对索引失败的资料发起重试，也可调整资料所属章节或删除资料。已通过审核的课程仍允许教师继续维护结构，"
              "修改即时生效，避免课程上线后无法修正。",
              size=12)
insert_before(body_anchor, "3.3.3管理员端功能需求", style="Heading 3", indent=False, line=1.25)
insert_before(body_anchor,
              "管理员端承担治理职责。用户管理支持分页、按用户名或邮箱搜索、按角色与状态筛选，可创建账号、"
              "调整角色与邮箱、启用或禁用账号、重置密码；系统禁止管理员禁用自己，也禁止移除最后一个启用状态的管理员。"
              "角色权限页以矩阵形式展示三类角色与十二项权限点的对应关系。课程审核与资料审核支持单条与批量操作，"
              "批量驳回必须填写意见；为降低管理员不在线造成的内容积压，系统提供基于规则的自动审核，"
              "符合条件的内容直接通过，其余进入人工队列。审计页按时间线展示操作人、动作、对象、结果与脱敏后的详情。",
              size=12)

insert_before(body_anchor, "3.4非功能需求分析", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "除功能需求外，系统还需满足性能、安全、可靠性、可用性、可维护性与兼容性等方面的约束，"
              "主要指标如表 3-2 所示。",
              size=12)
insert_table(
    body_anchor,
    ["指标类别", "具体要求"],
    [
        ["性能", "列表与详情接口在万级数据量下 P95 不超过 500 ms；问答超时上限 300 s"],
    ["安全", "密码 bcrypt 加盐存储；改密或禁用后旧令牌立即失效；越权返回 403 或 404"],
    ["可靠性", "检索服务故障时问答按降级策略返回提示，课程、资料与推荐功能不受影响"],
    ["可用性", "三角色共用一致的布局规范，主要操作路径不超过三步，列表均支持筛选与分页"],
    ["可维护性", "分层架构与统一错误码，数据库变更由迁移脚本管理，核心逻辑具备自动化测试"],
    ["兼容性", "支持 Chromium 内核主流浏览器，适配 1366×768 及以上分辨率"],
],
    [2.6, 13.4],
    "表3-2 非功能需求指标",
    "Tab. 3-2 Non-functional requirements",
)

# 第 4 章
insert_before(body_anchor, "4系统设计", style="Heading 1", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER,
              line=1.25, before=0, after=12, page_break=True)
insert_before(body_anchor, "4.1总体架构设计", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "系统采用前后端分离与双服务协作的总体架构，自上而下分为表示层、接入层、应用层与数据及智能层，"
              "如图 4-1 所示。表示层是面向三类角色的单页应用；接入层由 Nginx 承担静态资源托管、单页路由回退与"
              "接口反向代理；应用层是本课题实现的业务服务，包含认证与权限、课程与选课、资料与审核、个人知识库、"
              "范围化问答、学习推荐与审计七个模块；数据及智能层包括关系数据库、缓存、文件存储与外部检索服务。",
              size=12)
insert_figure(body_anchor, FIG / "fig_arch.png",
              "图4-1 系统总体架构图",
              "Fig. 4-1 Overall architecture of the system")
insert_before(body_anchor,
              "架构的关键在于业务服务与检索服务之间的边界。业务服务不持有向量数据，也不实现检索算法，"
              "只负责判断“谁可以检索什么”，再把允许的知识分组标识交给检索服务；检索服务返回答案与来源片段后，"
              "业务服务负责把片段映射回具体资料并落库。这样的划分使检索服务可以独立升级或替换，"
              "业务侧的权限规则也不必侵入检索服务内部。当检索服务不可用时，业务服务捕获异常并记录降级状态，"
              "不影响其他模块。",
              size=12)

insert_before(body_anchor, "4.2功能模块设计", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "按职责划分，系统的功能模块如表 4-1 所示。模块之间通过服务层方法调用，接口层只负责参数校验、"
              "权限依赖注入与响应封装，业务规则集中在服务层，便于测试与复用。",
              size=12)
insert_table(
    body_anchor,
    ["层次", "模块", "主要功能"],
    [
        ["表示层", "学生端", "课程与章节浏览、资料预览、范围问答、问答记录、个人知识库、首页推荐"],
        ["表示层", "教师端", "课程与章节维护、资料上传与关联、邀请码管理、学生名单管理"],
        ["表示层", "管理员端", "用户管理、角色权限查看、课程与资料审核、批量审核、审计查询"],
        ["应用层", "认证与权限", "注册、登录、令牌校验、权限码校验、密码修改、账号状态控制"],
        ["应用层", "课程与选课", "课程增改查、审核状态机、章节与知识点、邀请码、选课与名单"],
        ["应用层", "资料与审核", "上传、批量上传、章节关联、审核、索引调度与重试、下载与预览、删除"],
        ["应用层", "个人知识库", "知识库创建与维护、个人资料上传、索引与删除、所有者隔离"],
        ["应用层", "范围化问答", "范围解析、知识分组组装、检索调用、引用回映射、记录落库"],
        ["应用层", "学习推荐", "浏览记录、热门排序、同章节与相似推荐、首页聚合"],
        ["数据层", "存储与检索", "MySQL 业务数据、Redis 缓存、文件存储、检索服务向量索引"],
    ],
    [2.0, 3.4, 10.6],
    "表4-1 系统功能模块划分",
    "Tab. 4-1 Functional modules of the system",
)

insert_before(body_anchor, "4.3数据库设计", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor, "4.3.1概念结构设计", style="Heading 3", indent=False, line=1.25)
insert_before(body_anchor,
              "系统围绕“用户—课程—资料—问答”四条主线组织数据。用户通过角色获得权限，教师创建课程，"
              "课程包含章节，章节包含知识点；学生通过选课记录与课程建立多对多关系；资料既可以属于课程并关联章节，"
              "也可以属于学生个人知识库；问答记录保存提问范围、答案与引用片段；审计日志记录关键操作。"
              "主要实体及其联系如图 4-2 所示。",
              size=12)
insert_figure(body_anchor, FIG / "fig_er.png",
              "图4-2 系统主要实体关系图",
              "Fig. 4-2 Entity relationship diagram of main tables")
insert_before(body_anchor, "4.3.2逻辑结构设计", style="Heading 3", indent=False, line=1.25)
insert_before(body_anchor,
              "根据概念结构，系统共设计 13 张数据表，主要表及其用途如表 4-2 所示。所有业务表均包含主键、创建时间与"
              "更新时间字段，时间统一以 UTC 存储；涉及软删除的表使用状态字段标记，避免物理删除造成引用悬空。",
              size=12)
insert_table(
    body_anchor,
    ["表名", "用途"],
    [
        ["roles / permissions / role_permissions", "角色、权限点及两者的多对多关联"],
        ["users", "账号信息，含角色、状态、令牌版本与最后登录时间"],
        ["audit_logs", "关键操作审计，含操作人、动作、对象、结果与脱敏详情"],
        ["courses", "课程基本信息、审核状态、邀请码与检索分组标识"],
        ["chapters / knowledges", "课程的章节与知识点，支持排序"],
        ["course_enrollments", "选课关系，记录加入来源，课程与学生组合唯一"],
        ["materials", "课程资料与个人资料，含范围、归属、审核与索引状态"],
        ["knowledge_bases", "学生个人知识库，含所有者与检索分组标识"],
        ["qa_records", "问答记录，含范围、问题、答案、引用与状态"],
        ["material_views", "资料浏览记录，用于热度统计与推荐种子"],
    ],
    [5.6, 10.4],
    "表4-2 主要数据表及用途",
    "Tab. 4-2 Main database tables",
)
insert_before(body_anchor,
              "资料表是课程资料与个人资料的共用表，通过范围字段区分两类数据，其关键字段如表 4-3 所示。"
              "课程资料的范围为 course，课程标识非空；个人资料的范围为 personal，知识库标识与所有者标识非空，"
              "课程标识为空。这种设计使两类资料可以复用上传、索引、删除等同一套逻辑，同时在查询时通过范围条件"
              "保证互不干扰。",
              size=12)
insert_table(
    body_anchor,
    ["字段", "类型", "说明"],
    [
        ["id", "bigint", "主键"],
        ["scope", "varchar(16)", "资料范围，course 或 personal"],
        ["course_id / chapter_id / knowledge_id", "bigint", "课程资料的归属与章节、知识点关联，个人资料为空"],
        ["knowledge_base_id / owner_id", "bigint", "个人资料的所属知识库与所有者，课程资料为空"],
        ["title / original_filename", "varchar", "资料标题与原始文件名"],
        ["file_path / file_size", "varchar / int", "存储路径与文件大小"],
        ["rag_filename", "varchar", "送入检索服务的文件名，格式为 m{id}__原文件名"],
        ["status", "varchar(16)", "审核状态，pending / approved / rejected"],
        ["index_status / index_error", "varchar(16) / text", "索引状态与失败原因"],
        ["vector_doc_id", "varchar", "检索服务返回的向量文档标识"],
    ],
    [6.2, 3.4, 6.4],
    "表4-3 资料表主要字段",
    "Tab. 4-3 Main fields of the material table",
)

insert_before(body_anchor, "4.4关键机制设计", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor, "4.4.1认证与权限控制设计", style="Heading 3", indent=False, line=1.25)
insert_before(body_anchor,
              "认证采用 JWT 方案。登录成功后服务端签发令牌，载荷包含用户标识、角色、令牌版本与签发、过期时间，"
              "有效期两小时。每次请求由依赖函数解析令牌，再查库校验用户状态与令牌版本：账号被禁用或密码被重置时"
              "令牌版本递增，旧令牌随即失效，无需维护黑名单。密码使用 bcrypt 加盐哈希存储，登录失败时对"
              "“用户不存在”与“密码错误”返回同一提示，避免账号枚举。",
              size=12)
insert_before(body_anchor,
              "权限控制采用角色与权限码两级模型。系统定义十二项权限码，管理员拥有全部权限，教师拥有课程与资料相关的"
              "五项权限，学生拥有提问与答题两项权限。接口通过权限依赖声明所需权限码，未满足时统一返回 403；"
              "数据级权限由服务层校验，例如教师只能操作自己的课程，学生只能访问已选且已发布课程的资料，"
              "个人知识库仅所有者可见。两级校验的结合使接口层拦截粗粒度越权，服务层拦截细粒度越权。",
              size=12)

insert_before(body_anchor, "4.4.2课程审核与邀请码选课设计", style="Heading 3", indent=False, line=1.25)
insert_before(body_anchor,
              "课程状态机包含草稿、待审核、已通过、已驳回四个状态。教师创建课程后处于草稿状态，可自由编辑；"
              "提交审核时系统先按规则做自动审核，若课程简介非空、至少包含一个章节与一个知识点且章节标题不重复，"
              "则直接置为已通过，否则进入待审核队列；管理员可通过或驳回，驳回必须填写意见，课程回到可编辑状态。"
              "已通过的课程仍允许教师维护结构，修改即时生效，但不允许重复提交审核，避免状态回退造成学生访问中断。",
              size=12)
insert_before(body_anchor,
              "选课采用邀请码与名单添加两种方式。课程通过审核时生成八位邀请码，全局唯一，教师可随时轮换或停用，"
              "轮换后旧码立即失效。学生提交邀请码后，服务端校验课程状态与邀请码有效性，写入选课记录，"
              "记录来源为邀请码；教师按用户名添加学生时来源记为名单添加。选课表对课程与学生组合建立唯一约束，"
              "重复加入按幂等处理。所有课程资源接口在返回数据前都会校验选课关系，未选课学生访问时返回 403。",
              size=12)

insert_before(body_anchor, "4.4.3资料索引与状态机设计", style="Heading 3", indent=False, line=1.25)
insert_before(body_anchor,
              "资料从上传到可被检索需要经过审核与索引两个环节。上传时文件流式写入磁盘，同时校验类型与大小，"
              "记录写入数据库后状态为待审核；审核通过后由后台任务把文件送入检索服务，索引状态依次经历待索引、"
              "索引中、已索引，失败时置为失败并记录原因，教师可发起重试。索引状态机如图 4-3 所示。",
              size=12)
insert_figure(body_anchor, FIG / "fig_state.png",
              "图4-3 资料索引状态机",
              "Fig. 4-3 State machine of material indexing")
insert_before(body_anchor,
              "为建立向量文档与业务资料的对应关系，系统在送入检索服务前把文件名改写为“m{资料编号}__原文件名”，"
              "检索服务按文件名保存文档，返回来源时带回该名称，业务侧即可用正则解析出资料编号。"
              "同一门课程的资料共用一个检索分组，分组名由课程编号确定并在首次索引时创建，之后复用。"
              "删除资料时，系统先调用检索服务的删除接口清理向量文档，成功后再把资料标记为已删除；"
              "检索服务返回不存在时视为已删除，保证删除操作可以安全重试。若资料正在索引，删除请求返回冲突，"
              "避免上传与删除并发造成状态错乱。",
              size=12)

insert_before(body_anchor, "4.4.4范围化问答与引用回映射设计", style="Heading 3", indent=False, line=1.25)
insert_before(body_anchor,
              "问答接口接受范围参数，取值为课程、个人或综合。课程范围要求提供课程标识，服务端校验学生已选该课程且"
              "课程处于已通过状态，取出课程绑定的检索分组；个人范围要求提供知识库标识，校验知识库属于当前学生，"
              "取出知识库绑定的分组；综合范围至少提供一个课程或知识库，服务端把两类分组合并去重后一并提交。"
              "若所选范围内没有已索引的资料，接口返回冲突并提示先上传资料，避免把空检索结果当作“没有答案”。",
              size=12)
insert_before(body_anchor,
              "检索服务返回的来源片段带有文件名与相似度，业务侧按命名规则解析出资料编号，再结合本次请求的范围"
              "查询允许访问的资料，补全标题、所属课程或知识库、章节与页码，形成引用列表。"
              "由于只查询范围内且已通过审核的资料，即使检索服务返回了其他分组的内容也不会被展示。"
              "问答结果与引用一并写入问答记录，状态分为成功与降级两种：检索服务超时、限流或连接失败时，"
              "接口仍返回成功响应，但答案替换为友好提示并标记降级，前端据此展示不同样式。",
              size=12)

insert_before(body_anchor, "4.4.5学习推荐设计", style="Heading 3", indent=False, line=1.25)
insert_before(body_anchor,
              "推荐限定在学生已选且已发布的课程内，候选资料须审核通过并完成索引。热门推荐按浏览量加上下载量两倍计算"
              "热度并降序排列，浏览量相同时按创建时间与编号稳定排序。个性化部分以学生最近浏览的一份课程资料为种子："
              "同章节推荐选取同一课程同一章节内的其他资料，相似推荐选取与该资料共享知识点的资料，"
              "两个分组互斥，避免重复展示。每条推荐都附带中文理由，说明推荐依据是同一章节还是共享知识点。"
              "热门列表写入缓存并设置较短过期时间，缓存不可用时直接查询数据库，保证功能可用。",
              size=12)

# 第 5 章
insert_before(body_anchor, "5系统实现", style="Heading 1", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER,
              line=1.25, before=0, after=12, page_break=True)
insert_before(body_anchor, "5.1开发与运行环境", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "系统的开发与运行环境如表 5-1 所示。开发阶段后端使用虚拟环境管理依赖，前端使用 npm 管理依赖；"
              "运行阶段四个服务通过容器编排启动，数据库与缓存使用官方镜像，业务服务与前端使用自建镜像。",
              size=12)
insert_table(
    body_anchor,
    ["项目", "版本或配置"],
    [
        ["操作系统", "Windows 11（开发） / Linux 容器（运行）"],
        ["Python", "3.11"],
        ["后端框架", "FastAPI + Uvicorn，SQLAlchemy 2.0（异步）"],
        ["数据库", "MySQL 8.0，字符集 utf8mb4"],
        ["缓存", "Redis 7"],
        ["前端框架", "Vue 3.5 + Vite + Element Plus + Pinia + Vue Router"],
        ["检索服务", "已有 RAG 服务，通过 /v1 接口以 API Key 调用"],
        ["部署方式", "Docker Compose 编排四个服务，Nginx 托管前端并反向代理接口"],
        ["测试工具", "pytest + httpx（后端）、Vitest + Vue Test Utils（前端）、自研冒烟脚本"],
    ],
    [4.2, 11.8],
    "表5-1 开发与运行环境",
    "Tab. 5-1 Development and runtime environment",
)

insert_before(body_anchor, "5.2认证与权限模块实现", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "认证模块提供注册、登录、获取当前用户与修改密码四个接口。注册接口只面向学生开放，用户名统一转为小写后"
              "存入数据库，实现大小写不敏感的唯一性校验；密码要求八至六十四位并二次确认；邮箱选填但需符合格式且唯一。"
              "注册成功后直接签发令牌，前端据此跳转学生首页。登录接口校验账号状态与密码，成功后更新最后登录时间并"
              "写入审计；失败时同样写入审计，但不记录密码。",
              size=12)
insert_before(body_anchor,
              "权限校验以依赖函数的形式挂载在路由上。依赖函数解析请求头中的令牌，解码后查询用户并比对令牌版本，"
              "再加载角色权限集合并判断所需权限码是否在内。由于依赖在路由函数之前执行，任何遗漏校验的接口都会在"
              "框架层面被拦截，减少了人为疏漏。密码修改成功后令牌版本递增，前端收到 401 后自动清理本地状态并跳转登录，"
              "使改密立即生效。",
              size=12)

insert_before(body_anchor, "5.3课程与选课模块实现", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "课程模块按“课程—章节—知识点”三层组织。创建课程时写入标题、简介与所属教师，状态置为草稿；"
              "编辑接口对草稿、已驳回与已通过状态开放，待审核状态返回冲突，避免审核过程中内容变动。"
              "章节与知识点提供增删改与排序接口，删除章节时级联删除其下知识点，已在章节下的资料保留但解除关联，"
              "由教师在资料页重新指定。",
              size=12)
insert_before(body_anchor,
              "邀请码由大写字母与数字组成，长度八位，生成时校验全局唯一。轮换邀请码在同一事务内替换旧值，"
              "旧码随即失效；停用邀请码只把启用标志置为否，不影响已加入的学生。加入课程时先按邀请码查询课程，"
              "再校验课程状态与邀请码启用状态，最后写入选课记录，若记录已存在则直接返回，保证重复提交的幂等性。"
              "教师添加学生时按用户名查找学生账号，校验角色后写入记录，来源标记为名单添加；移除学生只做逻辑删除，"
              "保留历史问答记录。",
              size=12)

insert_before(body_anchor, "5.4资料管理与索引模块实现", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "上传接口接收多部分表单，逐个文件校验扩展名与大小，通过后以流式方式写入磁盘并按“课程编号/资料编号加"
              "原文件名”的目录结构保存，避免同名覆盖。批量上传接口单次最多接收十个文件，先对整个批次做类型与大小"
              "预校验，任一文件不合规则整批拒绝，不产生脏数据；逐个处理时若某个文件失败，返回已成功与失败的明细，"
              "前端据此提示部分成功。",
              size=12)
insert_before(body_anchor,
              "审核通过后，接口把索引任务交给后台任务执行，任务使用独立的数据库会话，先取资料与所属课程或知识库，"
              "确保检索分组存在，再以改写后的文件名上传文档，最后依据返回结果更新索引状态与向量文档标识。"
              "索引失败时记录错误摘要，教师可在资料页点击重试，重试沿用同一分组，不会重复创建。"
              "删除资料时先校验资料不处于索引中，再调用检索服务删除对应向量文档，成功后更新状态并写入审计，"
              "审计详情记录是否同步清理了向量。",
              size=12)

insert_before(body_anchor, "5.5智能问答模块实现", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "问答接口的调用过程如图 5-1 所示。前端提交问题、范围与目标标识，服务端先完成范围解析与权限校验，"
              "再把合并后的分组标识、问题与引导模式提交给检索服务；检索服务返回答案、来源与命中标记后，"
              "服务端解析来源文件名，补全资料信息形成引用，写入问答记录并返回。整个调用过程计时，耗时记入记录，"
              "便于后续分析响应性能。",
              size=12)
insert_figure(body_anchor, FIG / "fig_seq.png",
              "图5-1 范围化问答调用时序图",
              "Fig. 5-1 Sequence diagram of scoped question answering", width_cm=14.0)
insert_before(body_anchor,
              "引用展示集中在单独的组件中，默认折叠，只显示条数，点击后展开资料标题、页码与原文片段，使聊天区域保持简洁。"
              "问答记录页复用同一组件，支持按范围、课程与知识库筛选，并显示状态与耗时。",
              size=12)

insert_before(body_anchor, "5.6学习推荐模块实现", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "推荐模块包含记录浏览、获取推荐与获取首页聚合三个接口。学生在资料列表点击预览或下载时，"
              "前端先调用浏览接口，服务端对“学生与资料”组合做插入或更新，只保留最近浏览时间并累加浏览量。"
              "推荐接口先确定学生的已选课程集合，再在集合内计算热门、同章节与相似三个分组；"
              "首页聚合接口把已选课程、热门资料、推荐分组、个人知识库最近资料与统计数据一次性返回，减少首屏请求次数。"
              "热门结果按学生与课程维度写入缓存，过期时间六十秒；缓存读写异常时捕获并跳过，不影响接口返回。",
              size=12)

insert_before(body_anchor, "5.7系统部署实现", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "部署采用容器编排方式。前端镜像使用多阶段构建，第一阶段安装依赖并打包，第二阶段把产物复制到 Nginx 镜像；"
              "Nginx 配置单页路由回退，把未命中静态文件的请求转发到首页，同时把 /api 前缀的请求代理到业务服务，"
              "并将上传体积上限与问答超时分别放宽到 210 MB 与 310 s。后端镜像基于精简的 Python 镜像，安装依赖后以"
              "非 root 用户运行；启动脚本先执行数据库迁移，失败时按间隔重试，最多三十次，迁移成功后再启动应用，"
              "避免多实例同时启动时的迁移竞争。",
              size=12)
insert_before(body_anchor,
              "编排文件声明数据库、缓存、业务服务与前端四个服务，配置健康检查与依赖顺序，上传目录挂载为数据卷，"
              "业务服务通过环境变量获得数据库、缓存与检索服务地址。部署后执行演示数据脚本创建账号、课程与资料，"
              "再运行冒烟脚本对健康检查、角色登录、课程、资料、问答与推荐等关键路径逐一校验。",
              size=12)

# 第 6 章
insert_before(body_anchor, "6系统测试", style="Heading 1", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER,
              line=1.25, before=0, after=12, page_break=True)
insert_before(body_anchor, "6.1测试环境与测试方法", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "测试分为三个层次。单元与集成测试针对后端，使用 pytest 组织，借助 httpx 的 ASGI 传输直接调用应用，"
              "数据库替换为内存 SQLite 并为每个用例重建表结构，上传目录指向临时路径，检索服务以替身对象注入，"
              "使测试不依赖外部环境且可重复执行。前端使用 Vitest 与 Vue Test Utils 对组件与状态管理进行测试，"
              "覆盖登录注册、角色路由、布局菜单、审核列表、问答引用折叠等关键交互。部署完成后使用自研冒烟脚本，"
              "以真实账号与真实容器环境对主要接口做端到端校验。",
              size=12)
insert_before(body_anchor,
              "测试用例按等价类与边界值设计，重点关注权限边界、状态机边界与异常路径。例如未选课学生访问课程资源、"
              "待审核课程被重复提交、邀请码轮换后旧码失效、索引中资料被删除、检索服务不可用时的降级返回等。",
              size=12)

insert_before(body_anchor, "6.2功能测试", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "功能测试覆盖三类角色的主要操作路径，部分用例如表 6-1 所示。测试以接口调用为主，配合前端界面验证，"
              "所有用例均在实际运行的服务上执行。",
              size=12)
insert_table(
    body_anchor,
    ["编号", "测试内容", "预期结果", "结果"],
    [
        ["F-01", "使用正确账号密码登录", "返回令牌与用户信息，进入对应角色首页", "通过"],
        ["F-02", "重复用户名注册", "返回 409 并提示用户名已被注册", "通过"],
        ["F-03", "学生凭邀请码加入课程", "加入成功，我的课程出现该课程", "通过"],
        ["F-04", "未选课学生访问课程资料", "返回 403", "通过"],
        ["F-05", "教师提交结构完整的课程", "自动审核通过并发布", "通过"],
        ["F-06", "教师上传资料并关联章节", "资料进入待审核，章节页可见数量变化", "通过"],
        ["F-07", "管理员批量通过资料", "批量返回成功明细并触发索引", "通过"],
        ["F-08", "学生按章节查看并预览资料", "列表按章节过滤，预览不增加下载量", "通过"],
        ["F-09", "学生在课程范围提问", "返回答案与课程资料引用", "通过"],
        ["F-10", "管理员禁用自己的账号", "返回 409 并拒绝操作", "通过"],
    ],
    [1.4, 6.0, 6.6, 1.6],
    "表6-1 功能测试用例（节选）",
    "Tab. 6-1 Functional test cases (excerpt)",
)

insert_before(body_anchor, "6.3接口与集成测试", "Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "接口与集成测试重点验证与检索服务的协作。测试在检索服务实际运行的情况下执行：先检查健康状态与鉴权是否可用，"
              "再创建临时分组、上传示例文档并确认文档列表变化，随后以该分组发起提问并检查返回结构，最后清理测试数据。"
              "这一组用例默认跳过，通过环境变量开启，避免在无检索服务的环境中失败。此外，资料审核通过后的索引、"
              "索引失败后的重试、删除资料时的向量清理也各有一组用例，分别覆盖成功、文档不存在与检索服务异常三种返回。",
              size=12)

insert_before(body_anchor, "6.4异常与降级测试", "Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "异常测试关注系统在依赖服务故障时的表现，结果如表 6-2 所示。测试通过停止检索服务容器模拟故障，"
              "在故障期间访问各功能接口，恢复后再次验证。",
              size=12)
insert_table(
    body_anchor,
    ["场景", "操作", "预期结果", "结果"],
    [
        ["检索服务停止", "访问课程、资料、推荐、知识库接口", "均正常返回 200", "通过"],
        ["检索服务停止", "发起问答请求", "返回 200，状态为降级并给出提示", "通过"],
        ["令牌被篡改", "使用修改后的令牌访问接口", "返回 401", "通过"],
        ["账号被禁用", "使用原令牌访问接口", "返回 401，提示账号不可用", "通过"],
        ["修改密码后复用旧令牌", "用旧令牌访问接口", "返回 401", "通过"],
        ["索引中删除资料", "对索引中的资料发起删除", "返回 409，资料状态不变", "通过"],
        ["超大文件上传", "上传超过 200 MB 的文件", "返回 422，不写入磁盘", "通过"],
    ],
    [3.4, 5.4, 6.0, 1.4],
    "表6-2 异常与降级测试",
    "Tab. 6-2 Exception and degradation tests",
)

insert_before(body_anchor, "6.5测试结果分析", "Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "最终执行的全量测试结果为：后端 107 项通过、1 项跳过，跳过项为需要检索服务的集成用例，"
              "在开启环境变量后单独执行并通过；前端 20 个测试文件、36 项用例全部通过；部署冒烟脚本 22 项检查全部通过，"
              "覆盖健康检查、三类角色登录、课程与资料流程、范围问答、推荐与前端路由。代码检查工具未报告语法与"
              "风格问题，前端生产构建成功。",
              size=12)
insert_before(body_anchor,
              "从测试结果看，系统的功能实现与设计预期一致，权限边界与状态机边界的处理较为完整，"
              "在依赖服务故障时能够保持核心功能可用。测试也暴露出一些需要改进的地方：检索服务为单并发推理，"
              "多人同时提问时会排队，响应时间波动较大；图片类资料需要人工审核，自动审核的覆盖面有限；"
              "前端组件测试侧重交互逻辑，对复杂排版与浏览器差异的覆盖不足。这些问题已在第七章中作为后续工作列出。",
              size=12)

# 第 7 章
insert_before(body_anchor, "7结论（总结）", style="Heading 1", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER,
              line=1.25, before=0, after=12, page_break=True)
insert_before(body_anchor,
              "本文围绕高校课程学习中的资料分散、检索困难与答疑延迟等问题，设计并实现了一个基于检索增强生成的课程智能"
              "学习辅助平台。平台把课程结构管理、资料治理、检索问答与学习推荐组织进同一条业务流程，"
              "在不修改检索服务源码的前提下，通过 HTTP 接口完成协作，形成了从教师建课、管理员审核、学生选课学习到"
              "范围化问答的完整闭环。",
              size=12)
insert_before(body_anchor,
              "主要工作可以概括为四点。第一，建立了课程、章节、知识点三级结构，并设计审核状态机与邀请码选课机制，"
              "使课程内容在进入检索库之前经过质量把关。第二，实现了资料的全生命周期管理，通过可回溯的文件命名规则"
              "把向量文档与业务资料一一对应，使检索片段能够回映射为具体资料、章节与页码，回答因此具备可核查的依据。"
              "第三，区分课程资料与个人资料两类数据，个人知识库按所有者隔离，问答支持三种范围组合，"
              "既满足课程学习也支持个人复习。第四，完成了认证授权、审计、推荐与容器化部署等工程化工作，"
              "并通过单元测试、集成测试与部署冒烟验证了系统的可用性。",
              size=12)
insert_before(body_anchor,
              "系统仍存在不足。检索服务为单并发推理，并发提问时响应时间波动明显；问答为单轮同步模式，"
              "缺少多轮上下文与流式输出；推荐仅依据浏览与下载行为，尚未引入练习结果与掌握度；"
              "课程删除与归档、学生退课等管理功能尚未提供；已发布课程的修改虽然即时生效，但没有重新审核流程，"
              "在多人协作建课的场景下可能带来内容风险。",
              size=12)
insert_before(body_anchor,
              "后续工作可从三个方向推进：一是引入题库与答题记录，结合掌握度模型改进推荐与学习路径；"
              "二是接入流式问答与多轮对话，改善交互体验；三是完善治理能力，补充课程修订审核、审计保留策略与"
              "系统监控，使平台更适合在真实教学环境中长期运行。",
              size=12)

# 参考文献
insert_before(body_anchor, "参考文献", style="Heading 1", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER,
              line=1.25, before=0, after=12, page_break=True)
REFS = [
    "[1] Vaswani A, Shazeer N, Parmar N, et al. Attention is all you need[C]//Advances in Neural Information Processing Systems 30. 2017: 5998-6008.",
    "[2] Lewis P, Perez E, Piktus A, et al. Retrieval-augmented generation for knowledge-intensive NLP tasks[C]//Advances in Neural Information Processing Systems 33. 2020: 9459-9474.",
    "[3] Gao Y, Xiong Y, Gao X, et al. Retrieval-augmented generation for large language models: a survey[J]. arXiv preprint arXiv:2312.10997, 2023.",
    "[4] Karpukhin V, Oğuz B, Min S, et al. Dense passage retrieval for open-domain question answering[C]//Proceedings of the 2020 Conference on Empirical Methods in Natural Language Processing. 2020: 6769-6781.",
    "[5] Robertson S, Zaragoza H. The probabilistic relevance framework: BM25 and beyond[J]. Foundations and Trends in Information Retrieval, 2009, 3(4): 333-389.",
    "[6] 李航. 统计学习方法[M]. 2版. 北京: 清华大学出版社, 2019.",
    "[7] 宗成庆. 统计自然语言处理[M]. 2版. 北京: 清华大学出版社, 2013.",
    "[8] 车万翔, 郭江, 崔一鸣, 等. 自然语言处理: 基于预训练模型的方法[M]. 北京: 电子工业出版社, 2021.",
    "[9] 刘知远, 孙茂松, 林衍凯, 等. 知识表示学习研究进展[J]. 计算机研究与发展, 2016, 53(2): 247-261.",
    "[10] 冯志伟. 自然语言处理简明教程[M]. 上海: 上海外语教育出版社, 2012.",
    "[11] FastAPI. FastAPI documentation[EB/OL]. https://fastapi.tiangolo.com, 2024.",
    "[12] Vue.js. Vue.js 3 documentation[EB/OL]. https://cn.vuejs.org, 2024.",
]
for ref in REFS:
    p = insert_before(body_anchor, None, style="Normal", indent=False,
                      align=WD_ALIGN_PARAGRAPH.LEFT, line=1.25, before=0, after=0)
    r = p.add_run(ref)
    style_run(r, size=10.5, east=CN_FONT)

# 附录
insert_before(body_anchor, "附录", style="Heading 1", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER,
              line=1.25, before=0, after=12, page_break=True)
insert_before(body_anchor, "附录A 主要接口清单", style="Heading 2", indent=False, line=1.25)
insert_before(body_anchor,
              "系统对外提供的主要接口如表 A-1 所示，除注册与登录外均需在请求头携带令牌，"
              "响应统一封装为状态码、消息与数据三部分。",
              size=12)
insert_table(
    body_anchor,
    ["方法", "路径", "说明", "权限"],
    [
        ["POST", "/api/v1/auth/register", "学生自助注册", "公开"],
        ["POST", "/api/v1/auth/login", "登录并签发令牌", "公开"],
        ["GET", "/api/v1/auth/me", "获取当前用户与权限", "登录"],
        ["PUT", "/api/v1/auth/password", "修改密码并使旧令牌失效", "登录"],
        ["GET", "/api/v1/admin/users", "用户分页、搜索与筛选", "user:manage"],
        ["POST", "/api/v1/admin/users", "创建账号", "user:manage"],
        ["GET", "/api/v1/admin/audit-logs", "审计日志查询", "audit:view"],
        ["GET", "/api/v1/courses", "课程列表（按角色过滤）", "课程权限"],
        ["POST", "/api/v1/courses/{id}/review", "课程审核", "course:review"],
        ["POST", "/api/v1/courses/join", "凭邀请码加入课程", "学生"],
        ["POST", "/api/v1/materials/batch", "批量上传资料（≤10）", "material:upload"],
        ["PUT", "/api/v1/materials/{id}/mapping", "调整资料所属章节", "教师本人"],
        ["POST", "/api/v1/materials/{id}/review", "资料审核", "material:review"],
        ["DELETE", "/api/v1/materials/{id}", "删除资料并清理向量", "教师本人"],
        ["POST", "/api/v1/knowledge-bases", "创建个人知识库", "学生"],
        ["POST", "/api/v1/qa/ask", "范围化提问", "qa:ask"],
        ["GET", "/api/v1/qa/history", "问答记录查询", "qa:ask"],
        ["GET", "/api/v1/recommendations", "课程内推荐", "学生"],
        ["GET", "/api/v1/home/overview", "学生首页聚合数据", "学生"],
    ],
    [2.2, 6.2, 5.8, 3.0],
    "表A-1 主要接口清单",
    "Tab. A-1 Main API list",
)

# 致谢（第 5 节）
last_p = paras[82]
last_p._p.getparent().remove(last_p._p)
final_sect = body.find(qn("w:sectPr"))
insert_before(final_sect, "致谢", style="Heading 1", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER,
              line=1.25, before=0, after=12)
insert_before(final_sect,
              "本课题从选题、方案设计到系统实现与文档撰写，得到了指导教师的悉心指导。在需求梳理阶段，"
              "老师建议把课程资料的组织方式作为设计的起点，这一意见使系统避免了单纯堆叠功能的倾向；"
              "在系统联调阶段，老师对检索服务的调用边界与异常处理提出了具体要求，帮助我认识到工程系统中"
              "依赖管理的重要性。在此向老师表示诚挚的感谢。",
              size=12)
insert_before(final_sect,
              "感谢在开发过程中提供帮助的同学，他们在试用阶段提出的关于章节导航、引用展示与审核流程的意见，"
              "直接促成了若干交互细节的调整。感谢学院提供的实验环境与资料支持，使系统得以在接近真实的条件"
              "下完成部署与测试。",
              size=12)
insert_before(final_sect,
              "最后感谢家人一直以来的理解与支持。限于本人水平，文中难免存在疏漏与不足，恳请各位老师批评指正。",
              size=12)


def merge_section_breaks(document):
    """把各节末尾空段落中的 sectPr 合并到上一段，避免产生空白页。"""
    body_el = document.element.body
    for para in list(document.paragraphs):
        pPr = para._p.find(qn("w:pPr"))
        if pPr is None:
            continue
        sectPr = pPr.find(qn("w:sectPr"))
        if sectPr is None or para.text.strip():
            continue
        prev = para._p.getprevious()
        if prev is None or prev.tag != qn("w:p"):
            continue
        prev_pPr = prev.find(qn("w:pPr"))
        if prev_pPr is None:
            prev_pPr = OxmlElement("w:pPr")
            prev.insert(0, prev_pPr)
        pPr.remove(sectPr)
        change = prev_pPr.find(qn("w:pPrChange"))
        if change is not None:
            change.addprevious(sectPr)
        else:
            prev_pPr.append(sectPr)
        body_el.remove(para._p)


# ---------------------------------------------------------------- 保存

# 关闭“奇偶页不同”：模板开启该选项后每节都会强制另起奇数页，产生空白页
settings_el = doc.settings.element
for el in settings_el.findall(qn("w:evenAndOddHeaders")):
    settings_el.remove(el)

# 末节（致谢）沿用正文的页眉与页脚（页码续接）
last_sectPr = doc.sections[-1]._sectPr
for ref in last_sectPr.findall(qn("w:headerReference")) + last_sectPr.findall(qn("w:footerReference")):
    last_sectPr.remove(ref)

# 末节（致谢）页码续接正文，不重新从 1 开始
last_pgnum = doc.sections[-1]._sectPr.find(qn("w:pgNumType"))
if last_pgnum is not None:
    doc.sections[-1]._sectPr.remove(last_pgnum)

# 模板中 ABSTRACT 一节页码被重置为 I（与中文摘要重复），
# 按模板本意（目录从 III 开始）改为 II，使前置部分罗马数字连续
en_pgnum = doc.sections[2]._sectPr.find(qn("w:pgNumType"))
if en_pgnum is not None:
    en_pgnum.set(qn("w:start"), "2")


def write_page_field(footer, roman=False):
    """把页脚中的静态页码替换为真正的 PAGE 域（模板摘要页遗留的是静态字符 I）。"""
    paras_xml = footer._element.findall(".//" + qn("w:p"))
    if not paras_xml:
        return False
    target = paras_xml[0]
    for child in list(target):
        if child.tag != qn("w:pPr"):
            target.remove(child)
    instr = " PAGE  \\* ROMAN " if roman else " PAGE  \\* MERGEFORMAT "
    for kind, value in (("begin", None), ("instr", instr), ("separate", None), ("text", "I" if roman else "1"), ("end", None)):
        run = OxmlElement("w:r")
        rPr = OxmlElement("w:rPr")
        fonts = OxmlElement("w:rFonts")
        for attr in ("w:ascii", "w:hAnsi", "w:cs"):
            fonts.set(qn(attr), EN_FONT)
        rPr.append(fonts)
        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"), "24")
        rPr.append(sz)
        run.append(rPr)
        if kind == "instr":
            el = OxmlElement("w:instrText")
            el.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            el.text = value
        elif kind == "text":
            el = OxmlElement("w:t")
            el.text = value
        else:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kind)
        run.append(el)
        target.append(run)
    pPr = target.find(qn("w:pPr"))
    if pPr is not None:
        for jc in pPr.findall(qn("w:jc")):
            pPr.remove(jc)
        jc = OxmlElement("w:jc")
        jc.set(qn("w:val"), "center")
        pPr.append(jc)
    return True


write_page_field(doc.sections[1].footer, roman=True)   # 中文摘要 / 英文摘要 I、II
write_page_field(doc.sections[3].footer, roman=True)   # 目录 III、IV

# 修正模板遗留的偶数页页眉
try:
    even0 = doc.sections[0].even_page_header
    if not even0.is_linked_to_previous:
        for para in even0.paragraphs:
            clear_paragraph(para)
    even4 = doc.sections[4].even_page_header
    if not even4.is_linked_to_previous:
        for para in even4.paragraphs:
            if para.runs:
                para.runs[0].text = TITLE_CN_1
                for extra in para.runs[1:]:
                    extra.text = ""
except Exception as exc:  # noqa: BLE001
    print("header fix skipped:", exc)

merge_section_breaks(doc)
OUT.parent.mkdir(parents=True, exist_ok=True)
doc.save(str(OUT))
print("saved:", OUT)
