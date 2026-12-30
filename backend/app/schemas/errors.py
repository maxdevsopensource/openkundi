from pydantic import BaseModel


class ErrorDetail(BaseModel):
    field: str | None = None
    code: str
    message: str


class ErrorPayload(BaseModel):
    code: str
    message: str
    request_id: str
    details: list[ErrorDetail] | None = None


class ErrorEnvelope(BaseModel):
    error: ErrorPayload
