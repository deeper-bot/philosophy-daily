# -*- coding: utf-8 -*-
"""热点抓取：多源容错，任一可用即可；全失败返回空列表（由提示词降级处理）。"""
import requests
import feedparser

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/122.0 Safari/537.36")

RSS_SOURCES = [
    ("36氪", "https://36kr.com/feed"),
    ("澎湃新闻", "https://feedx.net/rss/thepaper.xml"),
    ("少数派", "https://sspai.com/feed"),
    ("界面新闻", "https://a.jiemian.com/index.php?m=article&a=rss"),
    ("中国新闻网", "https://www.chinanews.com.cn/rss/scroll-news.xml"),
    ("虎嗅", "https://www.huxiu.com/rss/0.xml"),
]

HOT_APIS = [
    ("微博热搜", "https://api.vvhan.com/api/hotlist/wbHot",
     lambda j: [x.get("title", "") for x in (j.get("data") or [])]),
    ("知乎热榜", "https://api.vvhan.com/api/hotlist/zhihuHot",
     lambda j: [x.get("title", "") for x in (j.get("data") or [])]),
    ("抖音热榜", "https://api.vvhan.com/api/hotlist/douyinHot",
     lambda j: [x.get("title", "") for x in (j.get("data") or [])]),
]


def _get(url, timeout=15):
    return requests.get(url, headers={"User-Agent": UA, "Accept": "*/*"}, timeout=timeout)


def fetch_hot(keyword_filter=None, limit_per_source=12):
    """返回 [{'source':..., 'title':...}]，已去重。"""
    out, seen = [], set()

    def add(src, title):
        t = (title or "").strip()
        if not t or len(t) < 4 or t in seen:
            return
        seen.add(t)
        out.append({"source": src, "title": t})

    for name, url, pick in HOT_APIS:
        try:
            r = _get(url, timeout=8)
            if r.status_code == 200:
                for t in pick(r.json())[:limit_per_source]:
                    add(name, t)
        except Exception:
            pass

    for name, url in RSS_SOURCES:
        try:
            r = _get(url, timeout=12)
            if r.status_code != 200:
                continue
            feed = feedparser.parse(r.content)
            for e in feed.entries[:limit_per_source]:
                add(name, getattr(e, "title", ""))
        except Exception:
            pass

    return out


def fetch_topics(kw_hint=""):
    items = fetch_hot()
    return items
