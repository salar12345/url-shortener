from fastapi import APIRouter, Depends, HTTPException, Request

from fastapi.responses import RedirectResponse

from app.core.utils import encode_base62
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.db.session import get_session
from app.db.models import ShortURL, URLAccessLog
router = APIRouter()

@router.post("/shorten")
async def create_short_url(
    original_url: str,
    session: AsyncSession = Depends(get_session),
):
    stmt = select(ShortURL).where(ShortURL.original_url == original_url)
    result = await session.execute(stmt)
    existing = result.scalar_one_or_none()

    if existing:
        return {
            "short_url": existing.short_code,
            "original_url": existing.original_url,
        }

    new_url = ShortURL(original_url=original_url, short_code="")
    session.add(new_url)
    await session.flush()

    short_code = encode_base62(new_url.id)

    new_url.short_code = short_code
    await session.commit()
    await session.refresh(new_url)

    return {
        "short_url": short_code,
        "original_url": original_url,
    }

@router.get("/{short_code}")
async def redirect_to_url(
    short_code: str,
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    stmt = select(ShortURL).where(ShortURL.short_code == short_code)
    result = await session.execute(stmt)
    url = result.scalar_one_or_none()

    if not url:
        raise HTTPException(status_code=404, detail="Short URL not found")

    return RedirectResponse(
        url=url.original_url,
        status_code=301,
    )


@router.get("/stats/{short_code}")
async def get_url_stats(
    short_code: str,
    session: AsyncSession = Depends(get_session),
):
    # Ensure short URL exists
    result = await session.execute(
        select(ShortURL).where(ShortURL.short_code == short_code)
    )
    url = result.scalar_one_or_none()

    if not url:
        raise HTTPException(status_code=404, detail="Short URL not found")

    # Count total clicks
    total_clicks = await session.scalar(
        select(func.count()).where(URLAccessLog.short_code == short_code)
    )

    # Count unique visitors
    unique_visitors = await session.scalar(
        select(func.count(func.distinct(URLAccessLog.ip_address)))
        .where(URLAccessLog.short_code == short_code)
    )

    # Last access time
    last_access = await session.scalar(
        select(func.max(URLAccessLog.accessed_at))
        .where(URLAccessLog.short_code == short_code)
    )

    return {
        "short_code": short_code,
        "original_url": url.original_url,
        "total_clicks": total_clicks or 0,
        "unique_visitors": unique_visitors or 0,
        "last_accessed_at": last_access,
    }