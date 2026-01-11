from sqlalchemy import Column, String, DateTime, Integer, ForeignKey, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime

Base = declarative_base()


class Token(Base):
    __tablename__ = "tokens"

    token_id = Column(String, primary_key=True, index=True)
    message = Column(String, nullable=True)

    activations = relationship("Activation", back_populates="token")


class Activation(Base):
    __tablename__ = "activations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    token_id = Column(String, ForeignKey("tokens.token_id"), nullable=False)
    activated_at = Column(DateTime, default=datetime.utcnow)
    source_ip = Column(String)
    request_body = Column(String)

    token = relationship("Token", back_populates="activations")


# Database setup
DATABASE_URL = "sqlite:///./tokensnare.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
