from sqlalchemy import create_engine
from sqlalchemy.orm import (sessionmaker, DeclarativeBase)
from dotenv import load_dotenv
import os

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

# 1. Create Engine
SQL_ECHO = os.getenv("SQL_ECHO", "false").lower() == "true"

engine = create_engine(
    DATABASE_URL,
    echo=SQL_ECHO
)

# 2. Create Session Factory
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)

# Testing database
TEST_DATABASE_URL=os.getenv("TEST_DATABASE_URL")

test_engine=None

TestSessionLocal=None

if TEST_DATABASE_URL:
    test_engine = create_engine(
        TEST_DATABASE_URL,
        echo=SQL_ECHO
    )

    TestSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        expire_on_commit=False
    )
#  Create Base
class Base(DeclarativeBase):
    pass