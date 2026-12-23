"""Saved-analysis aggregates for an authorized project."""

from collections import defaultdict
from datetime import date, timedelta
from typing import get_args

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import Float, String, case, cast, func, literal, select, union_all
from sqlalchemy.orm import Session

from .auth import membership
from .database import get_db
from .models import AnalysisResult, Cluster, Review
from .schemas import Category

router = APIRouter(
    prefix="/api/projects/{project_id}", dependencies=[Depends(membership)]
)


def _weekly_scores(daily):
    weekly = defaultdict(lambda: [0.0, 0])
    for day_key, score_sum, count in daily:
        try:
            day = date.fromisoformat(day_key)
        except ValueError:
            continue  # Legacy reviews may lack a canonical date.
        week = (day - timedelta(days=day.weekday())).isoformat()
        weekly[week][0] += score_sum
        weekly[week][1] += count
    return [
        {"week_start": week, "mean_score": score_sum / count}
        for week, (score_sum, count) in sorted(weekly.items())
    ]


@router.get("/analytics")
def analytics(
    project_id: int,
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(422, "Use an ordered date range")
    query = (
        select(
            Review.date,
            Review.rating,
            Review.app_version,
            Review.cluster_id,
            AnalysisResult.category,
            AnalysisResult.sentiment,
            AnalysisResult.score,
        )
        .join(AnalysisResult)
        .where(Review.project_id == project_id, Review.status == "Analysed")
    )
    if start_date:
        query = query.where(Review.date >= start_date.isoformat())
    if end_date:
        query = query.where(Review.date <= end_date.isoformat() + "T23:59:59~")
    rows = query.cte("project_reviews")
    empty_title = literal(None, type_=String)
    zero = literal(0)
    negative = case((rows.c.sentiment == "Negative", 1), else_=0)
    categories = select(
        literal("category").label("kind"),
        rows.c.category.label("key"),
        empty_title.label("title"),
        cast(func.sum(rows.c.rating), Float).label("value"),
        func.count().label("review_count"),
        func.sum(negative).label("negative_count"),
    ).group_by(rows.c.category)
    day_key = func.substr(rows.c.date, 1, 10)
    daily = select(
        literal("day"), day_key, empty_title, func.sum(rows.c.score), func.count(), zero
    ).group_by(day_key)
    versions = select(
        literal("version"),
        rows.c.app_version,
        empty_title,
        cast(func.avg(rows.c.rating), Float),
        func.count(),
        zero,
    ).group_by(rows.c.app_version)
    clusters = (
        select(
            literal("cluster"),
            cast(Cluster.id, String),
            Cluster.title,
            literal(0.0),
            func.count(),
            zero,
        )
        .join(rows, Cluster.id == rows.c.cluster_id)
        .where(Cluster.project_id == project_id)
        .group_by(Cluster.id, Cluster.title)
        .order_by(func.count().desc(), Cluster.id)
        .limit(3)
        .subquery()
    )
    # All aggregates use the same statement snapshot during imports and analysis publication.
    groups = db.execute(union_all(categories, daily, versions, select(clusters))).all()
    grouped = defaultdict(list)
    for row in groups:
        grouped[row.kind].append(row)
    total = sum(row.review_count for row in grouped["category"])
    category_counts = {name: 0 for name in get_args(Category)}
    category_counts.update({row.key: row.review_count for row in grouped["category"]})
    return {
        "processed_count": total,
        "average_rating": sum(row.value for row in grouped["category"]) / total
        if total
        else None,
        "category_counts": category_counts,
        "negative_ratio": sum(row.negative_count for row in grouped["category"]) / total
        if total
        else 0,
        "top_clusters": [
            {"id": int(row.key), "title": row.title, "review_count": row.review_count}
            for row in sorted(
                grouped["cluster"], key=lambda row: (-row.review_count, int(row.key))
            )
        ],
        "weekly_sentiment": _weekly_scores(
            (row.key, row.value, row.review_count) for row in grouped["day"]
        ),
        "ratings_by_version": [
            {"app_version": row.key, "average_rating": row.value}
            for row in sorted(grouped["version"], key=lambda row: row.key)
        ],
    }
