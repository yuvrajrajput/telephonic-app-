"""
Script to create an agent user for testing
"""

import sys
import os
import bcrypt

# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.shared.database import DatabaseManager

def create_agent_user():
    """Create an agent user"""
    print("Creating agent user...")
    
    # Initialize database
    db = DatabaseManager()
    
    # Check if agent already exists
    existing_agent = db.get_agent_by_username('agent')
    if existing_agent:
        print("Agent user already exists!")
        return
    
    # Create agent user
    password_hash = bcrypt.hashpw('agent123'.encode('utf-8'), bcrypt.gensalt())
    agent_id = db.add_agent('agent', password_hash.decode('utf-8'), 'Telecaller Agent', 'agent')
    
    print(f"✓ Agent user created successfully!")
    print(f"  Username: agent")
    print(f"  Password: agent123")
    print(f"  Role: agent")
    print(f"  ID: {agent_id}")

if __name__ == "__main__":
    create_agent_user()


