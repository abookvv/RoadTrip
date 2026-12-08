"""Упрощённый алгоритм построения маршрута (заглушка под B-05).

1. берём места из выбранных городов/регионов;
2. считаем релевантность: совпал вид отдыха (+2), совпала кухня (+1);
3. оставляем max_points лучших;
4. упорядочиваем «ближайший сосед», чтобы точки шли по пути, а не прыгали по карте.
"""
from math import asin, cos, radians, sin, sqrt
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import Place
from .schemas import BuildRequest

ROAD_FACTOR = 1.25  # поправка: дорога длиннее прямой


def haversine_km(a_lat, a_lon, b_lat, b_lon) -> float:
    dlat, dlon = radians(b_lat - a_lat), radians(b_lon - a_lon)
    h = sin(dlat / 2) ** 2 + cos(radians(a_lat)) * cos(radians(b_lat)) * sin(dlon / 2) ** 2
    return 6371 * 2 * asin(sqrt(h))


def total_distance(points) -> float:
    d = sum(haversine_km(p.lat, p.lon, q.lat, q.lon) for p, q in zip(points, points[1:]))
    return round(d * ROAD_FACTOR, 1)


def build_route(db: Session, req: BuildRequest):
    warnings: list[str] = []
    wanted = [r.strip().lower() for r in req.regions if r.strip()]
    places = db.scalars(select(Place).where(func.lower(Place.region).in_(wanted))).all()

    found = {p.region.lower() for p in places}
    for r in wanted:
        if r not in found:
            warnings.append(f"Для «{r}» пока нет данных о местах")
    if not places:
        return [], 0.0, warnings

    def score(p: Place) -> int:
        s = 0
        if req.rest_type and p.category == req.rest_type:
            s += 2
        if req.cuisine and p.cuisine and p.cuisine.lower() == req.cuisine.lower():
            s += 1
        return s

    chosen = sorted(places, key=lambda p: (-score(p), p.name))[: req.max_points]

    # порядок: начинаем с места первого запрошенного региона, дальше ближайший сосед
    first_region = wanted[0]
    start = next((p for p in chosen if p.region.lower() == first_region), chosen[0])
    ordered, rest = [start], [p for p in chosen if p is not start]
    while rest:
        last = ordered[-1]
        nxt = min(rest, key=lambda p: haversine_km(last.lat, last.lon, p.lat, p.lon))
        ordered.append(nxt)
        rest.remove(nxt)
    return ordered, total_distance(ordered), warnings
