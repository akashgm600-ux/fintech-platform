from contextlib import asynccontextmanager
from uuid import uuid4
from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from .database import Base, engine, get_db
from .models import Transaction
from .schemas import TransactionCreate, TransactionRead

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)  # Learning setup; use Alembic migrations in production.
    yield

app = FastAPI(title="FinTech Transaction API", version="1.0.0", lifespan=lifespan)

@app.get("/health")
def health():
    return {"status": "healthy", "service": "fintech-api"}

@app.get("/ready")
def readiness(db: Session = Depends(get_db)):
    try:
        db.execute(select(1))
        return {"status": "ready", "database": "connected"}
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc

@app.post("/api/transactions", response_model=TransactionRead, status_code=201)
def create_transaction(payload: TransactionCreate, db: Session = Depends(get_db)):
    tx = Transaction(reference=f"TXN-{uuid4().hex[:12].upper()}",
        customer_name=payload.customer_name, transaction_type=payload.transaction_type,
        amount=payload.amount, currency=payload.currency.upper(), status="COMPLETED")
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx

@app.get("/api/transactions", response_model=list[TransactionRead])
def list_transactions(limit: int = Query(50, ge=1, le=200), db: Session = Depends(get_db)):
    return db.scalars(select(Transaction).order_by(Transaction.created_at.desc()).limit(limit)).all()

@app.get("/api/transactions/{transaction_id}", response_model=TransactionRead)
def get_transaction(transaction_id: int, db: Session = Depends(get_db)):
    tx = db.get(Transaction, transaction_id)
    if tx is None:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return tx

@app.get("/api/summary")
def summary(db: Session = Depends(get_db)):
    total = db.scalar(select(func.count(Transaction.id))) or 0
    completed = db.scalar(select(func.count(Transaction.id)).where(Transaction.status == "COMPLETED")) or 0
    volume = db.scalar(select(func.coalesce(func.sum(Transaction.amount), 0)).where(Transaction.status == "COMPLETED")) or 0
    return {"total_transactions": total, "completed_transactions": completed, "total_volume": float(volume)}
