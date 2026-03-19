from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
import redis


SQLALCHEMY_DATABASE_URL = "sqlite:///./veiculos.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()