from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Model:
    id: str
    name: str


@dataclass(frozen=True, slots=True)
class UploadedFile:
    id: str
    filename: str
