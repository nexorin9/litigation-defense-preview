"""
日志记录配置模块
支持 DEBUG/INFO/WARNING/ERROR 四级日志，输出到文件和控制台
"""

import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

# 日志级别映射
LOG_LEVELS = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
}

# 默认日志格式
DEFAULT_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
DEFAULT_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# 日志目录
LOG_DIR = Path("logs")

# 全局 logger 引用
_logger: Optional[logging.Logger] = None


def get_log_dir() -> Path:
    """获取日志目录路径，确保存在"""
    log_dir = LOG_DIR
    if not log_dir.exists():
        log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir


def get_log_file_name() -> str:
    """生成日志文件名（按日期）"""
    return f"emr-defense_{datetime.now().strftime('%Y%m%d')}.log"


def configure_logging(
    log_level: str = "INFO",
    log_to_file: bool = True,
    log_to_console: bool = True,
) -> logging.Logger:
    """
    配置日志记录器

    Args:
        log_level: 日志级别（DEBUG/INFO/WARNING/ERROR），默认 INFO
        log_to_file: 是否输出到文件，默认 True
        log_to_console: 是否输出到控制台，默认 True

    Returns:
        配置好的 logger 实例
    """
    global _logger

    # 获取或创建 logger
    logger = logging.getLogger("emr_litigation_defense")
    logger.setLevel(LOG_LEVELS.get(log_level.upper(), logging.INFO))

    # 清除已有的 handlers，避免重复配置
    logger.handlers.clear()

    # 创建 formatter
    formatter = logging.Formatter(DEFAULT_FORMAT, datefmt=DEFAULT_DATE_FORMAT)

    # 添加文件 handler
    if log_to_file:
        log_dir = get_log_dir()
        log_file = log_dir / get_log_file_name()

        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)  # 文件记录所有级别
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    # 添加控制台 handler
    if log_to_console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(LOG_LEVELS.get(log_level.upper(), logging.INFO))
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    _logger = logger
    return logger


def get_logger(name: str) -> logging.Logger:
    """
    获取子模块 logger

    Args:
        name: 子模块名称（通常传入 __name__）

    Returns:
        子模块 logger
    """
    global _logger

    # 如果全局 logger 未初始化，先初始化
    if _logger is None:
        configure_logging()

    # 创建子模块 logger，保持层级关系
    return logging.getLogger(f"emr_litigation_defense.{name}")


def set_log_level(level: str) -> None:
    """
    动态设置日志级别

    Args:
        level: 日志级别（DEBUG/INFO/WARNING/ERROR）
    """
    global _logger

    if _logger is not None:
        _logger.setLevel(LOG_LEVELS.get(level.upper(), logging.INFO))
        for handler in _logger.handlers:
            handler.setLevel(LOG_LEVELS.get(level.upper(), logging.INFO))
