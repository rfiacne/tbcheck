import os
import sys
import logging
from logging.handlers import RotatingFileHandler
from datetime import datetime
from pathlib import Path

# Setup Logs directory
LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

# Generate a log file name based on the current date
log_filename = LOG_DIR / f"sipf_headless_{datetime.now().strftime('%Y%m%d')}.log"

# Create logger
logger = logging.getLogger("SIPF_Automation")
logger.setLevel(logging.DEBUG)

# File Handler with rotation (10 MB per file, keep 30 backups)
file_handler = RotatingFileHandler(
    log_filename, maxBytes=10*1024*1024, backupCount=30, encoding='utf-8'
)
file_handler.setLevel(logging.DEBUG)

# Console Handler
console_handler = logging.StreamHandler(sys.stdout)
console_handler.setLevel(logging.INFO)

# Formatter
formatter = logging.Formatter(
    '[%(asctime)s] [%(levelname)s] [%(filename)s:%(lineno)d] - %(message)s'
)
file_handler.setFormatter(formatter)
console_handler.setFormatter(formatter)

logger.addHandler(file_handler)
logger.addHandler(console_handler)

def get_logger():
    return logger