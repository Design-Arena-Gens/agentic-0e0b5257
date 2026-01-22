from __future__ import annotations

from pathlib import Path
from typing import Iterable, Sequence

import imageio_ffmpeg
import numpy as np
from moviepy.audio.AudioClip import AudioClip, CompositeAudioClip
from moviepy.audio.fx import all as afx
from moviepy.audio.io.AudioFileClip import AudioFileClip
from moviepy.editor import ImageClip, concatenate_audioclips, concatenate_videoclips

from app.config import settings
from app.models import ListingNarration
from app.utils.files import ensure_dir


def ensure_background_track(duration: float) -> Path:
    ensure_dir(settings.background_music_path.parent)
    if settings.background_music_path.exists():
        return settings.background_music_path
    sample_rate = 44100
    padded_duration = max(duration + 15.0, 75.0)
    t = np.linspace(0, padded_duration, int(sample_rate * padded_duration))
    freqs = [220, 261.63, 329.63, 392.0]
    waveform = sum(np.sin(2 * np.pi * f * t) for f in freqs) / len(freqs)
    envelope = np.minimum(1.0, np.linspace(0, 1, waveform.size) * 0.05 + 0.95)
    waveform *= envelope * 0.2

    def make_frame(get_t):
        if np.isscalar(get_t):
            idx = min(int(get_t * sample_rate), waveform.size - 1)
            return float(waveform[idx])
        arr = np.asarray(get_t)
        idxs = np.clip((arr * sample_rate).astype(int), 0, waveform.size - 1)
        return waveform[idxs]

    clip = AudioClip(make_frame, duration=padded_duration, fps=sample_rate)
    clip.write_audiofile(
        str(settings.background_music_path),
        fps=sample_rate,
        codec="pcm_s16le",
        nbytes=2,
        bitrate=None,
        verbose=False,
        logger=None,
    )
    clip.close()
    return settings.background_music_path


def build_video(
    narrations: Sequence[ListingNarration],
    output_path: Path,
    resolution: tuple[int, int] = (1280, 720),
    fps: int = 15,
) -> Path:
    ensure_dir(output_path.parent)
    total_duration = sum(n.duration for n in narrations)
    bg_path = ensure_background_track(max(total_duration, 60.0))
    scene_clips: list[ImageClip] = []
    audio_clips: list[AudioFileClip] = []
    for narration in narrations:
        image = next((img.local_path for img in narration.listing.images if img.local_path), None)
        if image is None:
            continue
        base_clip = ImageClip(str(image)).set_duration(narration.duration)
        scale = max(resolution[0] / base_clip.w, resolution[1] / base_clip.h)
        scaled_clip = base_clip.resize(scale)
        ken_burns = scaled_clip.resize(
            lambda t: 1 + 0.08 * (t / max(narration.duration, 0.1))
        )
        img_clip = ken_burns.set_position(("center", "center"))
        img_clip = img_clip.on_color(size=resolution, color=(0, 0, 0))
        audio_clip = AudioFileClip(str(narration.audio_path))
        img_clip = img_clip.set_audio(audio_clip)
        scene_clips.append(img_clip)
        audio_clips.append(audio_clip)

    if not scene_clips:
        raise ValueError("No usable narrations to build a video.")

    video = concatenate_videoclips(scene_clips, method="compose")
    narration_audio = concatenate_audioclips(audio_clips)

    background = AudioFileClip(str(bg_path))
    background = background.fx(afx.audio_loop, duration=narration_audio.duration + 2)
    background = background.subclip(0, narration_audio.duration).volumex(0.15)
    composite_audio = CompositeAudioClip([background, narration_audio])

    video = video.set_audio(composite_audio)
    import os

    os.environ.setdefault("IMAGEIO_FFMPEG_EXE", imageio_ffmpeg.get_ffmpeg_exe())
    video.write_videofile(
        str(output_path),
        codec="libx264",
        audio_codec="aac",
        fps=fps,
        ffmpeg_params=["-preset", "medium"],
        verbose=False,
        logger=None,
    )

    video.close()
    narration_audio.close()
    background.close()
    composite_audio.close()
    for clip in scene_clips:
        clip.close()

    return output_path
