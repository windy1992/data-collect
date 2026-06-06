from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Crawler
from app.schemas.schemas import CrawlerCreate, CrawlerOut, CrawlerUpdate, MessageOut

router = APIRouter(prefix="/crawlers", tags=["crawlers"])


@router.get("", response_model=list[CrawlerOut])
def list_crawlers(db: Session = Depends(get_db)):
    return db.query(Crawler).order_by(Crawler.id.desc()).all()


@router.post("", response_model=CrawlerOut)
def create_crawler(body: CrawlerCreate, db: Session = Depends(get_db)):
    obj = Crawler(**body.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/{crawler_id}", response_model=CrawlerOut)
def get_crawler(crawler_id: int, db: Session = Depends(get_db)):
    obj = db.get(Crawler, crawler_id)
    if obj is None:
        raise HTTPException(404, "crawler 不存在")
    return obj


@router.put("/{crawler_id}", response_model=CrawlerOut)
def update_crawler(crawler_id: int, body: CrawlerUpdate, db: Session = Depends(get_db)):
    obj = db.get(Crawler, crawler_id)
    if obj is None:
        raise HTTPException(404, "crawler 不存在")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/{crawler_id}", response_model=MessageOut)
def delete_crawler(crawler_id: int, db: Session = Depends(get_db)):
    obj = db.get(Crawler, crawler_id)
    if obj is None:
        raise HTTPException(404, "crawler 不存在")
    db.delete(obj)
    db.commit()
    return MessageOut(message="deleted")
