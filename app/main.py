from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.config import settings
from app.pipeline import PipelineResult, VideoPipeline
from app.web.schemas import GenerateRequest, GenerateResponse, ListingSummary

app = FastAPI(title="One-Click Real Estate Video")
pipeline = VideoPipeline()

templates_env = Environment(
    loader=FileSystemLoader(str(Path(__file__).parent / "templates")),
    autoescape=select_autoescape(["html", "xml"]),
)


class JobRegistry:
    def __init__(self) -> None:
        self._jobs: dict[str, asyncio.Task[PipelineResult]] = {}

    def submit(self, keyword: str) -> asyncio.Task[PipelineResult]:
        job = asyncio.create_task(pipeline.run(keyword))
        self._jobs[keyword] = job
        return job

    def get(self, keyword: str) -> asyncio.Task[PipelineResult] | None:
        return self._jobs.get(keyword)


jobs = JobRegistry()


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    template = templates_env.get_template("index.html")
    return HTMLResponse(template.render())


@app.post("/api/generate", response_model=GenerateResponse)
async def generate_video(payload: GenerateRequest) -> GenerateResponse:
    keyword = payload.keyword.strip()
    if not keyword:
        raise HTTPException(status_code=400, detail="Keyword is required.")
    job = jobs.get(keyword)
    if job is None:
        job = jobs.submit(keyword)
    try:
        result = await job
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    listings = [
        ListingSummary(
            title=item.listing.title,
            address=item.listing.address,
            price=item.listing.price,
            beds=item.listing.beds,
            baths=item.listing.baths,
            description=item.listing.description,
            image=str(item.listing.images[0].local_path) if item.listing.images else None,
        )
        for item in result.narrations
    ]
    return GenerateResponse(
        keyword=result.keyword,
        video_path=str(result.video_path),
        manifest_path=str(result.manifest_path),
        listings=listings,
    )


@app.get("/api/video")
async def stream_video(path: str) -> FileResponse:
    file_path = Path(path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Video not found.")
    return FileResponse(file_path)


static_dir = Path(__file__).parent / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
