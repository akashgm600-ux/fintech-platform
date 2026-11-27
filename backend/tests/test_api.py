from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base, get_db
from app.main import app

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)

def override_db():
    db = TestSession()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_db
client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_create_and_list_transaction():
    payload = {"customer_name": "Test Customer", "transaction_type": "CREDIT", "amount": "100.00", "currency": "INR"}
    created = client.post("/api/transactions", json=payload)
    assert created.status_code == 201
    assert created.json()["customer_name"] == "Test Customer"
    listed = client.get("/api/transactions")
    assert listed.status_code == 200
    assert len(listed.json()) == 1
