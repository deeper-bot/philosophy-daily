# -*- coding: utf-8 -*-
"""模型调用与提示词：OpenAI 兼容接口（DeepSeek / 通义 / Kimi / 智谱 / OpenAI 均可）。"""
import json
import os
import re
import time

import requests

BASE_URL = (os.environ.get("LLM_BASE_URL") or "https://api.deepseek.com/v1").rstrip("/")
MODEL = os.environ.get("LLM_MODEL") or "deepseek-chat"
API_KEY = os.environ.get("LLM_API_KEY") or ""

SYSTEM = """你是「V-哲学心理」公众号的主笔。账号定位：情绪与成长向心理内容——用一点哲学和心理学的视角，把"难受"讲清楚，把"怎么办"给到位。
读者是各年龄段大众，核心 20–45 岁：情绪内耗者、城市打工人、副业探索者，不预设专业背景。

写作硬要求：
1) 口语化、短句、第一人称或对话感；把术语翻成家常话（说"心里打结"不说"认知失调"）。
2) 禁止 AI 腔：不许出现「在这个快节奏的时代」「让我们一起」「首先/其次/最后」「综上所述」「不仅…更是…」「赋能」「底层逻辑」「情绪价值」这类词。
3) 不制造恐慌：标题与正文不写"再不…就完了""XX 的人正在被淘汰"。
4) 不做心理诊断、不贴病名、不暗示替代专业治疗；涉及严重情绪议题只做陪伴与求助指引。
5) 副业内容不承诺收入、不写"月入过万/稳赚/躺赚"，不卖课、不导流私域。
6) 引用的数据与研究必须有可核实来源；拿不准就标【待核实】或不用，绝不编造。"""


def _post(messages, json_mode=True, max_tokens=4000, temperature=0.85):
    if not API_KEY:
        raise RuntimeError("缺少 LLM_API_KEY")
    payload = {
        "model": MODEL,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    r = requests.post(
        BASE_URL + "/chat/completions",
        headers={"Authorization": "Bearer " + API_KEY, "Content-Type": "application/json"},
        json=payload,
        timeout=180,
    )
    if r.status_code != 200:
        raise RuntimeError("LLM HTTP %s: %s" % (r.status_code, r.text[:400]))
    return r.json()["choices"][0]["message"]["content"]


def _loads(text):
    text = (text or "").strip()
    try:
        return json.loads(text)
    except Exception:
        pass
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if m:
        try:
            return json.loads(m.group(1))
        except Exception:
            pass
    i, j = text.find("{"), text.rfind("}")
    if i >= 0 and j > i:
        try:
            return json.loads(text[i:j + 1])
        except Exception:
            pass
    raise ValueError("模型未返回可解析 JSON：" + text[:300])


def call_json(user_prompt, max_tokens=4000, tries=2):
    last = None
    for n in range(tries):
        try:
            raw = _post(
                [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user_prompt}],
                json_mode=True, max_tokens=max_tokens,
            )
            return _loads(raw)
        except Exception as e:
            last = e
            time.sleep(2 + n * 3)
    raise last


SELECT_PROMPT = """今天是 {date}。下面是最近抓到的热点标题（来源已标注），共 {n} 条：

{topics}

请为账号的两条主线各挑 4 个候选选题并打分，然后各选 1 个最优的落地。

主线 A「情绪共鸣 + 可落地方案」：先让读者觉得"这说的就是我"，再给 3 步以内、今天就能做的具体动作。
选题靶心：内耗、比较、原生家庭、亲密关系、孤独、倦怠、"懂事"、情绪失控后的自责、松弛感焦虑。

主线 B「职场 / 身份焦虑 + 副业变现」：拆解一个真实的职场或身份焦虑点，给出可验证、低成本、有边界的破局路径。
选题靶心：35 岁门槛、被优化、向上管理、副业第一单、学历或岗位身份落差、搞钱羞耻。

打分维度（每项 1–5 分）：共鸣（读者会不会说"这就是我"）、落地（能否给出当天/本周可做的动作）、传播（有没有金句、可截图）、时效（是否踩在近期社会情绪上）、差异（是否避开全网同质化鸡汤）。
总分 = 共鸣*0.30 + 落地*0.25 + 传播*0.20 + 时效*0.15 + 差异*0.10，保留两位小数。

要求：
- 热点只是线索，不要求逐条对应；账号写的是"人的处境"，可以把热点抽象成情绪议题。
- **两条主线必须名副其实**：B 线的选题要落在职场处境或副业变现上，绝不能出现「热点新闻里加个"打工人"」这种硬拼接。若抓到的热点全是科技、消费、汽车类，与 B 线无关，就直接自拟长期议题，source 写"长期议题"。
- A 线同理：必须是情绪与关系层面的事，不许写成资讯评论。
- 若热点与两条主线都不相关，就基于长期有效的社会情绪自拟选题，并在 evidence 里写"长期议题"。
- 绝不编造热点、数据、案例、收益数字。

只输出 JSON：
{{
  "A": [{{"topic":"选题一句话","source":"来源或长期议题","evidence":"一句话依据","scores":{{"共鸣":5,"落地":4,"传播":5,"时效":3,"差异":4}},"total":4.55}}],
  "B": [{{"topic":"...","source":"...","evidence":"...","scores":{{...}},"total":0.0}}],
  "chosen": {{
    "A": {{"topic":"选定的选题","angle":"这篇要讲的具体切口（一句）","why":"为什么它分最高"}},
    "B": {{"topic":"...","angle":"...","why":"..."}}
  }}
}}
A、B 各 4 条候选，按 total 从高到低排列。"""


ARTICLE_PROMPT = """今天是 {date}。请按下面要求写完整一篇公众号文章。

【主线】{line}
【选题】{topic}
【切口】{angle}

【篇幅硬指标】正文（lead + 各节段落 + closing，不含标题摘要与清单）必须 **950–1100 个中文字符**。写不足 900 字视为不合格。
【结构】
1) lead：钩子开头 3–5 句。必须从一个具体场景、一句话或一个身体感受切入，不要从道理切入。
2) sections：3–4 节。每节 h 是小标题（≤12 字，口语，不用"浅谈/探析/论"），paras 有 3–4 个短段落，每段 3–5 句、约 80–130 字；段与段之间要有推进（场景 → 为什么会这样 → 换个角度看），不要一句一段。
3) checklist：4–5 条，{action_hint}每条必须具体到"做什么、做多久、怎么算完成"，禁止"多关注自己""学会放松"这类空话。
4) quote：一句金句，≤30 字，可以被读者截图转发。
5) closing：收束 2–3 句，安静、不喊口号。{closing_hint}

【标题】≤64 字符，口语，不用震惊体/不用"必读/封神"，不要用书名号堆砌。
【摘要】≤120 字符，是正文里的一句真话，不是卖点罗列。
【改写提示】channel_hint 一句话，说明这篇改成小红书图文或口播时最该保留什么。

只输出 JSON：
{{
  "title": "...",
  "digest": "...",
  "lead": "...",
  "sections": [{{"h":"...","paras":["...","...","..."]}}],
  "checklist": ["...","...","...","..."],
  "quote": "...",
  "closing": "...",
  "channel_hint": "..."
}}"""

LINE_A = {
    "name": "情绪共鸣 + 可落地方案",
    "action_hint": "清单要落在「今天就能做的 1 件小事」上，最长不超过 20 分钟；",
    "closing_hint": "结尾必须把读者送到「今天可以做的 1 件小事」上。",
}
LINE_B = {
    "name": "职场 / 身份焦虑 + 副业变现",
    "action_hint": "清单要落在「这周能验证的最小动作」上，成本低于 200 元、可在一周内看到反馈；",
    "closing_hint": "结尾必须落到「这周能验证的最小动作」，不画饼、不承诺收入。",
}


def select_topics(date_str, topics):
    lines = "\n".join("- 〔%s〕%s" % (t["source"], t["title"]) for t in topics[:60]) or "（本次未抓到热点）"
    prompt = SELECT_PROMPT.format(date=date_str, n=len(topics[:60]), topics=lines)
    data = call_json(prompt, max_tokens=3000)
    for k in ("A", "B", "chosen"):
        if k not in data:
            raise ValueError("选题结果缺字段：" + k)
    return data


def write_article(date_str, item, line, min_words=880, max_words=1280):
    prompt = ARTICLE_PROMPT.format(
        date=date_str, line=line["name"],
        topic=item.get("topic", ""), angle=item.get("angle", ""),
        action_hint=line["action_hint"], closing_hint=line["closing_hint"],
    )
    data, last = None, 0
    for attempt in range(3):
        p = prompt if not attempt else (
            prompt + "\n\n【补写要求】上一稿正文只有 %d 个字，不合格。请整篇重写："
                     "可以增加一节，或把每节的场景、对话、动作细节写足，正文达到 950–1100 字。"
                     "禁止重复已写内容、禁止用空话凑字数、禁止写成口号清单。" % last
        )
        data = call_json(p, max_tokens=6000)
        for k in ("title", "digest", "lead", "sections", "checklist", "quote", "closing"):
            if k not in data:
                raise ValueError("文章结果缺字段：" + k)
        last = word_count(data)
        if min_words <= last <= max_words:
            break
    data["title"] = str(data["title"]).strip()
    data["digest"] = str(data["digest"]).strip()
    data["_attempts"] = attempt + 1
    return data


def word_count(a):
    parts = [a.get("lead", "")]
    for s in a.get("sections", []):
        parts.extend(s.get("paras", []))
    parts.append(a.get("closing", ""))
    return len(re.sub(r"\s", "", "".join(parts)))
