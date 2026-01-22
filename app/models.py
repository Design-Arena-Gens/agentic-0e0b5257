from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import List


@dataclass
class ListingImage:
    url: str
    local_path: Path | None = None


@dataclass
class Listing:
    title: str
    address: str
    price: str
    beds: str | None = None
    baths: str | None = None
    area: str | None = None
    description: str | None = None
    images: List[ListingImage] = field(default_factory=list)


@dataclass
class ListingNarration:
    listing: Listing
    script: str
    audio_path: Path
    duration: float
