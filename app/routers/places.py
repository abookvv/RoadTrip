from fastapi import APIRouter, Depends
from sqlalchemy import distinct, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Place
from ..schemas import PlaceOut

router = APIRouter(prefix="/api", tags=["places"])


@router.get("/regions", response_model=list[str])
def regions(db: Session = Depends(get_db)):
    """Список городов/регионов, для которых есть данные (для выпадающего списка в форме)."""
    return sorted(db.scalars(select(distinct(Place.region))).all())


@router.get("/places", response_model=list[PlaceOut])
def places(region: str | None = None, category: str | None = None, db: Session = Depends(get_db)):
    q = select(Place)
    if region:
        q = q.where(Place.region == region)
    if category:
        q = q.where(Place.category == category)
    return db.scalars(q.order_by(Place.region, Place.name)).all()
