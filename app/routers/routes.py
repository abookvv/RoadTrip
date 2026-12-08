from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Route, RoutePoint, User
from ..planner import build_route, total_distance
from ..schemas import (BuildRequest, BuiltRoute, PointIn, PointOut, RouteOut,
                       RoutePointsUpdate, RouteSave)
from ..security import current_user

router = APIRouter(prefix="/api/routes", tags=["routes"])


def _points(items: list[PointIn]) -> list[RoutePoint]:
    return [RoutePoint(order=i, **p.model_dump()) for i, p in enumerate(items)]


def _own_route(db: Session, route_id: int, user: User) -> Route:
    route = db.get(Route, route_id)
    if route is None or route.user_id != user.id:
        raise HTTPException(404, "Маршрут не найден")
    return route


@router.post("/build", response_model=BuiltRoute)
def build(req: BuildRequest, db: Session = Depends(get_db)):
    """Построить маршрут по параметрам. Авторизация не нужна, ничего не сохраняется."""
    places, distance, warnings = build_route(db, req)
    if not places:
        raise HTTPException(404, "Для выбранных регионов нет данных о местах")
    points = [
        PointOut(name=p.name, lat=p.lat, lon=p.lon, description=p.description, place_id=p.id, order=i)
        for i, p in enumerate(places)
    ]
    return BuiltRoute(points=points, distance_km=distance,
                      params=req.model_dump(mode="json"), warnings=warnings)


@router.post("", response_model=RouteOut, status_code=201)
def save(data: RouteSave, db: Session = Depends(get_db), user: User = Depends(current_user)):
    points = _points(data.points)
    route = Route(user_id=user.id, title=data.title, params=data.params,
                  distance_km=total_distance(points), points=points)
    db.add(route)
    db.commit()
    db.refresh(route)
    return route


@router.get("", response_model=list[RouteOut])
def my_routes(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return db.scalars(
        select(Route).where(Route.user_id == user.id).order_by(Route.created_at.desc())
    ).all()


@router.get("/{route_id}", response_model=RouteOut)
def get_route(route_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return _own_route(db, route_id, user)


@router.put("/{route_id}/points", response_model=RouteOut)
def update_points(route_id: int, data: RoutePointsUpdate, db: Session = Depends(get_db),
                  user: User = Depends(current_user)):
    """Ручное редактирование: фронт присылает новый полный список точек в нужном порядке."""
    route = _own_route(db, route_id, user)
    route.points = _points(data.points)
    route.distance_km = total_distance(route.points)
    db.commit()
    db.refresh(route)
    return route


@router.delete("/{route_id}", status_code=204)
def delete_route(route_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    db.delete(_own_route(db, route_id, user))
    db.commit()
    return Response(status_code=204)
