from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Parser
from app.schemas.schemas import MessageOut, ParserCreate, ParserOut, ParserUpdate

router = APIRouter(prefix="/parsers", tags=["parsers"])


@router.get("", response_model=list[ParserOut])
def list_parsers(db: Session = Depends(get_db)):
    return db.query(Parser).order_by(Parser.id.desc()).all()


@router.post("", response_model=ParserOut)
def create_parser(body: ParserCreate, db: Session = Depends(get_db)):
    obj = Parser(**body.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/{parser_id}", response_model=ParserOut)
def get_parser(parser_id: int, db: Session = Depends(get_db)):
    obj = db.get(Parser, parser_id)
    if obj is None:
        raise HTTPException(404, "parser 不存在")
    return obj


@router.put("/{parser_id}", response_model=ParserOut)
def update_parser(parser_id: int, body: ParserUpdate, db: Session = Depends(get_db)):
    obj = db.get(Parser, parser_id)
    if obj is None:
        raise HTTPException(404, "parser 不存在")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/{parser_id}", response_model=MessageOut)
def delete_parser(parser_id: int, db: Session = Depends(get_db)):
    obj = db.get(Parser, parser_id)
    if obj is None:
        raise HTTPException(404, "parser 不存在")
    db.delete(obj)
    db.commit()
    return MessageOut(message="deleted")
