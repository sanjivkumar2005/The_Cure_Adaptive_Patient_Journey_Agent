#!/usr/bin/env python3
"""Test FastAPI app startup"""
import sys
sys.path.insert(0, "D:\\THE_CURE\\backend")

try:
    from app.main import app
    print("✓ App imported successfully")
    print(f"✓ App title: {app.title}")
    
    # List all routes
    print(f"\nRegistered routes ({len(app.routes)} total):")
    for route in app.routes:
        if hasattr(route, 'methods') and hasattr(route, 'path'):
            methods = ', '.join(route.methods)
            print(f"  {methods:10} {route.path}")
    
except Exception as e:
    print(f"✗ Error importing app: {e}")
    import traceback
    traceback.print_exc()
