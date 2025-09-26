"""
Test script for Telephonic App
Verifies basic functionality without requiring API keys
"""

import sys
import os
import logging

# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_imports():
    """Test if all modules can be imported"""
    print("Testing imports...")
    
    try:
        from src.shared.config import config
        print("✓ Config module imported")
    except Exception as e:
        print(f"✗ Config import failed: {e}")
        return False
        
    try:
        from src.shared.database import DatabaseManager
        print("✓ Database module imported")
    except Exception as e:
        print(f"✗ Database import failed: {e}")
        return False
        
    try:
        from src.shared.telephony import TelephonyManager
        print("✓ Telephony module imported")
    except Exception as e:
        print(f"✗ Telephony import failed: {e}")
        return False
        
    try:
        from src.shared.ai_services import AIServices
        print("✓ AI Services module imported")
    except Exception as e:
        print(f"✗ AI Services import failed: {e}")
        return False
        
    try:
        from src.shared.dnd_checker import DNDChecker
        print("✓ DND Checker module imported")
    except Exception as e:
        print(f"✗ DND Checker import failed: {e}")
        return False
        
    return True

def test_database():
    """Test database functionality"""
    print("\nTesting database...")
    
    try:
        from src.shared.database import DatabaseManager
        
        # Create test database
        db = DatabaseManager("./test_db.db")
        print("✓ Database created and initialized")
        
        # Test adding agent
        import bcrypt
        password_hash = bcrypt.hashpw('test123'.encode('utf-8'), bcrypt.gensalt())
        agent_id = db.add_agent('test_agent', password_hash.decode('utf-8'), 'Test Agent')
        print(f"✓ Agent added with ID: {agent_id}")
        
        # Test getting agent
        agent = db.get_agent_by_username('test_agent')
        if agent:
            print("✓ Agent retrieved successfully")
        else:
            print("✗ Failed to retrieve agent")
            return False
            
        # Test adding contacts
        contacts = [
            {'name': 'Test Contact 1', 'phone_number': '+1234567890', 'notes': 'Test notes'},
            {'name': 'Test Contact 2', 'phone_number': '+0987654321', 'notes': 'Another test'}
        ]
        added_count = db.add_contacts_batch(contacts)
        print(f"✓ Added {added_count} contacts")
        
        # Clean up test database
        os.remove("./test_db.db")
        print("✓ Test database cleaned up")
        
        return True
        
    except Exception as e:
        print(f"✗ Database test failed: {e}")
        return False

def test_config():
    """Test configuration"""
    print("\nTesting configuration...")
    
    try:
        from src.shared.config import config
        
        print(f"✓ App name: {config.APP_NAME}")
        print(f"✓ Version: {config.VERSION}")
        print(f"✓ Database path: {config.DATABASE_PATH}")
        
        validation = config.validate_config()
        print(f"✓ Configuration validation: {validation}")
        
        missing = config.get_missing_config()
        if missing:
            print(f"⚠ Missing configuration: {missing}")
        else:
            print("✓ All required configuration present")
            
        return True
        
    except Exception as e:
        print(f"✗ Configuration test failed: {e}")
        return False

def test_dnd_checker():
    """Test DND checker functionality"""
    print("\nTesting DND checker...")
    
    try:
        from src.shared.dnd_checker import DNDChecker
        
        # Test with mock data (no API key)
        checker = DNDChecker()
        result = checker.check_single_number('+1234567890')
        
        if 'phone_number' in result and 'is_dnd' in result:
            print("✓ DND checker working (mock mode)")
            return True
        else:
            print("✗ DND checker result format incorrect")
            return False
            
    except Exception as e:
        print(f"✗ DND checker test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("Telephonic App - Test Suite")
    print("=" * 40)
    
    # Setup basic logging
    logging.basicConfig(level=logging.INFO)
    
    tests = [
        test_imports,
        test_config,
        test_database,
        test_dnd_checker
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        print()
        
    print("=" * 40)
    print(f"Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("✓ All tests passed! Application is ready to run.")
        print("\nTo start the application:")
        print("1. Copy config.env.example to .env")
        print("2. Add your API keys to .env file")
        print("3. Run: python main.py")
    else:
        print("✗ Some tests failed. Please check the errors above.")
        
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

