import requests
from src.logger import get_logger
from src.config import Config

logger = get_logger()

class Alerter:
    @staticmethod
    def send_webhook(title: str, message: str, is_error: bool = False):
        webhook_url = Config.WEBHOOK_URL
        if not webhook_url:
            logger.warning("Webhook URL not configured, skipping alert.")
            return

        webhook_type = Config.WEBHOOK_TYPE.lower()

        # Add color/emoji based on status
        level_icon = "❌ 异常告警" if is_error else "✅ 巡检正常"

        # Build payload based on webhook type
        payload = {}
        if webhook_type == 'wechat':
            payload = {
                "msgtype": "markdown",
                "markdown": {
                    "content": f"### {level_icon}\n**标题**: {title}\n**内容**:\n{message}"
                }
            }
        elif webhook_type == 'dingtalk':
            payload = {
                "msgtype": "markdown",
                "markdown": {
                    "title": title,
                    "text": f"### {level_icon}\n**标题**: {title}\n**内容**:\n{message}"
                }
            }
        elif webhook_type == 'feishu':
            payload = {
                "msg_type": "interactive",
                "card": {
                    "config": {
                        "wide_screen_mode": True
                    },
                    "header": {
                        "title": {
                            "tag": "plain_text",
                            "content": f"{level_icon} - {title}"
                        },
                        "template": "red" if is_error else "green"
                    },
                    "elements": [
                        {
                            "tag": "markdown",
                            "content": message
                        }
                    ]
                }
            }
        else:
            logger.error(f"Unsupported webhook type: {webhook_type}")
            return

        try:
            logger.info(f"Sending alert to {webhook_type} webhook...")
            response = requests.post(webhook_url, json=payload, timeout=10)
            response.raise_for_status()
            logger.info("Alert sent successfully.")
        except Exception as e:
            logger.error(f"Failed to send alert via {webhook_type} webhook: {e}")

    @classmethod
    def alert_success(cls, message: str):
        title = "SIPF 系统巡检结果 - 正常"
        cls.send_webhook(title, message, is_error=False)

    @classmethod
    def alert_error(cls, message: str):
        title = "SIPF 系统巡检结果 - 异常"
        cls.send_webhook(title, message, is_error=True)