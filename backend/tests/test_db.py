# tests/test_db.py
import sys
import os

# Add the parent directory to Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.core.database import SessionLocal
from app.models.user import User

print("Testing database connection...")

db = SessionLocal()
try:
    # Try to query
    user_count = db.query(User).count()
    print(f"✅ Connected to database. Current users: {user_count}")
    
    # Try to create a test user (we'll delete it)
    test_user = User(
        email="test@test.com",
        username="testuser",
        full_name="Test User",
        hashed_password="not-a-real-password"
    )
    db.add(test_user)
    db.commit()
    print("✅ Successfully created test user")
    
    # Clean up
    db.delete(test_user)
    db.commit()
    print("✅ Cleaned up test user")
    
except Exception as e:
    print(f"❌ Error: {e}")
finally:
    db.close()
    print("Database connection closed.")