from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    version: str


class VersionResponse(BaseModel):
    app_name: str
    version: str
    env: str

