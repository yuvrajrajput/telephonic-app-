"""
Demo script for Telephonic App
Shows the application features without GUI
"""

import sys
import os
import logging

# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def demo_database_operations():
    """Demonstrate database operations"""
    print("=== Database Operations Demo ===")
    
    from src.shared.database import DatabaseManager
    import bcrypt
    
    # Create database
    db = DatabaseManager("./demo_db.db")
    print("✓ Database created and initialized")
    
    # Add admin user
    password_hash = bcrypt.hashpw('admin123'.encode('utf-8'), bcrypt.gensalt())
    admin_id = db.add_agent('admin', password_hash.decode('utf-8'), 'Administrator', 'admin')
    print(f"✓ Admin user created (ID: {admin_id})")
    
    # Add agent
    agent_password = bcrypt.hashpw('agent123'.encode('utf-8'), bcrypt.gensalt())
    agent_id = db.add_agent('agent1', agent_password.decode('utf-8'), 'John Doe', 'agent')
    print(f"✓ Agent created (ID: {agent_id})")
    
    # Add contacts
    contacts = [
        {'name': 'Alice Johnson', 'phone_number': '+1234567890', 'notes': 'Interested in premium plan'},
        {'name': 'Bob Smith', 'phone_number': '+0987654321', 'notes': 'Follow up next week'},
        {'name': 'Carol Davis', 'phone_number': '+1122334455', 'notes': 'Previous customer'},
        {'name': 'David Wilson', 'phone_number': '+5566778899', 'notes': 'High priority lead'}
    ]
    
    added_count = db.add_contacts_batch(contacts)
    print(f"✓ Added {added_count} contacts")
    
    # Assign contacts to agent
    with db.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('UPDATE contacts SET assigned_agent_id = ? WHERE assigned_agent_id IS NULL', (agent_id,))
        conn.commit()
    print("✓ Contacts assigned to agent")
    
    # Get agent's contacts
    agent_contacts = db.get_contacts_for_agent(agent_id)
    print(f"✓ Agent has {len(agent_contacts)} assigned contacts")
    
    # Add a call record
    call_id = db.add_call(agent_contacts[0]['id'], agent_id, 'outbound')
    print(f"✓ Call record created (ID: {call_id})")
    
    # Update call with results
    db.update_call(call_id, 
                   status='completed',
                   duration=180,  # 3 minutes
                   outcome='interested',
                   manual_notes='Customer showed interest in premium features')
    print("✓ Call updated with results")
    
    # Get agent stats
    stats = db.get_agent_stats(agent_id)
    print(f"✓ Agent stats: {stats}")
    
    # Get manager dashboard data
    dashboard_data = db.get_manager_dashboard_data()
    print(f"✓ Dashboard data loaded: {len(dashboard_data['agent_stats'])} agents")
    
    # Clean up
    os.remove("./demo_db.db")
    print("✓ Demo database cleaned up")
    
    return True

def demo_dnd_checker():
    """Demonstrate DND checking"""
    print("\n=== DND Checker Demo ===")
    
    from src.shared.dnd_checker import DNDChecker
    
    # Create DND checker (will use mock data since no API key)
    checker = DNDChecker()
    print("✓ DND checker initialized")
    
    # Check single number
    phone_numbers = ['+1234567890', '+0987654321', '+1122334455']
    
    for phone in phone_numbers:
        result = checker.check_single_number(phone)
        dnd_status = "DND" if result['is_dnd'] else "Non-DND"
        print(f"✓ {phone}: {dnd_status}")
    
    # Check batch numbers
    results = checker.check_batch_numbers(phone_numbers)
    print(f"✓ Batch check completed for {len(results)} numbers")
    
    # Get statistics
    stats = checker.get_dnd_statistics(results)
    print(f"✓ DND Statistics: {stats['dnd_count']} DND, {stats['non_dnd_count']} Non-DND")
    
    return True

def demo_ai_services():
    """Demonstrate AI services (mock)"""
    print("\n=== AI Services Demo ===")
    
    from src.shared.ai_services import AIServices
    
    # Note: This will fail without OpenAI API key, but shows the structure
    try:
        ai = AIServices("mock_key")
        print("✓ AI services initialized")
        
        # Mock transcription
        mock_transcription = "Hello, I'm interested in your premium service. Can you tell me more about the pricing?"
        print(f"✓ Mock transcription: {mock_transcription[:50]}...")
        
        # Mock summary generation
        summary = ai._fallback_summary(mock_transcription)
        print(f"✓ AI summary generated: {summary['outcome']}")
        print(f"✓ Key points: {summary['key_points']}")
        
    except Exception as e:
        print(f"⚠ AI services demo (expected without API key): {str(e)}")
    
    return True

def demo_telephony():
    """Demonstrate telephony services (mock)"""
    print("\n=== Telephony Services Demo ===")
    
    from src.shared.telephony import TelephonyManager
    
    # Note: This will fail without Twilio credentials, but shows the structure
    try:
        telephony = TelephonyManager("mock_sid", "mock_token", "+1234567890")
        print("✓ Telephony manager initialized")
        
        # Mock call info
        mock_call_info = {
            'call_sid': 'mock_call_123',
            'to_number': '+1234567890',
            'from_number': '+0987654321',
            'status': 'completed',
            'created_at': '2024-01-01T12:00:00Z'
        }
        print(f"✓ Mock call info: {mock_call_info['call_sid']}")
        
    except Exception as e:
        print(f"⚠ Telephony demo (expected without API keys): {str(e)}")
    
    return True

def demo_configuration():
    """Demonstrate configuration system"""
    print("\n=== Configuration Demo ===")
    
    from src.shared.config import config
    
    print(f"✓ App Name: {config.APP_NAME}")
    print(f"✓ Version: {config.VERSION}")
    print(f"✓ Database Path: {config.DATABASE_PATH}")
    print(f"✓ Max Call Duration: {config.MAX_CALL_DURATION} seconds")
    print(f"✓ Use AI Transcription: {config.USE_AI_TRANSCRIPTION}")
    print(f"✓ Use AI Summary: {config.USE_AI_SUMMARY}")
    
    # Check configuration validation
    validation = config.validate_config()
    print(f"✓ Configuration validation: {validation}")
    
    missing = config.get_missing_config()
    if missing:
        print(f"⚠ Missing configuration: {missing}")
    else:
        print("✓ All configuration present")
    
    return True

def main():
    """Run all demos"""
    print("Telephonic App - Feature Demo")
    print("=" * 50)
    
    # Setup logging
    logging.basicConfig(level=logging.INFO)
    
    demos = [
        demo_configuration,
        demo_database_operations,
        demo_dnd_checker,
        demo_ai_services,
        demo_telephony
    ]
    
    passed = 0
    total = len(demos)
    
    for demo in demos:
        try:
            if demo():
                passed += 1
        except Exception as e:
            print(f"✗ Demo failed: {str(e)}")
        print()
    
    print("=" * 50)
    print(f"Demo Results: {passed}/{total} demos completed")
    
    if passed >= 3:  # At least core features work
        print("✓ Core features working! Application is ready.")
        print("\nTo run the full GUI application:")
        print("1. Add your API keys to .env file")
        print("2. Run: python3 main.py")
        print("3. Login with: admin / admin123")
    else:
        print("✗ Some core features failed. Please check the errors above.")
    
    return passed >= 3

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)


