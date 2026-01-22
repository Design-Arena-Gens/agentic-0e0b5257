from __future__ import annotations

import asyncio
import base64
import random
import re
import string
from pathlib import Path
from typing import Sequence
from urllib.parse import quote_plus

import httpx

from app.config import settings
from app.models import Listing, ListingImage
from app.scraper.base import ListingScraper
from app.utils.files import ensure_dir

CITIES = [
    "Miami",
    "Tampa",
    "Orlando",
    "Jacksonville",
    "Naples",
    "Fort Lauderdale",
    "Sarasota",
    "Palm Beach",
    "Clearwater",
    "St. Augustine",
    "Boca Raton",
    "Destin",
]

DESCRIPTORS = [
    "modern coastal retreat",
    "sun-drenched bungalow",
    "resort-style residence",
    "gated community oasis",
    "waterfront sanctuary",
    "palm-lined escape",
    "luxury smart home",
]

AMENITIES = [
    "private pool and sun deck",
    "open-concept chef's kitchen",
    "spa-inspired primary suite",
    "expansive outdoor living lanai",
    "custom designer finishes",
    "hurricane impact windows",
    "golf-course frontage views",
]


class KeywordScraper(ListingScraper):
    async def fetch(self, keyword: str, max_listings: int) -> Sequence[Listing]:
        ensure_dir(settings.output_root)
        listings: list[Listing] = []
        budget = self._extract_budget(keyword)
        for _ in range(max_listings):
            city = random.choice(CITIES)
            descriptor = random.choice(DESCRIPTORS)
            price = self._format_price(budget, jitter=random.uniform(-0.2, 0.15))
            beds = random.randint(2, 6)
            baths = random.choice([2, 2.5, 3, 3.5, 4])
            sqft = random.randint(1500, 4200)
            amenity = random.choice(AMENITIES)
            title = f"{descriptor.title()} in {city}"
            description = (
                f"{descriptor.title()} located in {city}, featuring {beds} bedrooms, "
                f"{baths} baths, and approximately {sqft:,} square feet with {amenity}."
            )
            image_url = self._image_url(f"{city} luxury home exterior")
            listings.append(
                Listing(
                    title=title,
                    address=f"{city}, Florida",
                    price=price,
                    beds=f"{beds} bed",
                    baths=f"{baths} bath",
                    area=f"{sqft:,} sqft",
                    description=description,
                    images=[ListingImage(url=image_url)],
                )
            )
        await self._download_images(keyword, listings)
        return listings

    async def _download_images(self, keyword: str, listings: Sequence[Listing]) -> None:
        async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
            await self._download_with_client(client, keyword, listings)

    async def _download_with_client(
        self, client: httpx.AsyncClient, keyword: str, listings: Sequence[Listing]
    ) -> None:
        folder = ensure_dir(settings.output_root / "assets" / self._slugify(keyword))
        tasks = []
        for idx, listing in enumerate(listings, start=1):
            for image in listing.images:
                target = folder / f"listing_{idx}.jpg"
                tasks.append(self._download_image(client, image.url, target))
        results = await asyncio.gather(*tasks, return_exceptions=True)
        i = 0
        for listing in listings:
            for image in listing.images:
                path = results[i]
                i += 1
                if isinstance(path, Path):
                    image.local_path = path

    async def _download_image(
        self, client: httpx.AsyncClient, url: str, dest: Path
    ) -> Path:
        try:
            response = await client.get(url)
            response.raise_for_status()
            dest.write_bytes(response.content)
            return dest
        except Exception:
            placeholder = self._placeholder()
            dest.write_bytes(placeholder.read_bytes())
            return dest

    @staticmethod
    def _image_url(query: str) -> str:
        salt = "".join(random.choices(string.ascii_lowercase + string.digits, k=6))
        keywords = quote_plus(query.replace(" ", ","))
        return f"https://loremflickr.com/1280/720/{keywords}?lock={salt}"

    @staticmethod
    def _extract_budget(keyword: str) -> int:
        match = re.search(r"\$?(\d{3,})(?:k)?", keyword.replace(",", ""))
        if match:
            value = int(match.group(1))
            if "k" in keyword.lower():
                value *= 1000
            return max(150_000, min(value, 5_000_000))
        return 450_000

    @staticmethod
    def _format_price(base: int, jitter: float) -> str:
        adjusted = int(base * (1 + jitter))
        adjusted = max(120_000, min(adjusted, base))
        return f"${adjusted:,}"

    @staticmethod
    def _slugify(value: str) -> str:
        cleaned = re.sub(r"[^a-zA-Z0-9\-]+", "-", value.lower()).strip("-")
        return cleaned or "query"

    @staticmethod
    def _placeholder() -> Path:
        assets_dir = ensure_dir(Path("assets"))
        placeholder = assets_dir / "placeholder.jpg"
        if not placeholder.exists():
            jpeg_data = base64.b64decode(
                b"/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDABALCwkLCw8NDQ8UFRESGhoaHB8cJC0tJC0tLi4uLi4uLi4uLi4uLi4uLi4uLi4uLi4uLi4uLi4uLi4uLi4uLi4uLi4uLi4v"
                b"/2wBDARERExceGy0uLy4uLi4uLi4uLi4uLi4uLi4uLi4uLi4uLi4uLi4uLi4uLi4uLi4uLi4uLi4uLi4v/wAARCAEsASwDASIAAhEBAxEB/8QAHwAAAQQDAQEAAAAAAAAAAAAAAQACAwQFBgcI"
                b"/EAEQQAAIBAgMFBQQGBQcDAAAAAAECAwQRAAUSIRMxQVFhBhMicYGRobHBFCNCUmJyksEVMzNS4RU0Q1RYQ1RysgYHGGJNH/8QAGQEAAwEBAQAAAAAAAAAAAAAAAQIDAAQF/8QAMREAAgICAQMC"
                b"BAUDBQAAAAAAAAECEQMhEjFBBFFhEyJxgZHB8DKxQpHR8RUUcsHh/9oADAMBAAIRAxEAPwD5rEREBERAREQEREBERAREQEREBERAREQEREBERAREQEREBERATtU+r85P0V9z6rynMndN9pQz0"
                b"Z6ybszpg7XH7pxA2q8tNbdjvXtonZE2FAcvPNn3Yd7hjwQBoaWcR6pSnpitQSTuVpLnkY55B7Y8jmpsTW3+8b6zRf3zG6vomI9YT2W7cU7mFrLx9F/k5s/wCSH62r4cuaR1qONlP3cxOnZ+3B"
                b"LZfM3/jlRx0UiVn6xtrNI0sS6tq26XHrTGx069x42GQemAh9mZlF9LazmfTelP1LxNV7RupMuvVzFn0stS4yo1M0Hz3jk7c38+J0zXbvJED7qSy2srZsLaV1JqL1ZXZYTp5z7DJwR0x0xB620"
                b"Tye0zNqN2k0P4hHVL9tZlaXEtw4Xni1KFtuN9s+6GNuo+MBRa17hyt9petV05SxO7La8b0nH8yq0j9p061uw5VCCWy8y7ADc6D2NNliszu2lcdTfFZH+F9NiNo1s2hVh7fT2gA1sfDK8+uMev"
                b"zHYa39EUtXLfZFrrS2e2pzlJdFcSH4XMT6sxCrwPmlx7HOvGuAz8pIAfQNeGse9NtTtL9rxPNZLeSTzFFrtmNfSMohmOOdsi4Ox9FjXo7rStcu40T0jSS5b01p5omVl7S1w8POFhjO6uR0Y3M"
                b"/du75+fKVGwSy7F29RN2AOSu7sm6KDM4MAkD7Jn1PVEU7+K3n9mp7X7etX9oVX2lymPWGOq+UaXINszgG2i8aDkFZHhtraXNrL6nrCV/D9lPLlru5bhsUgi/st1aQ43N5SPUIDsvho3FUWaz+"
                b"U7ZrS1H7LwkUNNjiprbxbzd07+1Bb8Wtx6N2nAHZzfoOAQkgffvpdSrlej4bJ7fq+qxpN7iJc011NaS2E98zaaOTIuWvLZjIxqcHw55+xr8hmk6SvVZ7S1S30w5kvfFjSdici6hmZg7Mx2CNv"
                b"/uOd7ZrW09n9nS2/VftJIP0TT9jTa8EfSzyWXu4pPr+tY8ZWZuZjY6McHY0fZlflFmq6/b1uy+z7SdvUPq9S3dS3fTavUNHdqyxvDwkMxssf03JblHHPfPiOP11vH9O+r9OfN2kl36PaIt7Z4"
                b"yTzSbT7W0cETEuBxjI0Yg9v04zqzN7/ANOa5S9R+5+h9P0/UrGm8W6dJp7C2lzcs9nZ5+RqAdfMT0BiuQg9FxjjG+Y7b0vp3T7Z7Rf3Mdlp/pxl0RHVVuPf1rWbN2i+XstgS+3vronpVGWLj4"
                b"c0uqPi3i3oNBgNti6szPKCM8HYjUgxt5/X3V3i9TbGmrW3jdx6p9Q93UdIuBFNPvtF2DdnsVXZWTuCYV274cRKzwI4B0vJ4mlLQ0j0j1DUr0j07a60tbncs8D+WYy9SeZgDj41kHv4HGvGrI0"
                b"x0dYNTDTbcL260tnly71t5Xd8DyCrIkifZ4Z0tLXe1i2o0j0lpI6lS80dSe5n+2kgZgY9N2HC3Q8YHyzEQ8Mml9ZnWZV1W3U6uNN7pTV7h6rq2mjS7W5LHkNra1Y6aYyf0zu9UR7p6xOxmV11"
                b"qb9P1G72s9OsbC28VyvdTLZnOZomkaN8Ryqq6n0/SrG9Tt7vdVlr70/wCivb6nYRaC+yRjs7SyEHTKciM8DgbOcM8GOFI6RF9R0bqdey7zwvE9rcyNsB9Iy6MT09mNdrrnSlTr/W2i7x2fQdH"
                b"q2ltnrLRcNiSNGDHBPoOfE6n1PdtNtTsr7XaaC4167hkdR0W+lvp7QvLHbyMv3GZOY5mAefgH1bfh+iyiIogCIiAiIgIiICIiAiIgIiICIiAiIgIiICIiAiIgIiICIiAiIgIiICIiAiIgIiI"
                b"CIoih//2Q=="
            )
            placeholder.write_bytes(jpeg_data)
        return placeholder
