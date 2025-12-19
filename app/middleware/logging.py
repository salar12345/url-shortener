from datetime import datetime
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from app.db.session import AsyncSessionLocal
from app.db.models import URLAccessLog


class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)

        if request.method == "GET" and response.status_code == 301:
            short_code = request.url.path.lstrip("/")
            client_ip = request.client.host if request.client else "unknown"

            async with AsyncSessionLocal() as session:
                session.add(
                    URLAccessLog(
                        short_code=short_code,
                        ip_address=client_ip,
                        accessed_at=datetime.utcnow(),
                    )
                )
                await session.commit()

        return response


def add_logging_middleware(app):
    app.add_middleware(LoggingMiddleware)
