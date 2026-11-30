from sqlalchemy import create_engine
from sqlalchemy.orm import (sessionmaker, DeclarativeBase)
from dotenv import load_dotenv
import os

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

# 1. Create Engine
engine = create_engine(DATABASE_URL, echo=True)

# 2. Create Session Factory
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)

# Testing database
TEST_DATABASE_URL="mysql+pymysql://root:ROOT@localhost:3306/teamflow_test_db"

test_engine=create_engine(TEST_DATABASE_URL,echo=True)

TestSessionLocal=sessionmaker(
    bind=test_engine,
    autoflush=False,
    expire_on_commit=False
)

#  Create Base
class Base(DeclarativeBase):
    pass