from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas import CategoryRead, ProductDetailRead, ProductRead
from app.services.catalogue import CatalogueService

router = APIRouter(prefix="/api/catalogue", tags=["catalogue"])


@router.get("/categories", response_model=list[CategoryRead])
def list_categories(db: Session = Depends(get_db)):
    service = CatalogueService(db)
    return service.list_categories()


@router.get("/products", response_model=list[ProductRead])
def list_products(
    request: Request,
    category: str | None = Query(default=None),
    featured: bool | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    service = CatalogueService(db)
    return service.list_products(
        category_slug=category,
        featured_only=featured or False,
        skip=skip,
        limit=limit,
        base_url=str(request.base_url).rstrip('/'),
    )


@router.get("/products/{slug}", response_model=ProductDetailRead)
def get_product(request: Request, slug: str, db: Session = Depends(get_db)):
    service = CatalogueService(db)
    return service.get_product_by_slug(slug, str(request.base_url).rstrip('/'))


@router.get("/products/{slug}/og", response_class=HTMLResponse)
def product_og_page(slug: str, db: Session = Depends(get_db)):
    service = CatalogueService(db)
    product = service.get_product_by_slug(slug)

    raw_image = product.primary_image_url or ''
    if not raw_image and product.images:
        raw_image = product.images[0].url
    if not raw_image:
        raw_image = 'https://images.unsplash.com/photo-1506744038136-46273834b3fb?w=1200&h=630&fit=crop'

    title = product.meta_title or product.name
    description = product.meta_description or product.name

    def esc(text):
        if not text:
            return ''
        return str(text).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;').replace("'", '&#039;')

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(title)} - Deckun</title>
  <meta name="description" content="{esc(description)}" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(description)}" />
  <meta property="og:type" content="product" />
  <meta property="og:url" content="https://deckun.in/products/{esc(slug)}" />
  <meta property="og:image" content="{esc(raw_image)}" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(title)}" />
  <meta name="twitter:description" content="{esc(description)}" />
  <meta name="twitter:image" content="{esc(raw_image)}" />
</head>
<body>
  <script>window.location.href = 'https://deckun.in/#/products/{esc(slug)}';</script>
</body>
</html>"""

    return HTMLResponse(content=html)
