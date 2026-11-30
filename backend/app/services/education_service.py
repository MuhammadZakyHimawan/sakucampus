from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import EducationArticle
from app.schemas.education import EducationArticleCreate, EducationArticleUpdate
from app.services.errors import ValidationDomainError


def _normalize_tags(tags: list[str] | None) -> list[str]:
    if not tags:
        return []
    result: list[str] = []
    for tag in tags:
        normalized = tag.strip()
        if not normalized or normalized in result:
            continue
        result.append(normalized)
    if len(result) > 8:
        raise ValidationDomainError("Maksimal 8 tag per artikel")
    return result


def list_published(
    db: Session,
    *,
    tag: str | None = None,
    search: str | None = None,
) -> list[EducationArticle]:
    stmt = (
        select(EducationArticle)
        .where(EducationArticle.is_published.is_(True))
        .order_by(EducationArticle.published_at.desc(), EducationArticle.created_at.desc())
    )
    items = list(db.scalars(stmt).all())
    if tag:
        needle = tag.strip().lower()
        items = [item for item in items if any(needle in t.lower() for t in item.tags)]
    if search:
        needle = search.strip().lower()
        items = [item for item in items if needle in item.title.lower()]
    return items


def list_all(db: Session) -> list[EducationArticle]:
    return list(
        db.scalars(select(EducationArticle).order_by(EducationArticle.created_at.desc())).all()
    )


def get_article(db: Session, article_id: uuid.UUID) -> EducationArticle:
    article = db.get(EducationArticle, article_id)
    if article is None:
        raise ValidationDomainError("Artikel tidak ditemukan")
    return article


def create_article(
    db: Session,
    author_id: uuid.UUID,
    payload: EducationArticleCreate,
) -> EducationArticle:
    now = datetime.now(UTC)
    article = EducationArticle(
        author_id=author_id,
        title=payload.title.strip(),
        link_url=payload.link_url.strip(),
        image_url=payload.image_url.strip() if payload.image_url else None,
        tags=_normalize_tags(payload.tags),
        is_published=payload.is_published,
        published_at=now if payload.is_published else None,
    )
    db.add(article)
    db.commit()
    db.refresh(article)
    return article


def update_article(
    db: Session,
    article_id: uuid.UUID,
    payload: EducationArticleUpdate,
) -> EducationArticle:
    article = db.get(EducationArticle, article_id)
    if article is None:
        raise ValidationDomainError("Artikel tidak ditemukan")

    updates = payload.model_dump(exclude_unset=True)
    if "title" in updates:
        article.title = updates["title"].strip()
    if "link_url" in updates:
        article.link_url = updates["link_url"].strip()
    if "image_url" in updates:
        article.image_url = updates["image_url"].strip() if updates["image_url"] else None
    if "tags" in updates:
        article.tags = _normalize_tags(updates["tags"])
    if "is_published" in updates:
        next_published = bool(updates["is_published"])
        if next_published and not article.is_published:
            article.published_at = datetime.now(UTC)
        elif not next_published:
            article.published_at = None
        article.is_published = next_published

    db.commit()
    db.refresh(article)
    return article


def delete_article(db: Session, article_id: uuid.UUID) -> None:
    article = db.get(EducationArticle, article_id)
    if article is None:
        raise ValidationDomainError("Artikel tidak ditemukan")
    db.delete(article)
    db.commit()
