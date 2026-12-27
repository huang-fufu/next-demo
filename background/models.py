from pydantic import BaseModel, Field

class AnalyzeRequest(BaseModel):
    text: str

class TrackRequest(BaseModel):
    event: str
    props: dict = Field(default_factory=dict)