import asyncio
import contextlib
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from . import docker_service, idle_reclaim, redis_infra
from .models import ContainerCreateRequest, ContainerInfo


@asynccontextmanager
async def lifespan(app: FastAPI):
    redis_infra.ensure_redis_running(docker_service.client)
    task = asyncio.create_task(idle_reclaim.run_forever())
    yield
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task


app = FastAPI(title="container-maker", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/containers", response_model=ContainerInfo)
def create_container(req: ContainerCreateRequest):
    try:
        return docker_service.create_container(req)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/containers", response_model=list[ContainerInfo])
def list_containers():
    return docker_service.list_containers()


@app.post("/containers/{app_id}/stop")
def stop_container(app_id: str):
    try:
        docker_service.stop_container(app_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "stopped"}


@app.delete("/containers/{app_id}")
def delete_container(app_id: str):
    try:
        docker_service.delete_container(app_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return {"status": "deleted"}


@app.post("/containers/{app_id}/resume", response_model=ContainerInfo)
def resume_container(app_id: str):
    try:
        return docker_service.resume_container(app_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
