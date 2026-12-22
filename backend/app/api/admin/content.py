import os
import uuid as uuid_lib

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin, get_db
from app.core.media import media_base_url
from app.models import WebsiteContent
from app.schemas import (
    WebsiteContentCreate,
    WebsiteContentRead,
    WebsiteContentUpdate,
)
from app.services import ContentService
from app.services.storage import save_media

router = APIRouter()

ALLOWED_IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
MAX_LOGO_BYTES = 5 * 1024 * 1024


def _save_content_logo(db: Session, url: str) -> WebsiteContent:
    row = db.scalar(
        select(WebsiteContent).where(WebsiteContent.content_key == "site.logo_url")
    )
    if row:
        row.text_value = url
        row.image_url = url
        row.content_type = "image"
        row.is_active = True
    else:
        row = WebsiteContent(
            content_key="site.logo_url",
            content_type="image",
            text_value=url,
            image_url=url,
            is_active=True,
        )
        db.add(row)
    db.flush()
    return row


@router.get("/", response_model=list[WebsiteContentRead])
def list_content(
    db: Session = Depends(get_db),
):
    contents = db.scalars(
        select(WebsiteContent).order_by(WebsiteContent.content_key)
    ).all()
    return [WebsiteContentRead.model_validate(c) for c in contents]


@router.post(
    "/", response_model=WebsiteContentRead, status_code=status.HTTP_201_CREATED
)
def create_content(
    payload: WebsiteContentCreate,
    db: Session = Depends(get_db),
):
    return ContentService(db).create_content(payload)


@router.patch("/{key}", response_model=WebsiteContentRead)
def update_content(
    key: str,
    payload: WebsiteContentUpdate,
    db: Session = Depends(get_db),
):
    return ContentService(db).update_content(key, payload)


@router.post("/{key}/image", response_model=WebsiteContentRead)
async def upload_content_image(
    key: str,
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    """Replace an image content item with an uploaded file (stored in object storage)."""
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    ext = os.path.splitext(file.filename or "image")[1].lower()
    if ext not in ALLOWED_IMAGE_EXT:
        raise HTTPException(status_code=400, detail="Unsupported image format")

    contents = await file.read()
    if len(contents) > MAX_LOGO_BYTES:
        raise HTTPException(status_code=400, detail="Image must be 5MB or smaller")

    unique_name = f"{uuid_lib.uuid4().hex}{ext}"
    url = save_media(
        contents,
        unique_name,
        "content",
        file.content_type,
        media_base_url(request),
    )
    row = ContentService(db).update_content(
        key,
        WebsiteContentUpdate(
            content_type="image",
            text_value=None,
            image_url=url,
        ),
    )
    return row


@router.post("/logo", response_model=WebsiteContentRead)
async def upload_logo(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    """Upload the storefront logo to object storage and point site.logo_url at it."""
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    ext = os.path.splitext(file.filename or "logo")[1].lower()
    if ext not in ALLOWED_IMAGE_EXT:
        raise HTTPException(status_code=400, detail="Unsupported image format")

    contents = await file.read()
    if len(contents) > MAX_LOGO_BYTES:
        raise HTTPException(status_code=400, detail="Logo must be 5MB or smaller")

    unique_name = f"{uuid_lib.uuid4().hex}{ext}"
    url = save_media(
        contents,
        unique_name,
        "branding",
        file.content_type,
        media_base_url(request),
    )
    row = _save_content_logo(db, url)
    db.commit()
    db.refresh(row)
    return row


@router.delete("/{key}")
def delete_content(
    key: str,
    db: Session = Depends(get_db),
):
    ContentService(db).delete_content(key)
    return {"detail": "Content deleted"}
