#!/usr/bin/env python3
"""Test database connection and login directly"""
import asyncio
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

# Database URL from backend/.env
DATABASE_URL = "postgresql+asyncpg://postgres:postgres@localhost:54322/postgres"

async def main():
    print("Testing database connection...")
    
    # Create engine
    engine = create_async_engine(DATABASE_URL, echo=True)
    
    # Test connection
    async with engine.connect() as conn:
        result = await conn.execute(text("SELECT COUNT(*) FROM users"))
        count = result.scalar()
        print(f"\nUsers count: {count}")
        
        # Try to fetch the user
        result = await conn.execute(
            text("SELECT id, email, role, password_hash FROM users WHERE email = :email"),
            {"email": "eastcoast@thecure.dev"}
        )
        user = result.first()
        if user:
            print(f"\nFound user:")
            print(f"  ID: {user[0]}")
            print(f"  Email: {user[1]}")
            print(f"  Role: {user[2]}")
            print(f"  Password Hash: {user[3][:50]}...")
        else:
            print("\nUser not found!")
    
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(main())
