# 哲学心理日更 · 云端版

把「V-哲学心理」的每日双更搬到 GitHub Actions：**电脑关机也能跑**，每天定时生成两篇文章，打包发到 QQ 邮箱，同时归档进本仓库。

## 每天发生什么

1. **抓热点**：36氪 / 澎湃 / 少数派 / 界面 / 中新网 / 虎嗅 RSS + 微博热搜 + 知乎热榜（多源容错，全挂就用长期议题）
2. **选题打分**：两条主线各 4 个候选，按 共鸣 .30 / 落地 .25 / 传播 .20 / 时效 .15 / 差异 .10 打分，各取最高
3. **写两篇**：A「情绪共鸣 + 可落地方案」、B「职场/身份焦虑 + 副业变现」，900–1100 字，口语化
4. **产出五件套**：`.md` 文字稿、公众号内联样式 `.html`、`-复制页.html`、封面 2.35:1 与 1:1（Pillow 程序化生成，无文字）
5. **邮件备份**：全部打包成 ZIP，发到 `QQ_MAIL_ADDR`
6. **归档**：写入 `archive/YYYY-MM-DD/` 并自动 commit 回仓库

## 一次性配置：4 个 Secrets

仓库 → **Settings → Secrets and variables → Actions → New repository secret**

| Name | 值 | 说明 |
|---|---|---|
| `LLM_API_KEY` | 你的模型 Key | 必填 |
| `LLM_BASE_URL` | 见下表 | 可留空，默认 DeepSeek |
| `LLM_MODEL` | 见下表 | 可留空，默认 `deepseek-chat` |
| `QQ_MAIL_AUTH_CODE` | QQ 邮箱 16 位 SMTP 授权码 | 必填，邮箱设置 → 账号 → 开启 POP3/SMTP |
| `QQ_MAIL_ADDR` | 收件邮箱 | 可留空，默认 `n19876836618@qq.com` |

### 主流服务商的 base_url / model

| 服务商 | `LLM_BASE_URL` | `LLM_MODEL` |
|---|---|---|
| DeepSeek | `https://api.deepseek.com/v1` | `deepseek-chat` |
| 通义千问（DashScope 兼容） | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-plus` |
| Kimi（Moonshot） | `https://api.moonshot.cn/v1` | `moonshot-v1-32k` |
| 智谱 GLM | `https://open.bigmodel.cn/api/paas/v4` | `glm-4-plus` |
| OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` |

> 接口走 OpenAI 兼容的 `/chat/completions`，并要求 `response_format={"type":"json_object"}`。若某服务商不支持该参数，代码会自动从返回文本里提取 JSON，不会直接失败。

## 手动触发一次

仓库 → **Actions** → 左侧「哲学心理日更」→ 右上 **Run workflow** → Run。

跑完看两处：邮箱是否收到 `【哲学心理备份】…`；`archive/` 下是否出现当天目录。

## 定时

```
cron: '30 1 * * *'      # UTC 01:30 = 北京时间 09:30
```

GitHub 的定时触发**不保证准点**，通常延迟几分钟，偶尔到 1 小时。要精确时间只能上自建服务器。

## 回来后怎么取回本地

任选其一：

```bash
# 1) 从仓库拉（推荐，结构与本地一致）
git clone <repo> && cp -r philosophy-daily/archive/* "D:/公众号/V-哲学心理/articles/"

# 2) 从邮箱下载最新 ZIP 解压，把里面的文件平铺到：
#    D:/公众号/V-哲学心理/articles/
#    D:/公众号/V-哲学心理/assets/
```

复制页（`*-复制页.html`）需要和封面图放在同一目录，打开才能看到封面下载链接。

## 手机发布（电脑不在身边时）

邮件正文里直接放了两篇的**纯文本全文**，手机上不用下载附件就能发：

1. 手机打开这封邮件 → 长按 A 篇正文 → 全选 → 复制
2. 公众号助手 App → 新建图文 → 正文区长按粘贴
3. 标题、摘要单独复制粘贴（邮件里「【标题】」「【摘要】」两行）
4. 封面：在手机文件 App 解压 ZIP，取 `cover-*.png`（2.35:1）与 `-square.png`（1:1）
5. 小标题（01／02）粘过去后可手动加粗，不加也能读

每篇 3–4 分钟。电脑回来后用 `-复制页.html` 补发可以拿到完整样式。

## 本地调试

```bash
pip install -r requirements.txt
python selftest.py                 # 用假数据跑渲染+封面+打包，产物在 out/，不调模型不发信
LLM_API_KEY=xxx python daily.py    # 真跑一次（会发邮件）
```

## 结构

```
daily.py          主流程（选题→写作→渲染→封面→邮件→归档）
writer.py         提示词与模型调用（账号定位、红线、降 AI 味规则都在这里）
render.py         公众号内联样式 HTML / Markdown / 一键复制页
imagery.py        Pillow 封面（三种构图，随机取一种）
notify.py         ZIP 打包 + QQ 邮箱 SMTP
feeds.py          热点抓取（多源容错）
selftest.py       本地自检
archive/          每日产出（自动提交）
```

## 注意

- **仓库必须 Private**：里面有未发布的稿子。
- GitHub Actions 免费额度：私有仓库 2000 分钟/月，本任务每次约 1–2 分钟，够用。
- 云端只负责「生成 + 归档 + 发邮件」，**不能自动发布**：这个号未通过微信认证，没有草稿箱 API 权限，也没有本机的复制页交互。发布仍需回来手动粘贴。
- 副业篇的内容红线（不承诺收入、不卖课）写在 `writer.py` 的 `SYSTEM` 里，别删。
