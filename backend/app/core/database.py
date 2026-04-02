from sqlalchemy import create_engine, Column, String, Float, DateTime, JSON, Integer, Text
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime
from .config import settings
import os

os.makedirs(settings.data_dir, exist_ok=True)

engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Experiment(Base):
    __tablename__ = "experiments"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    description = Column(Text, nullable=True)
    strategy_type = Column(String)          # momentum | mean_reversion | factor | stat_arb
    params = Column(JSON)
    universe = Column(JSON)
    start_date = Column(String)
    end_date = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    results = Column(JSON, nullable=True)   # stored backtest summary


class SignalSnapshot(Base):
    __tablename__ = "signal_snapshots"
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    ticker = Column(String, index=True)
    signal_type = Column(String)
    value = Column(Float)
    z_score = Column(Float, nullable=True)
    expected_return = Column(Float, nullable=True)
    confidence = Column(Float, nullable=True)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    Base.metadata.create_all(bind=engine)
