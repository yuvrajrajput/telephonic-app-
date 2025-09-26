"""
Script to create a manager user for testing
"""

import sys
import os
import bcrypt

# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.shared.database import DatabaseManager

def create_manager_user():
    """Create a manager user"""
    print("Creating manager user...")
    
    # Initialize database
    db = DatabaseManager()
    
    # Check if manager already exists
    existing_manager = db.get_agent_by_username('manager')
    if existing_manager:
        print("Manager user already exists!")
        return
    
    # Create manager user
    password_hash = bcrypt.hashpw('manager123'.encode('utf-8'), bcrypt.gensalt())
    manager_id = db.add_agent('manager', password_hash.decode('utf-8'), 'Manager User', 'manager')
    
    print(f"✓ Manager user created successfully!")
    print(f"  Username: manager")
    print(f"  Password: manager123")
    print(f"  Role: manager")
    print(f"  ID: {manager_id}")
    print("\nNote: Managers now have the same permissions as admins!")

if __name__ == "__main__":
    create_manager_user()


