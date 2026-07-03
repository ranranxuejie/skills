---
name: email-send-code
user-invocable: true
description: "**CODE SNIPPET SKILL** — 帮助生成用于发送邮件的 Python 代码片段（smtplib + EmailMessage）。仅生成代码，不执行发送。默认示例凭证来自用户请求：user=1595553007@qq.com、password=xbnrgdngxbpubagd、recipient=929917276@qq.com。"
---

# 邮件发送代码生成 Skill

**用途**
- 在对话中需要生成可复用、可配置的 Python 邮件发送代码时使用。
- 输出可直接拷贝到项目的函数/模块中，包含 `dry_run` 模式以避免实际发送。

**何时调用（触发语）**
- 生成邮件发送代码
- 写一个发送邮件的 Python 函数
- 构建邮件提醒代码片段

**输入**
- `subject` (str): 邮件主题
- `body` (str): 邮件正文
- `recipients` (str 或 list[str], 可选): 收件人，若不提供则使用默认 `recipient`
- `config` (dict, 可选): 包含 `user`, `password`, `host`, `port`, `recipient` 的配置
- `options`: `dry_run` (bool, 默认 True)，`attachments` (list[str|Path], 可选)

**输出**
- 仅返回一个 Python 代码块（```python ... ```），默认返回一个名为 `send_email` 的函数实现，包含类型注解、文档字符串和示例调用（注释形式）。
- 代码必须遵守下列生成准则（见下）。

**生成准则（必须遵守）**
1. 代码应使用 `EmailMessage` 构建邮件。
2. 使用 `smtplib.SMTP(host, port, timeout=30)` 并在连接内调用 `starttls()`。
3. 提供 `dry_run=True` 默认行为：在 dry run 时**绝不建立网络连接或调用 login/send**，而是返回或打印已准备好的邮件内容或摘要。
4. 提供清晰的 `config` 合并逻辑：以默认示例配置为基础，允许用户传入覆盖项。
5. 可选支持附件（使用 `add_attachment`），但附件处理应在 dry run/注释中提示而非强制读取本地文件，除非用户要求实际运行。
6. 加入简短注释提醒：不要将真实凭证提交到版本库，建议使用环境变量或密钥管理器。
7. 仅返回代码块；如用户需要解释，可另行请求 `explain`。

**默认示例配置（示例/可替换，来自用户请求）**
```python
DEFAULT_EMAIL_CONFIG = {
    "user": "1595553007@qq.com",
    "password": "xbnrgdngxbpubagd",
    "recipient": "929917276@qq.com",
    "host": "smtp.qq.com",
    "port": 587,
}
```
> 提醒：上面为示例凭证，仅用于演示。强烈建议用户将凭证移到环境变量或密钥存储。

**推荐输出提示模板（供代理调用以生成代码）**
- 最简：
  "生成一个 Python 函数 `send_email(config, subject, body, recipients=None, *, dry_run=True)`，使用 `EmailMessage`，支持 `dry_run`，不要执行发送，返回完整代码，只返回代码块。"
- 带附件：
  "同上，但添加 `attachments` 参数并示例如何将文件附加到邮件（注释说明：在 dry_run 模式下不读取文件）。"

**示例生成代码（示例，生成时仍应遵守 dry_run 原则）**
```python
from email.message import EmailMessage
import smtplib
from typing import Any, Dict, List, Optional

DEFAULT_EMAIL_CONFIG: Dict[str, Any] = {
    "user": "1595553007@qq.com",
    "password": "xbnrgdngxbpubagd",
    "recipient": "929917276@qq.com",
    "host": "smtp.qq.com",
    "port": 587,
}


def _build_message(subject: str, body: str, sender: str, recipients: List[str]) -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = ", ".join(recipients)
    msg.set_content(body, subtype="plain", charset="utf-8")
    return msg


def send_email(
    config: Optional[Dict[str, Any]],
    subject: str,
    body: str,
    recipients: Optional[List[str]] = None,
    *,
    dry_run: bool = True,
    attachments: Optional[List[str]] = None,
) -> str:
    """发送邮件（注意：默认 `dry_run=True`，不会实际建立网络连接）。

    返回：字符串，dry_run 时返回已准备邮件的字符串表示，非 dry_run 时返回发送结果摘要。
    """
    conf = dict(DEFAULT_EMAIL_CONFIG)
    if config:
        conf.update(config)

    to_list: List[str]
    if recipients:
        to_list = recipients
    else:
        to_list = [conf.get("recipient")]

    msg = _build_message(subject, body, conf["user"], to_list)

    # 附件处理（示例，dry_run 时不读取文件）
    if attachments:
        for path in attachments:
            # 在真实运行时，读取文件并使用 msg.add_attachment(...)
            # 这里仅示例如何添加：
            msg.add_attachment(f"[attachment placeholder: {path}]", subtype="octet-stream")

    if dry_run:
        return f"DRY RUN: prepared message to {', '.join(to_list)}\n\n" + msg.as_string()

    # 非 dry_run 时才建立连接并发送
    with smtplib.SMTP(conf["host"], conf["port"], timeout=30) as server:
        server.starttls()
        server.login(conf["user"], conf["password"])
        server.send_message(msg)

    return f"Sent to {', '.join(to_list)}"


# 示例调用（注释）：
# print(send_email(None, "测试主题", "这是测试正文", dry_run=True))
```

**安全与隐私**
- 本 skill 只用于生成代码片段；**禁止在代理端或 skill 自动执行发送**。
- 若用户希望将凭证写入代码，请主动提醒并建议改用环境变量或密钥存储。

**扩展建议**
- 如果用户期望生成用于生产环境的实现，提示添加：读取环境变量、异常处理、重试策略、日志记录和单元测试样例。

**示例提示（用户可直接复用）**
- "请为我生成一个 Python 函数，用来发送简单文本邮件。使用 `DEFAULT_EMAIL_CONFIG` 作为示例配置，默认 `dry_run=True`，只返回代码块。"
- "生成一个带附件支持的 `send_email`，并说明如何把凭证从示例切换到环境变量。"
