from datetime import datetime
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class TransactionCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=120)
    transaction_type: Literal["CREDIT", "DEBIT"]
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    currency: str = Field(default="INR", min_length=3, max_length=3)

class TransactionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    reference: str
    customer_name: str
    transaction_type: str
    amount: Decimal
    currency: str
    status: str
    created_at: datetime
