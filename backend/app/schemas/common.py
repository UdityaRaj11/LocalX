"""Common metadata schemas."""

from pydantic import BaseModel


class PilotOption(BaseModel):
    code: str
    label: str


class PilotMetaOut(BaseModel):
    city: str
    categories: list[PilotOption]
    pincode_clusters: list[PilotOption]
