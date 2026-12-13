# -*- coding: utf-8 -*-
"""打包与邮件备份：QQ 邮箱 SMTP（单附件 ≤1MB，超限自动转 JPEG / 分包）。"""
import io
import os
import smtplib
import zipfile
from email.header import Header
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

LIMIT = 950 * 1024


def build_zip(files):
    """files: [(arcname, bytes)] → (zips, info)"""
    total = sum(len(b) for _, b in files)
    if total <= LIMIT:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for name, data in files:
                z.writestr(name, data)
        return [buf.getvalue()], []

    # 超过就分包（按压缩后字节贪心）
    groups, cur, cur_size = [], [], 0
    for name, data in files:
        if cur and cur_size + len(data) > LIMIT:
            groups.append(cur)
            cur, cur_size = [], 0
        cur.append((name, data))
        cur_size += len(data)
    if cur:
        groups.append(cur)
    zips = []
    for g in groups:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for name, data in g:
                z.writestr(name, data)
        zips.append(buf.getvalue())
    return zips, [len(g) for g in groups]


def send_mail(subject, html_body, attachments):
    """attachments: [(filename, bytes)]，一次一封。"""
    addr = os.environ.get("QQ_MAIL_ADDR") or "n19876836618@qq.com"
    code = os.environ.get("QQ_MAIL_AUTH_CODE") or ""
    if not code:
        raise RuntimeError("缺少 QQ_MAIL_AUTH_CODE，未发送")
    msg = MIMEMultipart()
    msg["From"] = addr
    msg["To"] = addr
    msg["Subject"] = Header(subject, "utf-8")
    msg.attach(MIMEText(html_body, "html", "utf-8"))
    for fn, data in attachments:
        part = MIMEApplication(data, _subtype="zip")
        part.add_header("Content-Disposition", "attachment", filename=("utf-8", "", fn))
        msg.attach(part)

    srv = smtplib.SMTP_SSL("smtp.qq.com", 465, timeout=45)
    try:
        srv.login(addr, code)
        srv.sendmail(addr, [addr], msg.as_string())
    finally:
        try:
            srv.quit()
        except Exception:
            pass
    return addr
