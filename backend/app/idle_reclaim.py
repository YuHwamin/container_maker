import asyncio
import time

from docker.errors import NotFound

from . import config
from .docker_service import client as docker_client
from .redis_store import ContainerRecord, store

# In-memory only, keyed by docker_id — losing it on restart just costs one
# extra poll tick before idle tracking resumes for currently-running containers.
_last_sample: dict[str, tuple[int, int]] = {}


async def run_forever() -> None:
    while True:
        try:
            await asyncio.to_thread(_check_once)
        except Exception:
            # A single bad tick (Docker hiccup, Redis blip) must not kill the loop.
            pass
        await asyncio.sleep(config.CPU_POLL_INTERVAL_SECONDS)


def _check_once() -> None:
    for record in store.list_all():
        if record.status == "running":
            _check_one(record)


def _check_one(record: ContainerRecord) -> None:
    try:
        container = docker_client.containers.get(record.docker_id)
    except NotFound:
        return  # container vanished outside the app; leave record as-is

    if container.status != "running":
        return  # manually stopped (중지) is out of scope for idle-CPU reclaim

    stats = container.stats(stream=False)
    cpu_total = stats["cpu_stats"]["cpu_usage"]["total_usage"]
    system_total = stats["cpu_stats"]["system_cpu_usage"]
    online_cpus = stats["cpu_stats"].get("online_cpus") or len(
        stats["cpu_stats"]["cpu_usage"].get("percpu_usage") or [1]
    )

    prev = _last_sample.get(record.docker_id)
    _last_sample[record.docker_id] = (cpu_total, system_total)
    if prev is None:
        return  # first sample for this container; need a second tick for a valid delta

    cpu_delta = cpu_total - prev[0]
    system_delta = system_total - prev[1]
    if system_delta <= 0:
        return
    cpu_percent = (cpu_delta / system_delta) * online_cpus * 100.0

    now = time.time()
    if cpu_percent < config.IDLE_CPU_THRESHOLD_PERCENT:
        if record.low_cpu_since is None:
            record.low_cpu_since = now
            store.save(record)
        elif now - record.low_cpu_since >= config.IDLE_THRESHOLD_SECONDS:
            _suspend(record)
    elif record.low_cpu_since is not None:
        record.low_cpu_since = None
        store.save(record)


def _suspend(record: ContainerRecord) -> None:
    container = docker_client.containers.get(record.docker_id)
    tag = record.committed_image_tag or f"{config.COMMITTED_IMAGE_REPOSITORY}:{record.app_id}"
    repository, _, tag_only = tag.partition(":")
    container.commit(repository=repository, tag=tag_only)
    container.stop()
    container.remove()

    _last_sample.pop(record.docker_id, None)
    record.status = "pending"
    record.docker_id = ""
    record.committed_image_tag = tag
    record.low_cpu_since = None
    store.save(record)
