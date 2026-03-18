from pydantic import BaseModel


class Voice(BaseModel):
    name: str
    languages: list[str]
    speakers: list[str]


class PreviewRequest(BaseModel):
    voice: str
    text: str = "Hello, this is a preview of my voice."


class SelectedVoice(BaseModel):
    voice: str
