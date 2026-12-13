# -*- coding: utf-8 -*-
"""本地自检：用假数据跑渲染 + 封面 + 打包，不调模型、不发信。
用法：python selftest.py  → 产物在 out/ 下
"""
import os

import imagery
import notify
import render

DEMO = {
    "title": "你不是懒，你是被「必须有用」这四个字压住了",
    "digest": "周日晚上就开始焦虑周一，不是你不努力，是你一直在给自己记账。",
    "lead": "周日晚上八点，我坐在沙发上刷手机。屏幕上是别人的旅行、别人的加班打卡、别人的副业收入。我把手机扣在腿上，心里冒出一句：我这一周，好像什么也没做成。",
    "sections": [
        {"h": "你不是懒，你在还债", "paras": [
            "有个词叫「有用焦虑」。说的是人一旦闲下来，就觉得自己在欠着什么。",
            "这不是懒。懒的人不会在休息的时候心慌。心慌的人，其实一直在加班，只是加在心里。",
        ]},
        {"h": "为什么越休息越累", "paras": [
            "因为你休息的时候，脑子里还在跑另一套账：今天该看的书没看，该回的邮件没回，该学的东西没学。",
            "身体停下来了，账没停。所以你不是在休息，你是在带薪焦虑。",
        ]},
        {"h": "把「有用」换成「有感觉」", "paras": [
            "试一次：接下来半小时，只做一件没有产出的事——散步、发呆、把一杯茶喝完。",
            "不要拍照，不要发朋友圈，不要告诉任何人。做完之后，只问自己一句：刚才那半小时，我感觉怎么样？",
        ]},
    ],
    "checklist": [
        "今晚睡前，写下三件「今天做过但没什么用」的事，比如好好吃了一顿饭、听完了整张专辑、陪猫坐了十分钟。",
        "明天中午，给自己 15 分钟不带手机的散步，只走不刷。",
        "把这周最让你心慌的那件事，写成一句话，贴在你每天都会看到的地方——先承认它，再谈解决。",
    ],
    "quote": "你不是不够努力，你只是把自己当成了工具。",
    "closing": "今天不用变得更好。今天只要坐下来，把那杯茶喝完。",
    "channel_hint": "保留「周日晚上八点」这个场景开头和金句卡，清单换成 3 张手写体长图。",
}

if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
    os.makedirs(out, exist_ok=True)

    body = render.article_html(DEMO, "2026-12-14 · 主线 A")
    open(os.path.join(out, "demo-A.html"), "w", encoding="utf-8").write(body)
    open(os.path.join(out, "demo-A.md"), "w", encoding="utf-8").write(
        render.article_md(DEMO, {"主线": "A", "字数": 0}))

    cover, square = imagery.make_pair(seed=12345)
    for name, data in (("cover-A.png", cover), ("cover-A-square.png", square)):
        open(os.path.join(out, name), "wb").write(data)

    page = render.copy_page(body, DEMO["title"], DEMO["digest"],
                            '<div><b>首条封面</b></div><img src="cover-A.png">')
    open(os.path.join(out, "demo-A-复制页.html"), "w", encoding="utf-8").write(page)

    files = [("demo-A.html", body.encode()), ("demo-A.md", b"md"),
             ("cover-A.png", cover), ("cover-A-square.png", square)]
    zips, info = notify.build_zip(files)
    print("HTML 字符数：%d" % len(body))
    print("封面字节：%d / %d" % (len(cover), len(square)))
    print("ZIP：%d 个，%d 字节" % (len(zips), sum(len(z) for z in zips)))
    print("产物目录：" + out)
