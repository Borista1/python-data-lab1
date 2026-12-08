from pydantic import BaseModel, ConfigDict, Field


class PredictIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=250)
    iso2: str = Field(pattern=r"^[A-Z]{2}$")
    feature_code: str = Field(pattern=r"^PPL[A-Z0-9]{0,3}$")
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    dem: float | None = Field(default=None, ge=-500, le=9000)


class Prediction(BaseModel):
    prediction: float
    model_version: str


class Health(BaseModel):
    status: str
    model_loaded: bool
    rows: int
    model_version: str


class Group(BaseModel):
    count: int
    median: float
    mean: float
    missing_share: float


class Importance(BaseModel):
    feature: str
    importance: float
