from pydantic import BaseModel


class ContainerCreateRequest(BaseModel):
    image: str
    cpu: float
    memory_mb: int


class ContainerInfo(BaseModel):
    id: str  # app-level id, stable across suspend/resume — NOT the docker container id
    name: str
    image: str
    status: str  # docker status when running, or "pending" when reclaimed
    cpu: float
    memory_mb: int
