from pathlib import Path
from typing import Any

from fastapi import UploadFile
from pydantic import BaseModel


class FilePayload(BaseModel):
    """Carry a file name, content, and MIME type between modules."""

    filename: str
    content: dict | str | Any | bytes
    mime_type: str = "application/octet-stream"


class FilesData(BaseModel):
    files: list[FilePayload]


class SuccessFileServiceResponse(BaseModel):
    status: int
    detail: str | Path | None = None
    path: str


FILE = str | UploadFile | FilePayload
