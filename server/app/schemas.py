"""Request bodies for the JSON API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ProfileIn(BaseModel):
    profile: str


class AnchorIn(BaseModel):
    lat: float | None = Field(None, ge=-90, le=90)
    lon: float | None = Field(None, ge=-180, le=180)


class NodeNameIn(BaseModel):
    name: str = Field("", max_length=40)


class MemberIn(BaseModel):
    email: str = Field("", max_length=120)
    role: str


class MemberUpdateIn(BaseModel):
    role: str | None = None
    notify_email: bool | None = None
    notify_telegram: bool | None = None


class GatewayIn(BaseModel):
    name: str = Field("Gateway", max_length=40)


class MeUpdateIn(BaseModel):
    name: str | None = Field(None, max_length=60)
    telegram_chat_id: str | None = Field(None, max_length=64)
    current_password: str | None = None
    new_password: str | None = Field(None, min_length=8, max_length=200)
