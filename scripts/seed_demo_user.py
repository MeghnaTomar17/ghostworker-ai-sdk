"""Seed one demo user for local testing. Run from repo root: python scripts/seed_demo_user.py"""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from database.session import SessionLocal
from models.user import User


def main() -> None:
    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == "demo@ghostworker.local").first()
        if existing:
            print(f"Demo user already exists: {existing.id}")
            return

        user = User(email="demo@ghostworker.local")
        db.add(user)
        db.commit()
        db.refresh(user)
        print(f"Created demo user: {user.id} ({user.email})")
    finally:
        db.close()


if __name__ == "__main__":
    main()
