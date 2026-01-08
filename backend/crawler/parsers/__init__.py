"""
Think tank-specific parsers.

Each think tank has its own parser module that configures
the crawler for that specific site's structure.
"""

from crawler.parsers.brookings import BrookingsParser
from crawler.parsers.rand import RANDParser
from crawler.parsers.carnegie import CarnegieParser
from crawler.parsers.csis import CSISParser
from crawler.parsers.ecfr import ECFRParser
from crawler.parsers.chatham_house import ChathamHouseParser

__all__ = [
    "BrookingsParser",
    "RANDParser",
    "CarnegieParser",
    "CSISParser",
    "ECFRParser",
    "ChathamHouseParser",
]
