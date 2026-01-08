"""
Structured logging configuration for the application.
"""

import logging
import sys
from typing import Optional


def setup_logger(
    name: str = "thinktank",
    level: int = logging.INFO,
    format_string: Optional[str] = None,
) -> logging.Logger:
    """
    Set up and return a configured logger.

    Args:
        name: Logger name
        level: Logging level
        format_string: Custom format string (optional)

    Returns:
        Configured logger instance
    """
    if format_string is None:
        format_string = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Avoid duplicate handlers
    if not logger.handlers:
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)

        # Formatter
        formatter = logging.Formatter(format_string)
        console_handler.setFormatter(formatter)

        # Add handler
        logger.addHandler(console_handler)

    return logger


# Create default logger instance
logger = setup_logger()
