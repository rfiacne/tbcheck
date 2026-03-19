import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    # SIPF Target URLs
    SIPF_BASE_URL = os.getenv("SIPF_BASE_URL", "http://www.sipf.com.cn")
    SIPF_LOGIN_URL = os.getenv("SIPF_LOGIN_URL", f"{SIPF_BASE_URL}/")
    SIPF_DATA_STATUS_URL = os.getenv("SIPF_DATA_STATUS_URL", f"{SIPF_BASE_URL}/jhpt/home/")

    # Credentials
    SIPF_USERNAME = os.getenv("SIPF_USERNAME", "")
    SIPF_PASSWORD = os.getenv("SIPF_PASSWORD", "")

    # Webhook integrations
    WEBHOOK_URL = os.getenv("WEBHOOK_URL", "")
    WEBHOOK_TYPE = os.getenv("WEBHOOK_TYPE", "wechat") # e.g. 'wechat', 'dingtalk', 'feishu'

    # Browser / Execution settings
    HEADLESS = os.getenv("HEADLESS", "true").lower() == "true"
    RETRY_COUNT = int(os.getenv("RETRY_COUNT", "3"))
    TIMEOUT_MS = int(os.getenv("TIMEOUT_MS", "30000"))

    # Screenshots and error directory
    SNAPSHOT_DIR = "logs/snapshots"

    @classmethod
    def validate(cls):
        """Validate critical configuration"""
        if not cls.SIPF_USERNAME:
            raise ValueError("SIPF_USERNAME environment variable is not set")
        if not cls.SIPF_PASSWORD:
            raise ValueError("SIPF_PASSWORD environment variable is not set")