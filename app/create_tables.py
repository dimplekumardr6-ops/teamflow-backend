from app.database.connection import Base,engine

# Import all models
import app.models
# Create Tables
Base.metadata.create_all(bind=engine)

print("Tables created successfully!")