"""
FastAPI Web API for App-Builder.

Provides REST endpoints and WebSocket for real-time project generation.
"""

import asyncio
import time
import uuid
import zipfile
from datetime import datetime
from io import BytesIO
from pathlib import Path

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles

from agent.graph import run_coder_task_with_healing, run_planner_and_architect
from agent.templates import get_template, list_templates
from agent.tools import read_file, set_project_dir
from web.models import (
    BuildProgress,
    BuildRequest,
    BuildResult,
    BuildStatus,
    FileInfo,
    TemplateInfo,
)

# Store active jobs
active_jobs: dict[str, dict] = {}

# Create FastAPI app
app = FastAPI(
    title="App-Builder API",
    description="AI-Driven Project Generator API",
    version="1.0.0",
)

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, WebSocket] = {}

    async def connect(self, job_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[job_id] = websocket

    def disconnect(self, job_id: str):
        if job_id in self.active_connections:
            del self.active_connections[job_id]

    async def send_progress(self, job_id: str, progress: BuildProgress):
        if job_id in self.active_connections:
            try:
                await self.active_connections[job_id].send_json(progress.model_dump(mode="json"))
            except Exception:
                self.disconnect(job_id)


manager = ConnectionManager()


# ============================================================
# REST Endpoints
# ============================================================


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.get("/api/templates", response_model=list[TemplateInfo])
async def get_templates():
    """Get all available project templates."""
    templates = list_templates()
    return [
        TemplateInfo(
            name=key,
            display_name=tmpl.name,
            description=tmpl.description,
            techstack=tmpl.techstack,
            features=tmpl.features,
        )
        for key, tmpl in zip(
            ["fastapi", "flask", "cli-tool", "data-pipeline", "discord-bot"],
            templates,
            strict=False,
        )
    ]


@app.post("/api/build", response_model=dict)
async def start_build(request: BuildRequest):
    """Start a new project build job."""
    job_id = str(uuid.uuid4())[:8]

    # Get prompt (from template or direct)
    if request.template:
        tmpl = get_template(request.template)
        if tmpl is None:
            raise HTTPException(status_code=400, detail=f"Template '{request.template}' not found")
        prompt = tmpl.generate_prompt(request.customization)
    else:
        prompt = request.prompt

    # Initialize job
    active_jobs[job_id] = {
        "status": BuildStatus.PENDING,
        "prompt": prompt,
        "started_at": time.time(),
        "files": [],
        "error": None,
        "project_dir": None,  # Will be set during build
    }

    # Start build in background
    asyncio.create_task(run_build(job_id, prompt))

    return {"job_id": job_id, "status": "started"}


@app.get("/api/status/{job_id}", response_model=BuildResult)
async def get_status(job_id: str):
    """Get the status of a build job."""
    if job_id not in active_jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = active_jobs[job_id]

    return BuildResult(
        job_id=job_id,
        status=job["status"],
        project_name=job.get("project_name"),
        description=job.get("description"),
        techstack=job.get("techstack"),
        files=[FileInfo(path=f["path"], purpose=f["purpose"]) for f in job.get("files", [])],
        error=job.get("error"),
        duration_seconds=time.time() - job["started_at"],
    )


@app.get("/api/download/{job_id}")
async def download_project(job_id: str):
    """Download the generated project as a ZIP file."""
    if job_id not in active_jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = active_jobs[job_id]
    if job["status"] != BuildStatus.COMPLETED:
        raise HTTPException(status_code=400, detail="Build not completed")

    # Get the project directory for this job
    project_dir = job.get("project_dir")
    if not project_dir:
        raise HTTPException(status_code=500, detail="Project directory not found")

    # Create ZIP in memory
    zip_buffer = BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        project_path = Path(project_dir)
        if project_path.exists():
            for file_path in project_path.rglob("*"):
                if file_path.is_file():
                    arcname = file_path.relative_to(project_path)
                    zf.write(file_path, arcname)

    zip_buffer.seek(0)

    project_name = job.get("project_name", "project")
    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename={project_name}.zip"},
    )


@app.get("/api/file/{job_id}/{file_path:path}")
async def get_file_content(job_id: str, file_path: str):
    """Get the content of a generated file."""
    if job_id not in active_jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = active_jobs[job_id]
    project_dir = job.get("project_dir")
    if not project_dir:
        raise HTTPException(status_code=500, detail="Project directory not found")

    full_path = Path(project_dir) / file_path
    if not full_path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    try:
        content = full_path.read_text(encoding="utf-8")
        return {"path": file_path, "content": content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/preview/{job_id}/{file_path:path}")
async def preview_file(job_id: str, file_path: str):
    """
    Serve generated files for live preview with correct MIME types.
    Use this endpoint in an iframe to preview the generated project.
    """
    from fastapi.responses import Response
    import mimetypes
    
    if job_id not in active_jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = active_jobs[job_id]
    project_dir = job.get("project_dir")
    if not project_dir:
        raise HTTPException(status_code=500, detail="Project directory not found")

    # Default to index.html if no path specified
    if not file_path or file_path == "":
        file_path = "index.html"

    full_path = Path(project_dir) / file_path
    if not full_path.exists():
        raise HTTPException(status_code=404, detail=f"File not found: {file_path}")

    # Determine MIME type
    mime_type, _ = mimetypes.guess_type(str(full_path))
    if mime_type is None:
        mime_type = "text/plain"

    try:
        content = full_path.read_bytes()
        return Response(content=content, media_type=mime_type)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/preview-url/{job_id}")
async def get_preview_url(job_id: str):
    """Get the preview URL for a completed build."""
    if job_id not in active_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = active_jobs[job_id]
    if job["status"] != BuildStatus.COMPLETED:
        raise HTTPException(status_code=400, detail="Build not completed")
    
    return {
        "preview_url": f"/api/preview/{job_id}/index.html",
        "files": job.get("files", [])
    }


# ============================================================
# WebSocket for real-time progress
# ============================================================


@app.websocket("/ws/{job_id}")
async def websocket_endpoint(websocket: WebSocket, job_id: str):
    """WebSocket endpoint for real-time build progress."""
    await manager.connect(job_id, websocket)
    try:
        while True:
            # Keep connection alive, wait for messages
            data = await websocket.receive_text()
            # Client can send "ping" to keep alive
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect(job_id)


# ============================================================
# Build execution
# ============================================================


async def run_build(job_id: str, prompt: str):
    """Execute the build process and send progress updates."""
    job = active_jobs[job_id]

    try:
        # Update status: Planning
        job["status"] = BuildStatus.PLANNING
        await manager.send_progress(
            job_id,
            BuildProgress(
                job_id=job_id,
                status=BuildStatus.PLANNING,
                message="Running planner and architect...",
                progress_percent=10,
            ),
        )

        # Run planner and architect
        plan, task_plan = await asyncio.to_thread(run_planner_and_architect, prompt)

        job["project_name"] = plan.name
        job["description"] = plan.description
        job["techstack"] = plan.techstack
        job["files"] = [{"path": step.filepath, "purpose": step.task_description[:100]} for step in task_plan.implementation_steps]

        # Set up project directory with the project name
        project_dir = set_project_dir(plan.name)
        job["project_dir"] = project_dir

        # Update status: Coding
        job["status"] = BuildStatus.CODING
        total_files = len(task_plan.implementation_steps)

        await manager.send_progress(
            job_id,
            BuildProgress(
                job_id=job_id,
                status=BuildStatus.CODING,
                message=f"Generating {total_files} files in {Path(project_dir).name}...",
                progress_percent=20,
                files_total=total_files,
            ),
        )

        # Generate each file
        failed_files = []
        for i, step in enumerate(task_plan.implementation_steps):
            current_file = step.filepath

            await manager.send_progress(
                job_id,
                BuildProgress(
                    job_id=job_id,
                    status=BuildStatus.CODING,
                    message=f"Writing {current_file} ({i+1}/{total_files})...",
                    progress_percent=20 + int(70 * ((i + 1) / total_files)),
                    current_file=current_file,
                    files_completed=i,
                    files_total=total_files,
                ),
            )

            try:
                # Read existing content (if any)
                existing = read_file.invoke({"filename": current_file})

                # Run coder task
                result = await asyncio.to_thread(run_coder_task_with_healing, step.task_description, current_file, existing)

                # Check if file was actually written
                if result and "Warning" in str(result):
                    failed_files.append(current_file)
            except Exception as file_error:
                # Log but continue with other files
                import logging
                logging.getLogger(__name__).error(f"Failed to generate {current_file}: {file_error}")
                failed_files.append(current_file)
                await manager.send_progress(
                    job_id,
                    BuildProgress(
                        job_id=job_id,
                        status=BuildStatus.CODING,
                        message=f"Error generating {current_file}, continuing...",
                        progress_percent=20 + int(70 * ((i + 1) / total_files)),
                        current_file=current_file,
                        files_completed=i,
                        files_total=total_files,
                    ),
                )

        # Report any failures
        if failed_files:
            import logging
            logging.getLogger(__name__).warning(f"Build completed with {len(failed_files)} failed files: {failed_files}")

        # Completed
        job["status"] = BuildStatus.COMPLETED
        await manager.send_progress(
            job_id,
            BuildProgress(
                job_id=job_id,
                status=BuildStatus.COMPLETED,
                message=f"Build completed! Project saved to {Path(project_dir).name}",
                progress_percent=100,
                files_completed=total_files,
                files_total=total_files,
            ),
        )

    except Exception as e:
        job["status"] = BuildStatus.FAILED
        job["error"] = str(e)
        await manager.send_progress(
            job_id,
            BuildProgress(
                job_id=job_id,
                status=BuildStatus.FAILED,
                message=f"Build failed: {str(e)}",
                progress_percent=0,
            ),
        )


# ============================================================
# Static files (frontend)
# ============================================================

# Serve frontend build (after building React app)
frontend_path = Path(__file__).parent / "frontend" / "dist"
if frontend_path.exists():
    app.mount("/", StaticFiles(directory=str(frontend_path), html=True), name="frontend")


# ============================================================
# Main entry point
# ============================================================

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
