# -*- coding: utf-8 -*-
"""渲染：公众号内联样式 HTML、Markdown 稿、一键复制页。"""
from html import escape

BASE_BG = "#fbfaf8"
TEXT = "#2e2e2e"
MUTED = "#8a8580"
MAIN = "#3d5a57"
ACCENT = "#c9724f"

FONT = "-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif"


def esc(s):
    return escape(str(s or ""), quote=False)


def article_html(a, tag=""):
    out = []
    out.append(
        '<section style="background-color:%s;padding:22px 18px;font-family:%s;'
        'font-size:16px;line-height:1.9;color:%s;letter-spacing:0.5px;">' % (BASE_BG, FONT, TEXT)
    )
    out.append(
        '<p style="margin:0 0 18px;color:%s;font-size:13px;letter-spacing:1px;">%s</p>'
        % (MUTED, esc(tag))
    )
    out.append('<p style="margin:0 0 22px;">%s</p>' % esc(a["lead"]))

    for i, sec in enumerate(a.get("sections", []), 1):
        out.append(
            '<p style="margin:26px 0 10px;font-size:17px;font-weight:700;color:%s;">'
            '<span style="color:%s;font-size:14px;letter-spacing:1px;">%02d</span>　%s</p>'
            % (MAIN, ACCENT, i, esc(sec.get("h", "")))
        )
        for p in sec.get("paras", []):
            out.append('<p style="margin:0 0 14px;">%s</p>' % esc(p))

    if a.get("quote"):
        out.append(
            '<p style="margin:24px 0;padding:14px 16px;border-left:3px solid %s;'
            'background-color:#f4f1ec;color:%s;font-size:17px;font-weight:600;">%s</p>'
            % (ACCENT, MAIN, esc(a["quote"]))
        )

    items = a.get("checklist") or []
    if items:
        out.append(
            '<p style="margin:28px 0 10px;font-size:16px;font-weight:700;color:%s;'
            'border-bottom:1px solid #e4e0d9;padding-bottom:8px;">今天／这周可以照着做的</p>' % MAIN
        )
        for n, it in enumerate(items, 1):
            out.append(
                '<p style="margin:0 0 10px;padding-left:26px;text-indent:-26px;">'
                '<span style="color:%s;font-weight:700;">%d.</span>　%s</p>'
                % (ACCENT, n, esc(it))
            )

    out.append('<p style="margin:26px 0 6px;">%s</p>' % esc(a.get("closing", "")))
    out.append(
        '<p style="margin:24px 0 0;color:%s;font-size:13px;letter-spacing:1px;">· 　· 　·</p>' % MUTED
    )
    out.append(
        '<p style="margin:10px 0 0;color:%s;font-size:13px;">'
        '这里不教你怎么活，只陪你把今天过完。</p>' % MUTED
    )
    out.append("</section>")
    return "".join(out)


def article_md(a, meta):
    lines = ["# " + a["title"], "", "> " + a.get("digest", ""), "", a["lead"], ""]
    for i, sec in enumerate(a.get("sections", []), 1):
        lines.append("## %02d %s" % (i, sec.get("h", "")))
        lines.append("")
        for p in sec.get("paras", []):
            lines.append(p)
            lines.append("")
    if a.get("quote"):
        lines += ["> " + a["quote"], ""]
    if a.get("checklist"):
        lines.append("### 今天／这周可以照着做的")
        lines.append("")
        for n, it in enumerate(a["checklist"], 1):
            lines.append("%d. %s" % (n, it))
        lines.append("")
    lines += [a.get("closing", ""), "", "---", ""]
    for k, v in meta.items():
        lines.append("- **%s**：%s" % (k, v))
    return "\n".join(lines)


def phone_text(a, tag=""):
    """手机发布用纯文本：分段、空行，粘进公众号助手即可（小标题可手动加粗）。"""
    L = []
    if tag:
        L += ["——%s——" % tag, ""]
    L += ["【标题】" + a.get("title", ""), "【摘要】" + a.get("digest", ""), ""]
    L.append(a.get("lead", ""))
    for i, sec in enumerate(a.get("sections", []), 1):
        L += ["", "%02d %s" % (i, sec.get("h", "")), ""]
        for p in sec.get("paras", []):
            L += [p, ""]
    if a.get("quote"):
        L += ["「%s」" % a["quote"], ""]
    if a.get("checklist"):
        L.append("今天／这周可以照着做的：")
        L += ["%d. %s" % (n, it) for n, it in enumerate(a["checklist"], 1)]
        L.append("")
    L += [a.get("closing", ""), "", "这里不教你怎么活，只陪你把今天过完。"]
    return "\n".join(L)


PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>复制页 · __TITLE__</title>
<style>
  body { margin:0; background:#eef0f3; font-family:-apple-system,'PingFang SC','Microsoft YaHei',sans-serif; }
  #bar { position:sticky; top:0; z-index:9; background:#fff; border-bottom:1px solid #e3e6ea;
         padding:12px 16px; display:flex; flex-wrap:wrap; gap:10px; align-items:center; }
  #bar button { padding:10px 18px; font-size:15px; border:0; border-radius:6px; cursor:pointer;
                background:#3d5a57; color:#fff; }
  #bar button.alt { background:#fff; color:#3d5a57; border:1px solid #c9d3d1; }
  #bar .hint { font-size:13px; color:#7b8794; }
  #toast { position:fixed; left:50%; bottom:36px; transform:translateX(-50%); background:#1f2a29; color:#fff;
           padding:10px 18px; border-radius:6px; font-size:14px; opacity:0; transition:.25s; pointer-events:none; }
  #toast.show { opacity:1; }
  #meta { max-width:680px; margin:18px auto 0; background:#fff; border-radius:8px; padding:16px 20px; font-size:14px; color:#48525c; }
  #meta img { max-width:100%; border-radius:4px; margin-top:8px; }
  #stage { max-width:680px; margin:16px auto 60px; background:#fff; border-radius:8px; padding:24px 22px; }
</style>
</head>
<body>
<div id="bar">
  <button onclick="copyNode(document.getElementById('article'),'正文')">① 复制正文</button>
  <button class="alt" onclick="copyNode(document.getElementById('titleText'),'标题')">复制标题</button>
  <button class="alt" onclick="copyNode(document.getElementById('digestText'),'摘要')">复制摘要</button>
  <span class="hint">公众号后台新建图文 → 正文区 Ctrl+V；封面手动上传下方图片</span>
</div>
<div id="meta">
  <div><b>标题</b>（__TLEN__ 字符）</div>
  <div id="titleText" style="margin:4px 0 12px;">__TITLE__</div>
  <div><b>摘要</b>（__DLEN__ 字符）</div>
  <div id="digestText" style="margin:4px 0 12px;">__DIGEST__</div>
  __COVERS__
</div>
<div id="stage"><div id="article">
__BODY__
</div></div>
<div id="toast"></div>
<script>
function toast(m){var t=document.getElementById('toast');t.textContent=m;t.className='show';setTimeout(function(){t.className='';},2200);}
function copyNode(el,label){var r=document.createRange();r.selectNodeContents(el);var s=window.getSelection();s.removeAllRanges();s.addRange(r);var ok=false;try{ok=document.execCommand('copy');}catch(e){ok=false;}s.removeAllRanges();toast(ok?label+'已复制':'复制失败，请手动 Ctrl+A / Ctrl+C');}
</script>
</body>
</html>
"""


def copy_page(body, title, digest, cover_block=""):
    return (PAGE
            .replace("__TITLE__", esc(title))
            .replace("__TLEN__", str(len(title)))
            .replace("__DIGEST__", esc(digest))
            .replace("__DLEN__", str(len(digest)))
            .replace("__COVERS__", cover_block)
            .replace("__BODY__", body))
