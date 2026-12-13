# -*- coding: utf-8 -*-
"""V-哲学心理 · 云端日更：选题 → 两篇文章 → 排版/复制页/封面 → 归档 → 邮件备份。

环境变量（GitHub Secrets）：
  LLM_API_KEY / LLM_BASE_URL / LLM_MODEL
  QQ_MAIL_ADDR / QQ_MAIL_AUTH_CODE
"""
import datetime as dt
import json
import os
import re
import sys
import traceback

import feeds
import imagery
import notify
import render
import writer

TZ = dt.timezone(dt.timedelta(hours=8))
ROOT = os.path.dirname(os.path.abspath(__file__))
ARCHIVE = os.path.join(ROOT, "archive")


def slug(title, n=14):
    s = re.sub(r"[^\u4e00-\u9fa5A-Za-z0-9]", "", title or "")
    return s[:n] or "未命名"


def channel_block(line_key, a):
    if line_key == "A":
        return [
            ("建议位次", "公众号头条"),
            ("内容形态", "图文 800–1200 字"),
            ("首发渠道", "公众号（07:30–09:00 或 20:00–22:00）"),
            ("二次分发", "小红书金句卡 3:4 长图（首图放最扎心一句）→ 视频号/抖音口播 60–90 秒"),
            ("私域", "朋友圈 2 行转发文案 + 1 句提问，一天最多 1 次"),
            ("改写要点", a.get("channel_hint", "")),
        ]
    return [
        ("建议位次", "公众号次条（A 篇为头条时）"),
        ("内容形态", "图文 + 可执行清单"),
        ("首发渠道", "公众号（07:30–09:00 或 20:00–22:00）"),
        ("二次分发", "小红书 5–7 页干货长图 → 知乎问答（把正文改成「为什么我…」式提问）"),
        ("私域", "清单图 + 一句「要不要我整理模板」，不做付费引流"),
        ("改写要点", a.get("channel_hint", "")),
    ]


def score_table(cands):
    rows = ["| 候选选题 | 来源 | 共鸣 | 落地 | 传播 | 时效 | 差异 | 总分 |",
            "|---|---|---|---|---|---|---|---|"]
    for c in cands:
        s = c.get("scores", {})
        rows.append("| %s | %s | %s | %s | %s | %s | %s | **%s** |" % (
            c.get("topic", ""), c.get("source", ""),
            s.get("共鸣", ""), s.get("落地", ""), s.get("传播", ""),
            s.get("时效", ""), s.get("差异", ""), c.get("total", "")))
    return "\n".join(rows)


def main():
    today = dt.datetime.now(TZ).strftime("%Y-%m-%d")
    day_dir = os.path.join(ARCHIVE, today)
    os.makedirs(day_dir, exist_ok=True)
    # 同一天重跑时清掉旧产物，避免多批混在一起
    for name in os.listdir(day_dir):
        if name.rsplit(".", 1)[-1].lower() in ("md", "html", "txt", "png", "jpg"):
            try:
                os.remove(os.path.join(day_dir, name))
            except OSError:
                pass

    print("[1/6] 抓热点 …")
    topics = feeds.fetch_hot()
    print("      抓到 %d 条" % len(topics))

    print("[2/6] 选题与打分 …")
    sel = writer.select_topics(today, topics)
    chosen = sel["chosen"]
    ca, cb = chosen["A"], chosen["B"]
    print("      A: %s ｜ B: %s" % (ca.get("topic"), cb.get("topic")))

    print("[3/6] 写两篇 …")
    arts = {}
    for key, item, line in (("A", ca, writer.LINE_A), ("B", cb, writer.LINE_B)):
        a = writer.write_article(today, item, line)
        wc = writer.word_count(a)
        a["_wc"] = wc
        arts[key] = a
        print("      %s 《%s》 %d 字" % (key, a["title"], wc))

    print("[4/6] 渲染排版稿 / 复制页 / 封面 …")
    files = []
    for key in ("A", "B"):
        a = arts[key]
        tag = "%s · 主线 %s" % (today, key)
        body = render.article_html(a, tag)
        md = render.article_md(a, {
            "主线": writer.LINE_A["name"] if key == "A" else writer.LINE_B["name"],
            "选题": chosen[key].get("topic", ""),
            "字数": a["_wc"],
            "生成日": today,
        })
        base = "%s-%s-%s" % (today, key, slug(a["title"]))
        html_name = base + ".html"
        md_name = base + ".md"
        copy_name = base + "-复制页.html"
        txt_name = base + "-手机版.txt"
        txt = render.phone_text(a, "%s · 主线 %s · %s" % (today, key,
                                                          writer.LINE_A["name"] if key == "A" else writer.LINE_B["name"]))

        cover, square = imagery.make_pair(seed=abs(hash(base)) % 100000)
        cover_name = "cover-%s-%s.png" % (today, key)
        square_name = "cover-%s-%s-square.png" % (today, key)

        page = render.copy_page(
            body, a["title"], a.get("digest", ""),
            '<div><b>首条封面 2.35:1</b></div><img src="%s" alt="cover">'
            '<div style="margin:6px 0 10px;"><a href="%s" download>下载该封面</a></div>'
            '<div><b>次条封面 1:1</b></div><img src="%s" alt="cover-square" style="max-width:220px;">'
            '<div style="margin:6px 0 2px;"><a href="%s" download>下载该封面</a></div>'
            % (cover_name, cover_name, square_name, square_name),
        )

        for name, data in ((md_name, md.encode("utf-8")), (html_name, body.encode("utf-8")),
                           (copy_name, page.encode("utf-8")), (txt_name, txt.encode("utf-8")),
                           (cover_name, cover), (square_name, square)):
            with open(os.path.join(day_dir, name), "wb") as f:
                f.write(data)
            files.append((name, data))

    print("[5/6] 写日志 …")
    log = ["# %s · 任务日志" % today, "",
           "## 一、选题来源", "",
           "- 热点抓取：%d 条（36氪 / 澎湃 / 少数派 / 界面 / 中新网 / 虎嗅 / 微博 / 知乎，多源容错）" % len(topics),
           ""]
    for key, line in (("A", writer.LINE_A), ("B", writer.LINE_B)):
        log += ["## %s 线 · %s" % (key, line["name"]), "", score_table(sel.get(key, [])), "",
                "**采纳**：%s" % chosen[key].get("topic", ""), "",
                "**切口**：%s" % chosen[key].get("angle", ""), "",
                "**理由**：%s" % chosen[key].get("why", ""), "",
                "**成稿**：《%s》 %d 字（重写 %d 次）" % (arts[key]["title"], arts[key]["_wc"],
                                                        arts[key].get("_attempts", 1) - 1), ""]
        if not (860 <= arts[key]["_wc"] <= 1300):
            log.append("> ⚠️ 字数偏离目标区间（800–1200），回来发布前建议人工收一遍。")
            log.append("")
        log += ["### 投放建议", "", "| 项目 | 建议 |", "|---|---|"]
        for k, v in channel_block(key, arts[key]):
            log.append("| %s | %s |" % (k, v))
        log.append("")
    log += ["## 待人工完成（手机）", "",
            "1. 手机打开本邮件，长按 A 篇正文 → 全选复制 → 粘到「公众号助手」；标题、摘要分别复制；",
            "2. B 篇同理，作为次条；",
            "3. 封面：在手机文件 App 里解压附件 ZIP，取 `cover-*.png`（2.35:1 首条）与 `-square.png`（1:1 次条）上传；",
            "4. 小标题加粗可选，不加也能读；",
            "",
            "## 待人工完成（回来后）", "",
            "1. 解压 ZIP 到 `D:/公众号/V-哲学心理/articles/` 与 `assets/`；",
            "2. 打开 `-复制页.html` 点「复制正文」，粘到后台，样式最完整；",
            "3. 按投放建议做小红书/口播的二次分发。", ""]
    log_bytes = "\n".join(log).encode("utf-8")
    with open(os.path.join(day_dir, "%s-任务日志.md" % today), "wb") as f:
        f.write(log_bytes)
    files.append(("%s-任务日志.md" % today, log_bytes))
    # 复制页要能引用封面，封面已同目录 → 路径正确

    print("[6/6] 打包并发送邮件 …")
    zips, info = notify.build_zip(files)
    subject = "【哲学心理备份】%s｜两篇（A 情绪 / B 职场）" % today
    txt_a = render.phone_text(arts["A"], "A · %s" % writer.LINE_A["name"])
    txt_b = render.phone_text(arts["B"], "B · %s" % writer.LINE_B["name"])
    body = ("<div style=\"font-family:-apple-system,'PingFang SC',sans-serif;font-size:14px;line-height:1.9;color:#333;\">"
            "<p><b>V-哲学心理 · %s</b>　A %d 字 ／ B %d 字</p>"
            "<p>手机发布：长按下面正文 → 全选复制 → 粘到「公众号助手」；标题、摘要各自单独复制。</p>"
            "<p style=\"color:#888;\">小标题（01／02…）粘过去后可手动加粗，不加也能读。</p>"
            "<hr><p><b>A 篇 · 头条</b></p>"
            "<div style=\"white-space:pre-wrap;font-size:15px;line-height:1.95;\">%s</div>"
            "<hr><p><b>B 篇 · 次条</b></p>"
            "<div style=\"white-space:pre-wrap;font-size:15px;line-height:1.95;\">%s</div>"
            "<hr><p style=\"color:#888;\">附件 %d 个 ZIP：.md、公众号排版 .html、一键复制页、手机版 .txt、封面 2.35:1 与 1:1、任务日志。</p>"
            "</div>") % (today, arts["A"]["_wc"], arts["B"]["_wc"],
                         render.esc(txt_a), render.esc(txt_b), len(zips))
    attachments = [("哲学心理-%s-%d.zip" % (today, i + 1), z) for i, z in enumerate(zips)]
    addr = notify.send_mail(subject, body, attachments)
    print("      已发送 → %s（%d 封）" % (addr, len(zips)))
    print("完成：%s" % day_dir)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        tb = traceback.format_exc()
        print(tb)
        err = os.environ.get("QQ_MAIL_AUTH_CODE", "")
        if err:
            try:
                notify.send_mail(
                    "【哲学心理备份】今日任务失败",
                    "<p>云端日更执行失败，需人工检查。</p><pre style=\"font-size:12px;\">%s</pre>"
                    % tb.replace("<", "&lt;"),
                    [],
                )
            except Exception:
                pass
        sys.exit(1)
