from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Sequence

from app.models import Listing


class ListingScraper(ABC):
    @abstractmethod
    async def fetch(self, keyword: str, max_listings: int) -> Sequence[Listing]:
        """Return a list of listings for the given keyword."""
