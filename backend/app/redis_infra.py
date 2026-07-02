import socket

import docker
from docker.errors import NotFound

from . import config


def ensure_redis_running(docker_client: docker.DockerClient) -> None:
    try:
        existing = docker_client.containers.get(config.REDIS_INFRA_CONTAINER_NAME)
        if existing.status != "running":
            existing.start()
        return
    except NotFound:
        pass

    own_container = docker_client.containers.get(socket.gethostname())
    network_name = next(iter(own_container.attrs["NetworkSettings"]["Networks"]))

    docker_client.containers.run(
        "redis:latest",
        name=config.REDIS_INFRA_CONTAINER_NAME,
        detach=True,
        network=network_name,
        volumes={config.REDIS_VOLUME_NAME: {"bind": "/data", "mode": "rw"}},
        command=["redis-server", "--appendonly", "yes"],
        labels={
            config.LABEL_KEY: config.LABEL_VALUE,
            config.ROLE_LABEL_KEY: config.ROLE_INFRA,
        },
        restart_policy={"Name": "unless-stopped"},
    )
