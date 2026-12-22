"""生成论文示意图（架构图、实体关系图、索引状态机、问答时序图）。"""

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT_PATH = "C:/Windows/Fonts/simhei.ttf"
OUT_DIR = Path(__file__).resolve().parent.parent / "output" / "figs"
OUT_DIR.mkdir(parents=True, exist_ok=True)

INK = (38, 48, 66)
MUTED = (96, 110, 130)
LINE = (118, 136, 160)
FILLS = {
    "blue": (232, 241, 255),
    "green": (230, 246, 236),
    "orange": (255, 243, 224),
    "gray": (243, 245, 249),
    "purple": (240, 236, 255),
}


def font(size):
    return ImageFont.truetype(FONT_PATH, size)


def canvas(w, h):
    img = Image.new("RGB", (w, h), (255, 255, 255))
    return img, ImageDraw.Draw(img)


def tw(d, s, size):
    f = font(size)
    b = d.textbbox((0, 0), s, font=f)
    return b[2] - b[0], b[3] - b[1]


def text_center(d, cx, cy, s, size, fill=INK):
    f = font(size)
    b = d.textbbox((0, 0), s, font=f)
    d.text((cx - (b[2] - b[0]) / 2, cy - (b[3] - b[1]) / 2 - b[1]), s, font=f, fill=fill)


def text_left(d, x, cy, s, size, fill=INK):
    f = font(size)
    b = d.textbbox((0, 0), s, font=f)
    d.text((x, cy - (b[3] - b[1]) / 2 - b[1]), s, font=f, fill=fill)


def box(d, x, y, w, h, label, size=26, fill="blue", sub=None, radius=10):
    d.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=FILLS[fill], outline=LINE, width=3)
    if sub:
        text_center(d, x + w / 2, y + h / 2 - 16, label, size)
        text_center(d, x + w / 2, y + h / 2 + 24, sub, size - 5, MUTED)
    else:
        text_center(d, x + w / 2, y + h / 2, label, size)


def arrow(d, p1, p2, width=3, head=13):
    x1, y1 = p1
    x2, y2 = p2
    d.line([x1, y1, x2, y2], fill=LINE, width=width)
    ang = math.atan2(y2 - y1, x2 - x1)
    for sgn in (0.45, -0.45):
        d.line([x2, y2, x2 - head * math.cos(ang - sgn), y2 - head * math.sin(ang - sgn)], fill=LINE, width=width)


def poly_arrow(d, pts, width=3):
    """折线箭头，只在最后一段画箭头。"""
    for i in range(len(pts) - 2):
        d.line([pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]], fill=LINE, width=width)
    arrow(d, pts[-2], pts[-1], width=width)


def tag(d, x, y, s, size=21, fill=MUTED):
    f = font(size)
    w, h = tw(d, s, size)
    d.rectangle([x - 6, y - 4, x + w + 8, y + h + 12], fill=(255, 255, 255))
    d.text((x, y), s, font=f, fill=fill)


def fig_arch():
    w, h = 2000, 1330
    img, d = canvas(w, h)
    left, right = 60, 1940

    # 表示层
    y = 40
    d.rounded_rectangle([left, y, right, y + 250], radius=16, outline=(202, 214, 230), width=3, fill=(252, 253, 255))
    tag(d, left + 24, y + 14, "表示层", 28, (70, 84, 104))
    bw = 520
    for i, (t, sub) in enumerate([
        ("学生端浏览器", "课程学习 · 智能问答 · 个人知识库"),
        ("教师端浏览器", "课程建设 · 资料上传 · 学情管理"),
        ("管理员端浏览器", "审核 · 用户治理 · 审计"),
    ]):
        box(d, left + 60 + i * (bw + 60), y + 66, bw, 140, t, 30, "blue", sub=sub)

    # 接入层
    y2 = 346
    d.rounded_rectangle([left, y2, right, y2 + 160], radius=16, outline=(202, 214, 230), width=3, fill=(252, 253, 255))
    tag(d, left + 24, y2 + 10, "接入层", 28, (70, 84, 104))
    box(d, 470, y2 + 46, 1140, 86, "Nginx 反向代理（静态资源 · SPA 回退 · /api 转发 · 大文件上传）", 26, "gray")

    # 应用层
    y3 = 562
    d.rounded_rectangle([left, y3, right, y3 + 330], radius=16, outline=(202, 214, 230), width=3, fill=(252, 253, 255))
    tag(d, left + 24, y3 + 10, "应用层", 28, (70, 84, 104))
    text_left(d, 470, y3 + 34, "EduMate API（FastAPI 异步服务 · JWT 鉴权 · RBAC 权限校验 · 统一响应封装）", 24, (60, 72, 92))
    modules = ["认证与权限", "课程与选课", "资料与审核", "个人知识库", "范围化问答", "学习推荐", "审计日志"]
    mw = 355
    for i, m in enumerate(modules):
        col, row = i % 4, i // 4
        box(d, left + 60 + col * (mw + 40), y3 + 92 + row * 110, mw, 80, m, 27, "green")

    # 数据与智能层
    y4 = 980
    d.rounded_rectangle([left, y4, right, y4 + 310], radius=16, outline=(202, 214, 230), width=3, fill=(252, 253, 255))
    tag(d, left + 24, y4 + 10, "数据与智能层", 28, (70, 84, 104))
    items = [
        ("MySQL 8.0", "业务数据持久化", "orange"),
        ("Redis 7", "缓存与健康检查", "orange"),
        ("本地文件存储", "课程/个人资料原文件", "orange"),
        ("智源 RAG 服务", "/v1 API · 向量索引与检索", "purple"),
    ]
    bw2 = 420
    for i, (t, sub, c) in enumerate(items):
        box(d, left + 60 + i * (bw2 + 40), y4 + 70, bw2, 170, t, 30, c, sub=sub)

    # 层间主链路
    arrow(d, (1000, 292), (1000, 344))
    arrow(d, (1000, 508), (1000, 560))
    arrow(d, (1000, 894), (1000, 978))
    # API 与 RAG 双向调用
    arrow(d, (1760, 898), (1760, 1044))
    arrow(d, (1800, 1044), (1800, 898))
    tag(d, 1240, 910, "HTTP /v1 · X-API-Key 鉴权", 22)

    img.save(OUT_DIR / "fig_arch.png")
    print("arch ok")


def fig_er():
    w, h = 2000, 1180
    img, d = canvas(w, h)
    bw, bh = 380, 210
    xs = [60, 540, 1020, 1500]
    ys = [60, 420, 780]

    def ent(col, row, name, fields, fill="blue"):
        x, y = xs[col], ys[row]
        d.rounded_rectangle([x, y, x + bw, y + bh], radius=10, fill=FILLS[fill], outline=LINE, width=3)
        d.rectangle([x + 3, y + 3, x + bw - 3, y + 56], fill=(255, 255, 255))
        d.line([x + 3, y + 56, x + bw - 3, y + 56], fill=LINE, width=3)
        text_center(d, x + bw / 2, y + 30, name, 25)
        for i, fd in enumerate(fields):
            text_left(d, x + 20, y + 84 + i * 32, fd, 20, (76, 90, 110))
        return x, y

    ent(0, 0, "roles 角色", ["PK id", "name  admin/teacher/student", "FK 关联 permissions"])
    ent(1, 0, "users 用户", ["PK id", "username / password_hash", "role_id / status / token_version"])
    ent(2, 0, "audit_logs 审计日志", ["PK id", "actor_id / action / status", "target / detail(JSON) / ip"])
    ent(3, 0, "qa_records 问答记录", ["PK id", "user_id / scope / question", "answer / references(JSON)", "status / latency_ms"])

    ent(0, 1, "course_enrollments 选课", ["PK id", "course_id + student_id（唯一）", "source  invite_code/teacher_add", "is_active"])
    ent(1, 1, "courses 课程", ["PK id", "title / intro / teacher_id", "status  draft/pending/approved", "invite_code / rag_group_id"])
    ent(2, 1, "chapters 章节", ["PK id", "course_id / title / sort", "description"])
    ent(3, 1, "knowledges 知识点", ["PK id", "chapter_id / title / level", "sort"])

    ent(0, 2, "knowledge_bases 知识库", ["PK id", "owner_id → users", "name / is_default", "rag_group_id"])
    ent(1, 2, "materials 资料", ["PK id", "scope  course/personal", "course_id / chapter_id", "knowledge_base_id / owner_id", "status / index_status"])
    ent(2, 2, "material_views 浏览记录", ["PK id", "user_id + material_id（唯一）", "viewed_at"])

    # 关系
    arrow(d, (xs[0] + bw, ys[0] + 105), (xs[1], ys[0] + 105))
    tag(d, xs[0] + bw + 18, ys[0] + 60, "1 : n")
    arrow(d, (xs[1] + bw, ys[0] + 105), (xs[2], ys[0] + 105))
    tag(d, xs[1] + bw + 18, ys[0] + 60, "1 : n")
    arrow(d, (xs[2] + bw, ys[0] + 105), (xs[3], ys[0] + 105))
    tag(d, xs[2] + bw + 18, ys[0] + 60, "1 : n")

    arrow(d, (xs[1] + bw / 2, ys[0] + bh), (xs[1] + bw / 2, ys[1]))
    tag(d, xs[1] + bw / 2 + 14, ys[0] + bh + 40, "teacher_id  1 : n")

    arrow(d, (xs[1] + bw, ys[1] + 105), (xs[2], ys[1] + 105))
    tag(d, xs[1] + bw + 18, ys[1] + 60, "1 : n")
    arrow(d, (xs[2] + bw, ys[1] + 105), (xs[3], ys[1] + 105))
    tag(d, xs[2] + bw + 18, ys[1] + 60, "1 : n")
    arrow(d, (xs[1], ys[1] + 105), (xs[0] + bw, ys[1] + 105))
    tag(d, xs[0] + bw + 8, ys[1] + 60, "1 : n")

    # chapters -> materials 折线
    poly_arrow(d, [(xs[2] + 120, ys[1] + bh), (xs[2] + 120, 725), (xs[1] + 220, 725), (xs[1] + 220, ys[2])])
    tag(d, xs[1] + 240, 686, "chapter_id")

    arrow(d, (xs[0] + bw, ys[2] + 105), (xs[1], ys[2] + 105))
    tag(d, xs[0] + bw + 8, ys[2] + 60, "1 : n")
    arrow(d, (xs[1] + bw, ys[2] + 105), (xs[2], ys[2] + 105))
    tag(d, xs[1] + bw + 8, ys[2] + 60, "1 : n")

    img.save(OUT_DIR / "fig_er.png")
    print("er ok")


def fig_state():
    w, h = 1960, 780
    img, d = canvas(w, h)
    box(d, 60, 320, 330, 120, "pending 待审核", 27, "orange")
    box(d, 560, 320, 330, 120, "approved 已通过", 27, "green")
    box(d, 1060, 320, 330, 120, "indexing 索引中", 27, "blue")
    box(d, 1560, 320, 330, 120, "indexed 已索引", 27, "green")
    box(d, 1060, 590, 330, 110, "failed 索引失败", 27, "gray")
    box(d, 60, 90, 330, 110, "rejected 已驳回", 27, "gray")

    arrow(d, (390, 380), (560, 380))
    tag(d, 425, 404, "审核通过", 20)
    arrow(d, (890, 380), (1060, 380))
    tag(d, 918, 404, "触发索引", 20)
    arrow(d, (1390, 380), (1560, 380))
    tag(d, 1420, 404, "成功", 20)

    arrow(d, (1150, 440), (1150, 590))
    tag(d, 1166, 486, "异常", 20)
    arrow(d, (1290, 590), (1290, 440))
    tag(d, 1306, 486, "重试", 20)

    arrow(d, (225, 320), (225, 200))
    tag(d, 240, 242, "驳回并填写意见", 20)

    img.save(OUT_DIR / "fig_state.png")
    print("state ok")


def fig_seq():
    w, h = 1900, 1010
    img, d = canvas(w, h)
    names = ["学生", "前端页面", "EduMate API", "MySQL", "RAG 服务"]
    xs = [150, 530, 910, 1290, 1670]
    top = 40
    for x, n in zip(xs, names):
        box(d, x - 110, top, 220, 76, n, 25, "blue")
        d.line([x, top + 76, x, 960], fill=LINE, width=2)

    steps = [
        (0, 1, "选择课程 / 知识库并提交问题"),
        (1, 2, "POST /api/v1/qa/ask（JWT）"),
        (2, 3, "校验选课关系与知识库归属"),
        (2, 4, "POST /v1/rag/ask（group_ids）"),
        (4, 2, "answer + sources"),
        (2, 3, "引用回映射并写入 qa_records"),
        (2, 1, "answer + references + status"),
        (1, 0, "渲染答案并折叠展示引用"),
    ]
    y = 200
    for i, (a, b, s) in enumerate(steps):
        x1, x2 = xs[a], xs[b]
        arrow(d, (x1, y), (x2, y))
        tag(d, min(x1, x2) + 30, y - 40, f"{i + 1}. {s}", 22)
        y += 92

    img.save(OUT_DIR / "fig_seq.png")
    print("seq ok")


if __name__ == "__main__":
    fig_arch()
    fig_er()
    fig_state()
    fig_seq()
