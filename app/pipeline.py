from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from app.config import settings
from app.generator.script import build_script
from app.generator.tts import synthesize_text
from app.models import ListingNarration, Listing
from app.renderer.video import build_video
from app.scraper.keyword import KeywordScraper
from app.utils.files import ensure_dir, write_json


@dataclass
class PipelineResult:
    keyword: str
    listings: Sequence[Listing]
    narrations: Sequence[ListingNarration]
    video_path: Path
    manifest_path: Path


class VideoPipeline:
    def __init__(self) -> None:
        self.scraper = KeywordScraper()

    async def run(self, keyword: str) -> PipelineResult:
        output_dir = ensure_dir(settings.output_root / self._slugify(keyword))
        listings = await self.scraper.fetch(keyword, settings.max_listings)
        narrations = await self._create_narrations(listings, keyword, output_dir)
        loop = asyncio.get_running_loop()
        video_path = await loop.run_in_executor(
            None, lambda: build_video(narrations, output_dir / "video.mp4", resolution=(960, 540))
        )
        manifest_path = output_dir / "data.json"
        write_json(
            manifest_path,
            {
                "keyword": keyword,
                "listings": [
                    {
                        "title": listing.title,
                        "address": listing.address,
                        "price": listing.price,
                        "beds": listing.beds,
                        "baths": listing.baths,
                        "description": listing.description,
                        "images": [str(img.local_path) for img in listing.images],
                    }
                    for listing in listings
                ],
                "video": str(video_path),
            },
        )
        return PipelineResult(keyword, listings, narrations, video_path, manifest_path)

    async def _create_narrations(
        self,
        listings: Sequence[Listing],
        keyword: str,
        output_dir: Path,
    ) -> list[ListingNarration]:
        narrations: list[ListingNarration] = []
        tasks = []
        for idx, listing in enumerate(listings, start=1):
            script = build_script(listing, keyword)
            audio_path = output_dir / "audio" / f"listing_{idx}.mp3"
            tasks.append(self._build_narration(listing, script, audio_path))
        narrations = await asyncio.gather(*tasks)
        return list(narrations)

    async def _build_narration(
        self,
        listing: Listing,
        script: str,
        audio_path: Path,
    ) -> ListingNarration:
        audio_file = await synthesize_text(script, audio_path)
        from moviepy.audio.io.AudioFileClip import AudioFileClip

        clip = AudioFileClip(str(audio_file))
        duration = clip.duration
        clip.close()
        return ListingNarration(listing=listing, script=script, audio_path=audio_file, duration=duration)

    @staticmethod
    def _slugify(value: str) -> str:
        import re

        cleaned = re.sub(r"[^a-zA-Z0-9\-]+", "-", value.lower()).strip("-")
        return cleaned or "query"
