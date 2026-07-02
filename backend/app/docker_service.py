import time
import uuid

import docker
from docker.errors import NotFound

from . import config
from .models import ContainerCreateRequest, ContainerInfo
from .redis_store import ContainerRecord, store

ALLOWED_IMAGES = {"nginx", "ubuntu", "python", "redis", "alpine"}
MIN_CPU, MAX_CPU = 0.5, 2.0
MIN_MEMORY_MB, MAX_MEMORY_MB = 128, 2048

# nginx/redis stay running via their own default entrypoint. The other
# images' default command exits immediately with no TTY, so they need an
# explicit long-running command to stay "up" for this app's list/stop/delete
# flow to mean anything. Looked up by logical image name (e.g. "ubuntu"),
# so it applies the same way on create and on resume-from-committed-image.
KEEPALIVE_COMMAND = {
    "ubuntu": ["sleep", "infinity"],
    "alpine": ["sleep", "infinity"],
    "python": ["sleep", "infinity"],
}

client = docker.from_env()


def create_container(req: ContainerCreateRequest) -> ContainerInfo:
    if req.image not in ALLOWED_IMAGES:
        raise ValueError(f"허용되지 않은 이미지입니다: {req.image}")
    if not (MIN_CPU <= req.cpu <= MAX_CPU):
        raise ValueError(f"CPU는 {MIN_CPU}~{MAX_CPU} 코어 사이여야 합니다")
    if not (MIN_MEMORY_MB <= req.memory_mb <= MAX_MEMORY_MB):
        raise ValueError(f"메모리는 {MIN_MEMORY_MB}~{MAX_MEMORY_MB}MB 사이여야 합니다")

    app_id = uuid.uuid4().hex
    name = f"container-maker-{app_id[:8]}"
    container = client.containers.run(
        req.image,
        command=KEEPALIVE_COMMAND.get(req.image),
        name=name,
        detach=True,
        labels={
            config.LABEL_KEY: config.LABEL_VALUE,
            config.ROLE_LABEL_KEY: config.ROLE_USER,
            config.APP_ID_LABEL_KEY: app_id,
        },
        nano_cpus=int(req.cpu * 1_000_000_000),
        mem_limit=f"{req.memory_mb}m",
    )
    record = ContainerRecord(
        app_id=app_id,
        docker_id=container.id,
        name=name,
        image=req.image,
        cpu=req.cpu,
        memory_mb=req.memory_mb,
        status="running",
        created_at=time.time(),
    )
    store.save(record)
    return _info_from_docker(record, container)


def list_containers() -> list[ContainerInfo]:
    infos = []
    for record in store.list_all():
        if record.status == "running" and record.docker_id:
            try:
                container = client.containers.get(record.docker_id)
                infos.append(_info_from_docker(record, container))
            except NotFound:
                infos.append(_info_from_record(record, status_override="error"))
        else:
            infos.append(_info_from_record(record))
    return infos


def stop_container(app_id: str) -> None:
    record = _get_owned_record(app_id)
    if record.status == "pending":
        raise ValueError("대기 중인 컨테이너는 중지할 수 없습니다")
    client.containers.get(record.docker_id).stop()


def delete_container(app_id: str) -> None:
    record = _get_owned_record(app_id)
    if record.status == "running" and record.docker_id:
        try:
            container = client.containers.get(record.docker_id)
            container.stop()
            container.remove()
        except NotFound:
            pass
    if record.committed_image_tag:
        try:
            client.images.remove(record.committed_image_tag, force=True)
        except Exception:
            pass  # image may already be gone; deletion should still succeed
    store.delete(app_id)


def resume_container(app_id: str) -> ContainerInfo:
    record = _get_owned_record(app_id)
    if record.status != "pending":
        raise ValueError("실행 중인 컨테이너입니다")

    container = client.containers.run(
        record.committed_image_tag,
        command=KEEPALIVE_COMMAND.get(record.image),
        name=record.name,
        detach=True,
        labels={
            config.LABEL_KEY: config.LABEL_VALUE,
            config.ROLE_LABEL_KEY: config.ROLE_USER,
            config.APP_ID_LABEL_KEY: app_id,
        },
        nano_cpus=int(record.cpu * 1_000_000_000),
        mem_limit=f"{record.memory_mb}m",
    )
    record.status = "running"
    record.docker_id = container.id
    record.low_cpu_since = None
    store.save(record)
    return _info_from_docker(record, container)


def _get_owned_record(app_id: str) -> ContainerRecord:
    record = store.get(app_id)
    if record is None:
        raise ValueError("컨테이너를 찾을 수 없습니다")
    return record


def _info_from_docker(record: ContainerRecord, container) -> ContainerInfo:
    return ContainerInfo(
        id=record.app_id,
        name=record.name,
        image=record.image,
        status=container.status,
        cpu=record.cpu,
        memory_mb=record.memory_mb,
    )


def _info_from_record(record: ContainerRecord, status_override: str | None = None) -> ContainerInfo:
    return ContainerInfo(
        id=record.app_id,
        name=record.name,
        image=record.image,
        status=status_override or record.status,
        cpu=record.cpu,
        memory_mb=record.memory_mb,
    )
