from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class ImageResult:
    query: str
    title: str
    link: str
    snippet: str
    mime: str = ""
    file_format: str = ""
    context_link: str = ""
    thumbnail_link: str = ""
    thumbnail_width: Optional[int] = None
    thumbnail_height: Optional[int] = None
    api_width: Optional[int] = None
    api_height: Optional[int] = None
    api_byte_size: Optional[int] = None
    page_number: int = 0
    search_rank: int = 0
    source_rank: int = 0
    status: str = ""
    saved_as: str = ""
    error: str = ""
    http_status: Optional[int] = None
    content_type: str = ""
    content_length: Optional[int] = None
    fetched_at: str = ""
    sha256: str = ""
    final_url: str = ""
    format: str = ""
    width: Optional[int] = None
    height: Optional[int] = None
    byte_size: Optional[int] = None


@dataclass
class SearchError:
    query: str
    page_number: int
    error_type: str
    message: str
    http_status: Optional[int] = None