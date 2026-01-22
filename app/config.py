from pathlib import Path
from pydantic import BaseModel, Field


class Settings(BaseModel):
    output_root: Path = Field(default=Path("output"))
    max_listings: int = Field(default=4)
    tts_voice: str = Field(default="en")
    background_music_path: Path = Field(default=Path("assets") / "background_music.wav")


settings = Settings()
