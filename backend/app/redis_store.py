import time
from dataclasses import asdict, dataclass

import redis

from . import config


def _key(app_id: str) -> str:
    return f"container:{app_id}"


@dataclass
class ContainerRecord:
    app_id: str
    docker_id: str
    name: str
    image: str
    cpu: float
    memory_mb: int
    status: str  # "running" | "pending"
    committed_image_tag: str = ""
    low_cpu_since: float | None = None
    created_at: float = 0.0
    updated_at: float = 0.0


def _serialize(record: ContainerRecord) -> dict[str, str]:
    data = asdict(record)
    data["low_cpu_since"] = "" if record.low_cpu_since is None else str(record.low_cpu_since)
    return {k: str(v) for k, v in data.items()}


def _deserialize(data: dict[str, str]) -> ContainerRecord:
    return ContainerRecord(
        app_id=data["app_id"],
        docker_id=data["docker_id"],
        name=data["name"],
        image=data["image"],
        cpu=float(data["cpu"]),
        memory_mb=int(data["memory_mb"]),
        status=data["status"],
        committed_image_tag=data.get("committed_image_tag", ""),
        low_cpu_since=float(data["low_cpu_since"]) if data.get("low_cpu_since") else None,
        created_at=float(data.get("created_at", 0)),
        updated_at=float(data.get("updated_at", 0)),
    )


class RedisStore:
    def __init__(self):
        self._r = redis.Redis(
            host=config.REDIS_INFRA_CONTAINER_NAME, port=config.REDIS_PORT, decode_responses=True
        )

    def get(self, app_id: str) -> ContainerRecord | None:
        data = self._r.hgetall(_key(app_id))
        return _deserialize(data) if data else None

    def save(self, record: ContainerRecord) -> None:
        record.updated_at = time.time()
        self._r.hset(_key(record.app_id), mapping=_serialize(record))

    def delete(self, app_id: str) -> None:
        self._r.delete(_key(app_id))

    def list_all(self) -> list[ContainerRecord]:
        records = []
        for key in self._r.scan_iter(match="container:*"):
            data = self._r.hgetall(key)
            if data:
                records.append(_deserialize(data))
        return records


store = RedisStore()
