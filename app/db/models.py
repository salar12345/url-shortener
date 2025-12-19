from sqlmodel import SQLModel, Field
from datetime import datetime
from typing import Optional

class ShortURL(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    original_url: str
    short_code: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

class URLAccessLog(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    short_code: str = Field(index=True)
    ip_address: str
    accessed_at: datetime = Field(default_factory=datetime.utcnow)