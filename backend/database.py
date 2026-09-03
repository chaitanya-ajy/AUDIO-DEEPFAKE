import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.engine.url import make_url
from dotenv import load_dotenv

load_dotenv()
from config import Config

database_uri = os.environ.get("SQLALCHEMY_DATABASE_URI")
if not database_uri:
    database_uri = f"sqlite:///{Config.DEFAULT_SQLITE_PATH}"
    os.makedirs(os.path.dirname(Config.DEFAULT_SQLITE_PATH), exist_ok=True)

url = make_url(database_uri)
connect_args = {"check_same_thread": False} if url.drivername.startswith("sqlite") else {}

engine = create_engine(
    database_uri,
    connect_args=connect_args,
    pool_pre_ping=True if not url.drivername.startswith("sqlite") else False
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
