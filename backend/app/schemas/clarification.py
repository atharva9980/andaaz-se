from pydantic import BaseModel, Field


class ClarificationRequest(BaseModel):

    answers: dict[str, str] = Field(
        default_factory=dict
    )