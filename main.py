
from uuid import uuid4
from decimal import Decimal

from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from database import SessionLocal, Base, engine
from models import Transaction as TransactionModel


# --------------------------------------------------
# Application Configuration
# --------------------------------------------------

app = FastAPI(
    title="FinTech Transaction Platform",
    description="A learning project for Platform Engineering and SRE",
    version="1.1.0"
)

# --------------------------------------------------
# Database Table Initialization
# --------------------------------------------------

Base.metadata.create_all(bind=engine)

# --------------------------------------------------
# Request Model
# --------------------------------------------------

class TransactionCreate(BaseModel):
    sender: str = Field(min_length=3, max_length=30)
    receiver: str = Field(min_length=3, max_length=30)
    amount: Decimal = Field(
        gt=0,
        max_digits=15,
        decimal_places=2
    )


# --------------------------------------------------
# Database Session Dependency
# --------------------------------------------------

def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


# --------------------------------------------------
# Health Check API
# --------------------------------------------------

@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "application": "fintech-platform"
    }


# --------------------------------------------------
# Database Readiness API
# --------------------------------------------------

@app.get("/ready", tags=["Health"])
def readiness_check(db: Session = Depends(get_db)):

    try:
        db.execute(select(1))

        return {
            "status": "ready",
            "database": "connected"
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "not ready",
                "database": "unavailable"
            }
        )


# --------------------------------------------------
# Create Transaction API
# --------------------------------------------------

@app.post("/transactions", status_code=201, tags=["Transactions"])
def create_transaction(
    transaction: TransactionCreate,
    db: Session = Depends(get_db)
):

    # Business validation
    if transaction.sender == transaction.receiver:
        raise HTTPException(
            status_code=400,
            detail="Sender and receiver cannot be the same"
        )

    # Create transaction record
    db_transaction = TransactionModel(
        transaction_id=f"TXN-{uuid4().hex[:12].upper()}",
        sender=transaction.sender,
        receiver=transaction.receiver,
        amount=transaction.amount,
        currency="INR",
        status="accepted"
    )

    try:
        db.add(db_transaction)
        db.commit()
        db.refresh(db_transaction)

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to save transaction"
        )

    return {
        "transaction_id": db_transaction.transaction_id,
        "status": db_transaction.status,
        "sender": db_transaction.sender,
        "receiver": db_transaction.receiver,
        "amount": db_transaction.amount,
        "currency": db_transaction.currency,
        "created_at": db_transaction.created_at
    }


# --------------------------------------------------
# Retrieve All Transactions API
# --------------------------------------------------

@app.get("/transactions", tags=["Transactions"])
def get_transactions(db: Session = Depends(get_db)):

    query = select(TransactionModel).order_by(
        TransactionModel.id.desc()
    )

    transactions = db.scalars(query).all()

    return transactions


# --------------------------------------------------
# Retrieve Transaction By ID API
# --------------------------------------------------

@app.get(
    "/transactions/{transaction_id}",
    tags=["Transactions"]
)
def get_transaction(
    transaction_id: str,
    db: Session = Depends(get_db)
):

    query = select(TransactionModel).where(
        TransactionModel.transaction_id == transaction_id
    )

    transaction = db.scalar(query)

    if transaction is None:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found"
        )

    return transaction


# --------------------------------------------------
# Root API
# --------------------------------------------------

@app.get("/", tags=["General"])
def root():
    return {
        "message": "Welcome to FinTech Transaction Platform",
        "documentation": "/docs",
        "health": "/health"
    }
