"""生成论文示意图（紧凑版，适配 14cm 版面宽度）。

画布宽度控制在 1060 px 左右，保证插入 Word 后图内文字约 7~9 pt。
"""

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT_PATH = "C:/Windows/Fonts/simhei.ttf"
OUT_DIR = Path(__file__).resolve().parent.parent / "output" / "figs"
OUT_DIR.mkdir(parents=True, exist_ok=True)

INK = (36, 44, 60)
MUTED = (92, 106, 126)
LINE = (112, 130, 154)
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


def text_center(d, cx, cy, s, size, fill=INK):
    f = font(size)
    b = d.textbbox((0, 0), s, font=f)
    d.text((cx - (b[2] - b[0]) / 2, cy - (b[3] - b[1]) / 2 - b[1]), s, font=f, fill=fill)


def text_left(d, x, cy, s, size, fill=INK):
    f = font(size)
    b = d.textbbox((0, 0), s, font=f)
    d.text((x, cy - (b[3] - b[1]) / 2 - b[1]), s, font=f, fill=fill)


def box(d, x, y, w, h, label, size=20, fill="blue", sub=None, radius=8):
    d.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=FILLS[fill], outline=LINE, width=2)
    if sub:
        text_center(d, x + w / 2, y + h / 2 - 11, label, size)
        text_center(d, x + w / 2, y + h / 2 + 13, sub, size - 4, MUTED)
    else:
        text_center(d, x + w / 2, y + h / 2, label, size)


def arrow(d, p1, p2, width=2, head=9):
    x1, y1 = p1
    x2, y2 = p2
    d.line([x1, y1, x2, y2], fill=LINE, width=width)
    ang = math.atan2(y2 - y1, x2 - x1)
    for sgn in (0.45, -0.45):
        d.line([x2, y2, x2 - head * math.cos(ang - sgn), y2 - head * math.sin(ang - sgn)], fill=LINE, width=width)


def poly_arrow(d, pts, width=2):
    for i in range(len(pts) - 2):
        d.line([pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]], fill=LINE, width=width)
    arrow(d, pts[-2], pts[-1], width=width)


def tag(d, x, y, s, size=14, fill=MUTED):
    f = font(size)
    b = d.textbbox((0, 0), s, font=f)
    d.rectangle([x - 3, y - 2, x + (b[2] - b[0]) + 4, y + (b[3] - b[1]) + 8], fill=(255, 255, 255))
    d.text((x, y), s, font=f, fill=fill)



def tag_center(d, cx, y, s, size=14, fill=MUTED):
    f = font(size)
    b = d.textbbox((0, 0), s, font=f)
    wd = b[2] - b[0]
    ht = b[3] - b[1]
    d.rectangle([cx - wd / 2 - 4, y - 2, cx + wd / 2 + 4, y + ht + 8], fill=(255, 255, 255))
    d.text((cx - wd / 2, y - b[1]), s, font=f, fill=fill)


def fig_arch():
    w, h = 1060, 780
    img, d = canvas(w, h)
    left, right = 30, 1030

    # 表示层
    y = 20
    d.rounded_rectangle([left, y, right, y + 140], radius=10, outline=(203, 214, 230), width=2, fill=(252, 253, 255))
    tag(d, left + 12, y + 4, "表示层", 16, (66, 80, 100))
    for i, t in enumerate(["学生端浏览器", "教师端浏览器", "管理员端浏览器"]):
        box(d, left + 25 + i * 325, y + 30, 285, 74, t, 20, "blue")
    tag(d, left + 25, y + 112, "Vue 3 单页应用 · Element Plus · Pinia · Vue Router", 13)

    # 接入层
    y2 = 195
    d.rounded_rectangle([left, y2, right, y2 + 95], radius=10, outline=(203, 214, 230), width=2, fill=(252, 253, 255))
    tag(d, left + 12, y2 + 4, "接入层", 16, (66, 80, 100))
    box(d, 245, y2 + 32, 570, 48, "Nginx 反向代理 · 静态资源 · SPA 回退 · /api 转发", 18, "gray")

    # 应用层
    y3 = 325
    d.rounded_rectangle([left, y3, right, y3 + 225], radius=10, outline=(203, 214, 230), width=2, fill=(252, 253, 255))
    tag(d, left + 12, y3 + 4, "应用层", 16, (66, 80, 100))
    tag(d, 205, y3 + 6, "EduMate API（FastAPI · JWT 鉴权 · RBAC 权限校验）", 14, (58, 70, 90))
    modules = ["认证与权限", "课程与选课", "资料与审核", "个人知识库", "范围化问答", "学习推荐", "审计日志"]
    mw = 225
    for i, m in enumerate(modules):
        col, row = i % 4, i // 4
        box(d, left + 25 + col * (mw + 30), y3 + 48 + row * 78, mw, 60, m, 19, "green")

    # 数据与智能层
    y4 = 590
    d.rounded_rectangle([left, y4, right, y4 + 175], radius=10, outline=(203, 214, 230), width=2, fill=(252, 253, 255))
    tag(d, left + 12, y4 + 4, "数据与智能层", 16, (66, 80, 100))
    items = [("MySQL 8.0", "业务数据", "orange"), ("Redis 7", "缓存", "orange"),
             ("文件存储", "资料原文件", "orange"), ("RAG 服务", "/v1 接口", "purple")]
    bw = 225
    for i, (t, sub, c) in enumerate(items):
        box(d, left + 25 + i * (bw + 30), y4 + 44, bw, 105, t, 19, c, sub=sub)

    arrow(d, (530, 160), (530, 195))
    arrow(d, (530, 290), (530, 325))
    arrow(d, (530, 550), (530, 590))
    arrow(d, (890, 578), (890, 552))
    arrow(d, (925, 552), (925, 578))
    tag(d, 560, 556, "HTTP /v1 · X-API-Key", 13)

    img.save(OUT_DIR / "fig_arch.png")
    print("arch ok")


def fig_er():
    w, h = 1060, 850
    img, d = canvas(w, h)
    bw, bh = 300, 155
    xs = [20, 380, 740]
    ys = [20, 290, 560]

    def ent(col, row, name, fields, fill="blue"):
        x, y = xs[col], ys[row]
        d.rounded_rectangle([x, y, x + bw, y + bh], radius=6, fill=FILLS[fill], outline=LINE, width=2)
        d.rectangle([x + 2, y + 2, x + bw - 2, y + 34], fill=(255, 255, 255))
        d.line([x + 2, y + 34, x + bw - 2, y + 34], fill=LINE, width=2)
        text_center(d, x + bw / 2, y + 18, name, 17)
        for i, fd in enumerate(fields):
            text_left(d, x + 12, y + 54 + i * 26, fd, 16, (72, 86, 106))

    ent(0, 0, "roles 角色", ["PK id", "name  角色名", "FK permissions"])
    ent(1, 0, "users 用户", ["PK id / username", "role_id / status", "token_version"])
    ent(2, 0, "qa_records 问答记录", ["PK id / user_id", "scope / question", "answer / status"])

    ent(0, 1, "courses 课程", ["PK id / title", "teacher_id / status", "invite_code"])
    ent(1, 1, "chapters 章节", ["PK id / course_id", "title / sort", "description"])
    ent(2, 1, "knowledges 知识点", ["PK id / chapter_id", "title / level", "sort"])

    ent(0, 2, "course_enrollments 选课", ["PK id", "course_id + student_id", "source / is_active"])
    ent(1, 2, "materials 资料", ["PK id / scope", "course_id / chapter_id", "owner_id / index_status"])
    ent(2, 2, "knowledge_bases 知识库", ["PK id / owner_id", "name / is_default", "rag_group_id"])

    def rel_h(row, c_from, label="1:n"):
        x1 = xs[c_from] + bw
        x2 = xs[c_from + 1]
        arrow(d, (x1, ys[row] + 78), (x2, ys[row] + 78))
        tag(d, x1 + 18, ys[row] + 50, label, 13)

    rel_h(0, 0)
    rel_h(0, 1)
    rel_h(1, 0)
    rel_h(1, 1)

    # users -> courses（教师归属）
    poly_arrow(d, [(xs[1] + 150, ys[0] + bh), (xs[1] + 150, ys[1] - 62), (xs[0] + 150, ys[1] - 62), (xs[0] + 150, ys[1])])
    tag(d, xs[0] + 162, ys[1] - 86, "teacher_id  1:n", 13)

    # courses -> 选课，chapters -> materials（纵向）
    arrow(d, (xs[0] + 150, ys[1] + bh), (xs[0] + 150, ys[2]))
    tag(d, xs[0] + 162, ys[1] + bh + 16, "1:n", 13)
    arrow(d, (xs[1] + 150, ys[1] + bh), (xs[1] + 150, ys[2]))
    tag(d, xs[1] + 162, ys[1] + bh + 16, "chapter_id", 13)

    # 知识库 -> 资料（从下方绕行，避免穿越方框）
    poly_arrow(d, [(xs[2] + 150, ys[2] + bh), (xs[2] + 150, ys[2] + bh + 40),
                   (xs[1] + 150, ys[2] + bh + 40), (xs[1] + 150, ys[2] + bh)])
    tag(d, xs[1] + 170, ys[2] + bh + 14, "1:n  知识库资料", 13)

    img.save(OUT_DIR / "fig_er.png")
    print("er ok")


def fig_state():
    w, h = 1060, 420
    img, d = canvas(w, h)
    bw, bh = 195, 80
    y = 175
    box(d, 25, y, bw, bh, "pending 待审核", 18, "orange")
    box(d, 300, y, bw, bh, "approved 已通过", 18, "green")
    box(d, 575, y, bw, bh, "indexing 索引中", 18, "blue")
    box(d, 845, y, bw, bh, "indexed 已索引", 18, "green")
    box(d, 575, 315, bw, 72, "failed 索引失败", 18, "gray")
    box(d, 25, 40, bw, 72, "rejected 已驳回", 18, "gray")

    arrow(d, (220, y + 40), (300, y + 40))
    tag(d, 226, y + 48, "审核通过", 13)
    arrow(d, (495, y + 40), (575, y + 40))
    tag(d, 503, y + 48, "触发索引", 13)
    arrow(d, (770, y + 40), (845, y + 40))
    tag(d, 778, y + 48, "成功", 13)

    arrow(d, (640, y + bh), (640, 315))
    tag(d, 590, 268, "异常", 13)
    arrow(d, (700, 315), (700, y + bh))
    tag(d, 712, 268, "重试", 13)

    arrow(d, (122, y), (122, 112))
    tag(d, 132, 132, "驳回并填写意见", 13)

    img.save(OUT_DIR / "fig_state.png")
    print("state ok")


def fig_seq():
    w, h = 1060, 560
    img, d = canvas(w, h)
    names = ["学生", "前端页面", "EduMate API", "MySQL", "RAG 服务"]
    xs = [95, 310, 525, 745, 955]
    top = 20
    for x, n in zip(xs, names):
        box(d, x - 78, top, 156, 48, n, 17, "blue")
        d.line([x, top + 48, x, 528], fill=LINE, width=2)

    steps = [
        (0, 1, "提交问题"),
        (1, 2, "POST /qa/ask"),
        (2, 3, "校验权限与范围"),
        (2, 4, "POST /v1/rag/ask"),
        (4, 2, "answer + sources"),
        (2, 3, "写入问答记录"),
        (2, 1, "返回答案与引用"),
        (1, 0, "渲染并展示"),
    ]
    y = 116
    for i, (a, b, s) in enumerate(steps):
        x1, x2 = xs[a], xs[b]
        cx = (x1 + x2) / 2
        arrow(d, (x1, y), (x2, y))
        tag_center(d, cx, y - 30, f"{i + 1}. {s}", 17)
        y += 52

    img.save(OUT_DIR / "fig_seq.png")
    print("seq ok")


if __name__ == "__main__":
    fig_arch()
    fig_er()
    fig_state()
    fig_seq()
