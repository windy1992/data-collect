from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Sinker
from app.schemas.schemas import MessageOut, SinkerCreate, SinkerOut, SinkerUpdate

router = APIRouter(prefix="/sinkers", tags=["sinkers"])


@router.get("", response_model=list[SinkerOut])
def list_sinkers(db: Session = Depends(get_db)):
    return db.query(Sinker).order_by(Sinker.id.desc()).all()


@router.post("", response_model=SinkerOut)
def create_sinker(body: SinkerCreate, db: Session = Depends(get_db)):
    obj = Sinker(**body.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/{sinker_id}", response_model=SinkerOut)
def get_sinker(sinker_id: int, db: Session = Depends(get_db)):
    obj = db.get(Sinker, sinker_id)
    if obj is None:
        raise HTTPException(404, "sinker 不存在")
    return obj


@router.put("/{sinker_id}", response_model=SinkerOut)
def update_sinker(sinker_id: int, body: SinkerUpdate, db: Session = Depends(get_db)):
    obj = db.get(Sinker, sinker_id)
    if obj is None:
        raise HTTPException(404, "sinker 不存在")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/{sinker_id}", response_model=MessageOut)
def delete_sinker(sinker_id: int, db: Session = Depends(get_db)):
    obj = db.get(Sinker, sinker_id)
    if obj is None:
        raise HTTPException(404, "sinker 不存在")
    db.delete(obj)
    db.commit()
    return MessageOut(message="deleted")
