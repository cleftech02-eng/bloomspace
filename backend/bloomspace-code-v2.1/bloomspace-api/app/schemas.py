# Pydantic models: they check data coming IN and shape data going OUT.
from enum import Enum
from pydantic import BaseModel, EmailStr, Field

class Track(str, Enum):
    product_design = "product_design"
    programme_coordinator = "programme_coordinator"

class SignupIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8)
    track: Track
    invite_code: str

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class EmailIn(BaseModel):
    email: EmailStr

class VerifyIn(BaseModel):
    email: EmailStr
    code: str = Field(min_length=6, max_length=6)

class GoogleIn(BaseModel):
    id_token: str
    track: Track | None = None            # needed only the first time (sign-up)
    invite_code: str | None = None


class DeliverableIn(BaseModel):
    name: str
    value: str | dict | None = None   # file: {"filename", "size_bytes"}; link: "https://..."; tool: text


class SubmitIn(BaseModel):
    deliverables: list[DeliverableIn]
