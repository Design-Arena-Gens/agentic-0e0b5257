from __future__ import annotations

import asyncio
from pathlib import Path

from gtts import gTTS

from app.utils.files import ensure_dir


async def synthesize_text(text: str, output_path: Path, voice: str = "en") -> Path:
    ensure_dir(output_path.parent)
    loop = asyncio.get_running_loop()

    def _synthesize() -> None:
        tts = gTTS(text=text, lang=voice)
        tts.save(str(output_path))

    await loop.run_in_executor(None, _synthesize)
    return output_path
