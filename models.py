
from sqlalchemy import Column, Integer, String, Numeric, DateTime, func

from database import Base


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(String(50), unique=True, nullable=False)
    sender = Column(String(30), nullable=False)
    receiver = Column(String(30), nullable=False)
    amount = Column(Numeric(15, 2), nullable=False)
    currency = Column(String(3), nullable=False, default="INR")
    status = Column(String(20), nullable=False, default="accepted")
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
