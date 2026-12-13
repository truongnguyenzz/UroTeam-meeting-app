"""Hotword Dictionary API Endpoints (Bộ từ điển nóng chuyên ngành BSR, hỗ trợ tải .txt/.csv)."""
from __future__ import annotations

import csv
import io
import json
from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.models.entities import HotwordDictionary
from backend.app.schemas.dto import HotwordDictionaryCreate, HotwordDictionaryOut

router = APIRouter(prefix="/dictionaries", tags=["Hotword Dictionaries"])


def _serialize_dict(d: HotwordDictionary) -> HotwordDictionaryOut:
    terms = json.loads(d.terms_json or "[]")
    return HotwordDictionaryOut(
        id=d.id,
        name=d.name,
        category=d.category or "Lọc hóa dầu",
        description=d.description or "",
        terms=terms,
        term_count=len(terms),
        created_at=d.created_at,
    )


@router.get("", response_model=List[HotwordDictionaryOut])
def list_dictionaries(db: Session = Depends(get_db)):
    rows = db.query(HotwordDictionary).order_by(HotwordDictionary.id.asc()).all()
    return [_serialize_dict(d) for d in rows]


@router.post("", response_model=HotwordDictionaryOut)
def create_dictionary(body: HotwordDictionaryCreate, db: Session = Depends(get_db)):
    clean_terms = sorted({t.strip() for t in body.terms if t.strip()})
    d = HotwordDictionary(
        name=body.name.strip(),
        category=body.category.strip() or "Lọc hóa dầu",
        description=body.description.strip(),
        terms_json=json.dumps(clean_terms, ensure_ascii=False),
    )
    db.add(d)
    db.commit()
    db.refresh(d)
    return _serialize_dict(d)


@router.post("/upload", response_model=HotwordDictionaryOut)
async def upload_dictionary_file(
    file: UploadFile = File(...),
    name: str = Form(...),
    category: str = Form("Lọc hóa dầu"),
    description: str = Form(""),
    db: Session = Depends(get_db),
):
    """Tải lên file .txt (mỗi dòng 1 thuật ngữ) hoặc .csv chứa danh sách thuật ngữ chuyên ngành."""
    content = (await file.read()).decode("utf-8-sig", errors="ignore")
    terms: List[str] = []
    if (file.filename or "").lower().endswith(".csv"):
        reader = csv.reader(io.StringIO(content))
        for row in reader:
            for cell in row:
                val = cell.strip()
                if val and val.lower() not in {"term", "keyword", "hotword", "thuật ngữ"}:
                    terms.append(val)
    else:
        for line in content.splitlines():
            for piece in line.split(","):
                val = piece.strip()
                if val:
                    terms.append(val)

    clean_terms = sorted(set(terms))
    if not clean_terms:
        raise HTTPException(status_code=400, detail="File không chứa thuật ngữ hợp lệ.")

    d = HotwordDictionary(
        name=name.strip(),
        category=category.strip(),
        description=description.strip() or f"Tải từ file {file.filename}",
        terms_json=json.dumps(clean_terms, ensure_ascii=False),
    )
    db.add(d)
    db.commit()
    db.refresh(d)
    return _serialize_dict(d)


@router.put("/{dict_id}", response_model=HotwordDictionaryOut)
def update_dictionary(dict_id: int, body: HotwordDictionaryCreate, db: Session = Depends(get_db)):
    d = db.query(HotwordDictionary).filter(HotwordDictionary.id == dict_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Không tìm thấy bộ từ điển.")
    d.name = body.name.strip()
    d.category = body.category.strip()
    d.description = body.description.strip()
    d.terms_json = json.dumps(sorted({t.strip() for t in body.terms if t.strip()}), ensure_ascii=False)
    db.commit()
    db.refresh(d)
    return _serialize_dict(d)


@router.delete("/{dict_id}")
def delete_dictionary(dict_id: int, db: Session = Depends(get_db)):
    d = db.query(HotwordDictionary).filter(HotwordDictionary.id == dict_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Không tìm thấy bộ từ điển.")
    db.delete(d)
    db.commit()
    return {"deleted": True, "id": dict_id}
