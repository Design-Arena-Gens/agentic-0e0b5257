from __future__ import annotations

from typing import List

from pydantic import BaseModel


class GenerateRequest(BaseModel):
    keyword: str


class ListingSummary(BaseModel):
    title: str
    address: str
    price: str | None = None
    beds: str | None = None
    baths: str | None = None
    description: str | None = None
    image: str | None = None


class GenerateResponse(BaseModel):
    keyword: str
    video_path: str
    manifest_path: str
    listings: List[ListingSummary]
