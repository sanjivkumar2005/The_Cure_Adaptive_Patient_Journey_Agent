#!/usr/bin/env python3
"""Generate bcrypt hashes for the seed data"""
import bcrypt

passwords = {
    "eastcoast@thecure.dev": "EastCoast@2024",
    "citycare@thecure.dev": "CityCare@2024",
    "manakula@thecure.dev": "Manakula@2024",
    "greenlife@thecure.dev": "GreenLife@2024",
    "sunrise@thecure.dev": "Sunrise@2024",
    "lifeshield@thecure.dev": "LifeShield@2024",
    "medcover@thecure.dev": "MedCover@2024",
    "healthfirst@thecure.dev": "HealthFirst@2024",
}

print("Generating bcrypt hashes...\n")
for email, password in passwords.items():
    # Generate hash
    hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
    hashed_str = hashed.decode('utf-8')
    
    print(f"{email}:")
    print(f"  Password: {password}")
    print(f"  Hash: {hashed_str}")
    print()
