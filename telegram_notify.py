"""Telegram 机器人推送

通过环境变量 TG_BOT_TOKEN / TG_CHAT_ID 读取机器人 Token 和接收会话 ID，
把签到结果推送到 Telegram。未配置时直接返回 False，不影响主流程。
"""

import logging
import os

import requests

logger = logging.getLogger(__name__)

API_BASE = "https://api.telegram.org"
MAX_TEXT_LEN = 4000  # Telegram 单条消息上限 4096 字符，留点余量


def get_config() -> tuple[str, str]:
    """从环境变量读取 Bot Token 与 Chat ID。"""
    return (
        os.environ.get("TG_BOT_TOKEN", "").strip(),
        os.environ.get("TG_CHAT_ID", "").strip(),
    )


def _to_plain_text(content: str) -> str:
    """把企业微信 markdown 风格文本转换成适合 Telegram 纯文本的内容。"""
    lines = []
    for line in content.splitlines():
        line = line.lstrip()
        if line.startswith("#"):
            line = line.lstrip("#").strip()
        if line.startswith(">"):
            line = line.lstrip(">").strip()
        if line.startswith("- "):
            line = "• " + line[2:]
        line = line.replace("**", "")
        lines.append(line)
    return "\n".join(lines).strip()


def send_text(content: str, token: str | None = None, chat_id: str | None = None) -> bool:
    """发送文本消息到 Telegram。

    Args:
        content: 文本内容（会先去掉 markdown 标记）。
        token: 可选 Bot Token；不传则读取环境变量 TG_BOT_TOKEN。
        chat_id: 可选 Chat ID；不传则读取环境变量 TG_CHAT_ID。

    Returns:
        是否发送成功。未配置或网络异常时返回 False。
    """
    env_token, env_chat_id = get_config()
    token = (token or "").strip() or env_token
    chat_id = (chat_id or "").strip() or env_chat_id
    if not token or not chat_id:
        logger.info("未配置 TG_BOT_TOKEN 或 TG_CHAT_ID，跳过 Telegram 推送")
        return False

    text = _to_plain_text(content)
    if len(text) > MAX_TEXT_LEN:
        text = text[:MAX_TEXT_LEN] + "…"
        logger.warning("推送内容超过长度限制，已截断")

    url = f"{API_BASE}/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "disable_web_page_preview": True,
    }
    try:
        resp = requests.post(url, json=payload, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        if not data.get("ok"):
            logger.error("Telegram 推送失败: %s", data.get("description", "unknown"))
            return False
        logger.info("Telegram 推送成功")
        return True
    except Exception as e:  # 不打印异常详情，避免 URL 中的 token 泄露到日志
        logger.error("Telegram 推送异常: %s", type(e).__name__)
        return False
