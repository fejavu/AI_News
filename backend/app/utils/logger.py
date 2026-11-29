"""loguru 日志配置。

按天轮转，保留指定天数，输出到控制台与文件。
"""
import sys
from pathlib import Path

from loguru import logger

from app.config import settings, BASE_DIR

# 日志文件目录
LOG_DIR = Path(BASE_DIR) / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

# 移除 loguru 默认 handler
logger.remove()

# 控制台输出
logger.add(
    sys.stdout,
    level=settings.log_level,
    format=(
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
    ),
    colorize=True,
)

# 文件输出：按天轮转，保留指定天数，编码 utf-8
logger.add(
    LOG_DIR / "app_{time:YYYY-MM-DD}.log",
    level=settings.log_level,
    rotation="00:00",
    retention=f"{settings.log_retention_days} days",
    encoding="utf-8",
    enqueue=True,  # 多进程/协程下安全写入
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
)

__all__ = ["logger"]
