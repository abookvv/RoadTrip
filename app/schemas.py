from datetime import date, datetime
from pydantic import BaseModel, Field, ConfigDict


class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=255, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=6, max_length=128)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str


class PlaceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    region: str
    lat: float
    lon: float
    description: str
    category: str
    cuisine: str | None = None


class PointIn(BaseModel):
    name: str
    lat: float
    lon: float
    description: str = ""
    place_id: int | None = None


class PointOut(PointIn):
    model_config = ConfigDict(from_attributes=True)
    order: int


class BuildRequest(BaseModel):
    """Параметры поездки (B-02). regions обязателен: без него построение не запускается."""
    regions: list[str] = Field(min_length=1, description="Города/регионы, например ['Москва','Суздаль']")
    start_date: date | None = None
    end_date: date | None = None
    rest_type: str | None = Field(None, description="history | culture | nature | active | relax")
    cuisine: str | None = None
    max_points: int = Field(7, ge=2, le=20)


class BuiltRoute(BaseModel):
    points: list[PointOut]
    distance_km: float
    params: dict
    warnings: list[str] = []


class RouteSave(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    params: dict = {}
    points: list[PointIn] = Field(min_length=1)


class RoutePointsUpdate(BaseModel):
    points: list[PointIn] = Field(min_length=1)


class RouteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    params: dict
    distance_km: float
    created_at: datetime
    points: list[PointOut]
