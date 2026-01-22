from __future__ import annotations

import asyncio
from pathlib import Path

import typer

from app.pipeline import VideoPipeline

app = typer.Typer(help="Generate real estate videos from keyword prompts.")


@app.command()
def generate(keyword: str) -> None:
    """Generate a video for the provided keyword."""

    async def _run() -> None:
        pipeline = VideoPipeline()
        result = await pipeline.run(keyword)
        typer.echo(f"Video ready: {result.video_path}")
        typer.echo(f"Manifest: {result.manifest_path}")

    asyncio.run(_run())


@app.command()
def serve(host: str = "0.0.0.0", port: int = 8000) -> None:
    """Start the web dashboard."""
    import uvicorn

    uvicorn.run("app.main:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    app()
