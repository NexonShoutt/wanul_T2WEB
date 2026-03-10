from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel
from typing import List, Optional

# Database Setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./items.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# SQLAlchemy Model
class ItemDB(Base):
    __tablename__ = "items"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    description = Column(String, index=True, nullable=True)
    price = Column(Float)

Base.metadata.create_all(bind=engine)

# Pydantic Schemas
class ItemBase(BaseModel):
    name: str
    description: Optional[str] = None
    price: float

class ItemCreate(ItemBase):
    pass

class Item(ItemBase):
    id: int

    model_config = {"from_attributes": True} # For Pydantic v2

# FastAPI App
app = FastAPI(title="Items API", description="API to retrieve items", version="1.0.0")

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Seed Data (Optional, to ensure there's something to fetch)
def seed_data(db: Session):
    if db.query(ItemDB).count() == 0:
        db.add_all([
            ItemDB(name="Laptop", description="A high-performance laptop", price=1200.0),
            ItemDB(name="Mouse", description="Wireless mouse", price=25.5),
            ItemDB(name="Keyboard", description="Mechanical keyboard", price=80.0),
        ])
        db.commit()

@app.on_event("startup")
def on_startup():
    db = SessionLocal()
    seed_data(db)
    db.close()

@app.get("/items/", response_model=List[Item])
def read_items(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    items = db.query(ItemDB).offset(skip).limit(limit).all()
    return items

@app.get("/items/{id}", response_model=Item)
def read_item(id: int, db: Session = Depends(get_db)):
    item = db.query(ItemDB).filter(ItemDB.id == id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return item
