from app.database.connection import SessionLocal

#function responsible for providing the database session
def get_db():
    db=SessionLocal() #actual session object
    try:
        yield db #provides the database session to API endpoint
    finally:
        db.close()