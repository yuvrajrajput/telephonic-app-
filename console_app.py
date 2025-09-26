"""
Console version of Telephonic App
Works without tkinter/GUI dependencies
"""

import sys
import os
import logging
from pathlib import Path

# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.shared.config import config
from src.shared.database import DatabaseManager
import bcrypt

class ConsoleTelephonicApp:
    def __init__(self):
        self.db_manager = DatabaseManager(config.DATABASE_PATH)
        self.current_user = None
        
    def setup_logging(self):
        """Setup logging configuration"""
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        
        logging.basicConfig(
            level=getattr(logging, config.LOG_LEVEL),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_dir / 'telephonic_app.log'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        
    def check_configuration(self):
        """Check if required configuration is present"""
        missing_config = config.get_missing_config()
        
        if missing_config:
            print(f"⚠ Missing configuration: {', '.join(missing_config)}")
            print("Please create a .env file with the required configuration.")
            print("See config.env.example for reference.")
            return False
            
        return True
        
    def login(self):
        """Console-based login"""
        print("\n" + "="*50)
        print("TELEPHONIC APP - CONSOLE VERSION")
        print("="*50)
        
        while True:
            username = input("\nUsername: ").strip()
            password = input("Password: ").strip()
            
            if not username or not password:
                print("Please enter both username and password")
                continue
                
            try:
                user = self.db_manager.get_agent_by_username(username)
                
                if not user:
                    print("Invalid username or password")
                    continue
                    
                if not user['is_active']:
                    print("Account is deactivated")
                    continue
                    
                # Verify password
                if not bcrypt.checkpw(password.encode('utf-8'), user['password_hash'].encode('utf-8')):
                    print("Invalid username or password")
                    continue
                    
                self.current_user = {
                    'id': user['id'],
                    'username': user['username'],
                    'name': user['name'],
                    'role': user['role']
                }
                
                print(f"\n✓ Welcome, {user['name']} ({user['role']})")
                return True
                
            except Exception as e:
                print(f"Login error: {str(e)}")
                return False
                
    def show_main_menu(self):
        """Show main menu based on user role"""
        if self.current_user['role'] in ['admin', 'manager']:
            return self.show_admin_menu()
        else:  # agent
            return self.show_agent_menu()
            
    def show_admin_menu(self):
        """Show admin menu (for both admin and manager roles)"""
        role_title = "ADMIN" if self.current_user['role'] == 'admin' else "MANAGER"
        while True:
            print("\n" + "="*30)
            print(f"{role_title} DASHBOARD")
            print("="*30)
            print("1. View Contacts")
            print("2. Add Contacts")
            print("3. Check DND Status")
            print("4. Manage Agents")
            print("5. System Status")
            print("6. Logout")
            
            choice = input("\nSelect option (1-6): ").strip()
            
            if choice == '1':
                self.view_contacts()
            elif choice == '2':
                self.add_contacts()
            elif choice == '3':
                self.check_dnd_status()
            elif choice == '4':
                self.manage_agents()
            elif choice == '5':
                self.show_system_status()
            elif choice == '6':
                return False
            else:
                print("Invalid option")
                
    def show_agent_menu(self):
        """Show agent menu"""
        while True:
            print("\n" + "="*30)
            print("AGENT DASHBOARD")
            print("="*30)
            print("1. View Call Queue")
            print("2. Make Call")
            print("3. View Call History")
            print("4. Logout")
            
            choice = input("\nSelect option (1-4): ").strip()
            
            if choice == '1':
                self.view_call_queue()
            elif choice == '2':
                self.make_call()
            elif choice == '3':
                self.view_call_history()
            elif choice == '4':
                return False
            else:
                print("Invalid option")
                
    def show_manager_menu(self):
        """Show manager menu"""
        while True:
            print("\n" + "="*30)
            print("MANAGER DASHBOARD")
            print("="*30)
            print("1. View Metrics")
            print("2. Agent Performance")
            print("3. Generate Reports")
            print("4. View Contacts")
            print("5. Logout")
            
            choice = input("\nSelect option (1-5): ").strip()
            
            if choice == '1':
                self.view_metrics()
            elif choice == '2':
                self.view_agent_performance()
            elif choice == '3':
                self.generate_reports()
            elif choice == '4':
                self.view_contacts()
            elif choice == '5':
                return False
            else:
                print("Invalid option")
                
    def view_contacts(self):
        """View contacts"""
        print("\n" + "-"*50)
        print("CONTACTS")
        print("-"*50)
        
        try:
            with self.db_manager.get_connection() as conn:
                conn.row_factory = self.db_manager.get_connection().row_factory
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT c.id, c.name, c.phone_number, c.dnd_status, c.status, a.name as agent_name
                    FROM contacts c
                    LEFT JOIN agents a ON c.assigned_agent_id = a.id
                    ORDER BY c.created_at DESC
                    LIMIT 20
                ''')
                
                contacts = cursor.fetchall()
                
                if not contacts:
                    print("No contacts found")
                    return
                    
                print(f"{'ID':<5} {'Name':<20} {'Phone':<15} {'DND':<8} {'Status':<12} {'Agent':<15}")
                print("-" * 80)
                
                for contact in contacts:
                    print(f"{contact['id']:<5} {contact['name'][:19]:<20} {contact['phone_number']:<15} "
                          f"{contact['dnd_status'] or 'Unknown':<8} {contact['status']:<12} "
                          f"{contact['agent_name'] or 'Unassigned':<15}")
                          
        except Exception as e:
            print(f"Error viewing contacts: {str(e)}")
            
    def add_contacts(self):
        """Add contacts manually"""
        print("\n" + "-"*50)
        print("ADD CONTACTS")
        print("-"*50)
        
        contacts = []
        
        while True:
            print(f"\nContact {len(contacts) + 1}:")
            name = input("Name: ").strip()
            if not name:
                break
                
            phone = input("Phone: ").strip()
            if not phone:
                break
                
            notes = input("Notes (optional): ").strip()
            
            contacts.append({
                'name': name,
                'phone_number': phone,
                'notes': notes
            })
            
            more = input("Add another contact? (y/n): ").strip().lower()
            if more != 'y':
                break
                
        if contacts:
            try:
                added_count = self.db_manager.add_contacts_batch(contacts)
                print(f"\n✓ Added {added_count} contacts successfully")
            except Exception as e:
                print(f"Error adding contacts: {str(e)}")
        else:
            print("No contacts to add")
            
    def check_dnd_status(self):
        """Check DND status"""
        print("\n" + "-"*50)
        print("DND STATUS CHECK")
        print("-"*50)
        
        try:
            from src.shared.dnd_checker import DNDChecker
            
            checker = DNDChecker(config.DND_API_KEY, config.DND_API_URL)
            
            # Get unchecked contacts
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT DISTINCT phone_number 
                    FROM contacts 
                    WHERE dnd_status = 'unknown' OR dnd_status IS NULL
                    LIMIT 10
                ''')
                
                phone_numbers = [row[0] for row in cursor.fetchall()]
                
            if not phone_numbers:
                print("All contacts have been checked for DND status")
                return
                
            print(f"Checking {len(phone_numbers)} phone numbers...")
            
            for phone in phone_numbers:
                result = checker.check_single_number(phone)
                dnd_status = "DND" if result['is_dnd'] else "Non-DND"
                print(f"  {phone}: {dnd_status}")
                
                # Update database
                self.db_manager.update_dnd_status(
                    phone, 
                    result['is_dnd'], 
                    str(result.get('api_response', ''))
                )
                
            print("✓ DND check completed")
            
        except Exception as e:
            print(f"Error checking DND status: {str(e)}")
            
    def manage_agents(self):
        """Manage agents"""
        print("\n" + "-"*50)
        print("MANAGE AGENTS")
        print("-"*50)
        
        try:
            with self.db_manager.get_connection() as conn:
                conn.row_factory = self.db_manager.get_connection().row_factory
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT id, username, name, role, 
                           CASE WHEN is_active = 1 THEN 'Active' ELSE 'Inactive' END as status
                    FROM agents
                    ORDER BY created_at DESC
                ''')
                
                agents = cursor.fetchall()
                
                if not agents:
                    print("No agents found")
                    return
                    
                print(f"{'ID':<5} {'Username':<15} {'Name':<20} {'Role':<10} {'Status':<10}")
                print("-" * 65)
                
                for agent in agents:
                    print(f"{agent['id']:<5} {agent['username']:<15} {agent['name']:<20} "
                          f"{agent['role']:<10} {agent['status']:<10}")
                          
        except Exception as e:
            print(f"Error viewing agents: {str(e)}")
            
    def show_system_status(self):
        """Show system status"""
        print("\n" + "-"*50)
        print("SYSTEM STATUS")
        print("-"*50)
        
        validation = config.validate_config()
        
        print("Configuration Status:")
        print(f"  Twilio: {'✓' if validation['twilio_configured'] else '✗'}")
        print(f"  OpenAI: {'✓' if validation['openai_configured'] else '✗'}")
        print(f"  DND API: {'✓' if validation['dnd_api_configured'] else '✗'}")
        print(f"  Database: {'✓' if validation['database_path_set'] else '✗'}")
        
        # Get basic stats
        try:
            dashboard_data = self.db_manager.get_manager_dashboard_data()
            
            print("\nDatabase Statistics:")
            print(f"  Total Contacts: {dashboard_data['contact_stats']['total']}")
            print(f"  DND Contacts: {dashboard_data['contact_stats']['dnd']}")
            print(f"  Non-DND Contacts: {dashboard_data['contact_stats']['non_dnd']}")
            print(f"  Total Calls: {dashboard_data['call_stats']['total']}")
            print(f"  Completed Calls: {dashboard_data['call_stats']['completed']}")
            
        except Exception as e:
            print(f"Error getting system stats: {str(e)}")
            
    def view_call_queue(self):
        """View call queue for agent"""
        print("\n" + "-"*50)
        print("CALL QUEUE")
        print("-"*50)
        
        try:
            contacts = self.db_manager.get_contacts_for_agent(self.current_user['id'])
            
            if not contacts:
                print("No contacts assigned to you")
                return
                
            print(f"{'ID':<5} {'Name':<20} {'Phone':<15} {'Status':<12} {'Notes':<30}")
            print("-" * 85)
            
            for contact in contacts:
                notes = contact['notes'][:29] + '...' if contact['notes'] and len(contact['notes']) > 30 else (contact['notes'] or '')
                print(f"{contact['id']:<5} {contact['name'][:19]:<20} {contact['phone_number']:<15} "
                      f"{contact['status']:<12} {notes:<30}")
                      
        except Exception as e:
            print(f"Error viewing call queue: {str(e)}")
            
    def make_call(self):
        """Simulate making a call"""
        print("\n" + "-"*50)
        print("MAKE CALL")
        print("-"*50)
        
        contact_id = input("Enter contact ID: ").strip()
        
        if not contact_id.isdigit():
            print("Invalid contact ID")
            return
            
        try:
            # Get contact details
            with self.db_manager.get_connection() as conn:
                conn.row_factory = self.db_manager.get_connection().row_factory
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM contacts WHERE id = ?', (contact_id,))
                contact = cursor.fetchone()
                
                if not contact:
                    print("Contact not found")
                    return
                    
                print(f"\nCalling: {contact['name']} ({contact['phone_number']})")
                print("Note: This is a simulation. In the full version, this would connect via Twilio.")
                
                # Simulate call
                input("Press Enter to simulate call completion...")
                
                # Get call outcome
                print("\nCall completed. Select outcome:")
                print("1. Interested")
                print("2. Not Interested")
                print("3. Follow-up")
                print("4. No Answer")
                print("5. Busy")
                
                outcome_choice = input("Select outcome (1-5): ").strip()
                outcomes = ['interested', 'not_interested', 'follow_up', 'no_answer', 'busy']
                
                if outcome_choice.isdigit() and 1 <= int(outcome_choice) <= 5:
                    outcome = outcomes[int(outcome_choice) - 1]
                else:
                    outcome = 'unknown'
                    
                notes = input("Add notes (optional): ").strip()
                
                # Create call record
                call_id = self.db_manager.add_call(contact_id, self.current_user['id'], 'outbound')
                
                # Update call with results
                self.db_manager.update_call(
                    call_id,
                    status='completed',
                    duration=180,  # 3 minutes
                    outcome=outcome,
                    manual_notes=notes
                )
                
                # Update contact status
                new_status = 'follow_up' if outcome == 'follow_up' else 'completed'
                self.db_manager.update_contact_status(contact_id, new_status)
                
                print(f"✓ Call logged successfully (Outcome: {outcome})")
                
        except Exception as e:
            print(f"Error making call: {str(e)}")
            
    def view_call_history(self):
        """View call history"""
        print("\n" + "-"*50)
        print("CALL HISTORY")
        print("-"*50)
        
        try:
            with self.db_manager.get_connection() as conn:
                conn.row_factory = self.db_manager.get_connection().row_factory
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT c.started_at, co.name, co.phone_number, c.outcome, c.duration, c.manual_notes
                    FROM calls c
                    JOIN contacts co ON c.contact_id = co.id
                    WHERE c.agent_id = ?
                    ORDER BY c.started_at DESC
                    LIMIT 10
                ''', (self.current_user['id'],))
                
                calls = cursor.fetchall()
                
                if not calls:
                    print("No call history found")
                    return
                    
                print(f"{'Date':<16} {'Contact':<20} {'Phone':<15} {'Outcome':<12} {'Duration':<10}")
                print("-" * 80)
                
                for call in calls:
                    date_str = call['started_at'][:16] if call['started_at'] else 'N/A'
                    duration_str = f"{call['duration']}s" if call['duration'] else 'N/A'
                    print(f"{date_str:<16} {call['name'][:19]:<20} {call['phone_number']:<15} "
                          f"{call['outcome'] or 'N/A':<12} {duration_str:<10}")
                          
        except Exception as e:
            print(f"Error viewing call history: {str(e)}")
            
    def view_metrics(self):
        """View metrics for manager"""
        print("\n" + "-"*50)
        print("METRICS OVERVIEW")
        print("-"*50)
        
        try:
            dashboard_data = self.db_manager.get_manager_dashboard_data()
            
            print("Contact Statistics:")
            print(f"  Total Contacts: {dashboard_data['contact_stats']['total']}")
            print(f"  DND Contacts: {dashboard_data['contact_stats']['dnd']}")
            print(f"  Non-DND Contacts: {dashboard_data['contact_stats']['non_dnd']}")
            
            print("\nCall Statistics:")
            print(f"  Total Calls: {dashboard_data['call_stats']['total']}")
            print(f"  Completed Calls: {dashboard_data['call_stats']['completed']}")
            print(f"  Interested Calls: {dashboard_data['call_stats']['interested']}")
            
            duration_min = dashboard_data['call_stats']['total_duration'] // 60
            print(f"  Total Duration: {duration_min} minutes")
            
        except Exception as e:
            print(f"Error viewing metrics: {str(e)}")
            
    def view_agent_performance(self):
        """View agent performance"""
        print("\n" + "-"*50)
        print("AGENT PERFORMANCE")
        print("-"*50)
        
        try:
            with self.db_manager.get_connection() as conn:
                conn.row_factory = self.db_manager.get_connection().row_factory
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT 
                        a.name,
                        COUNT(c.id) as calls_today,
                        SUM(CASE WHEN c.status = 'completed' THEN 1 ELSE 0 END) as completed_calls
                    FROM agents a
                    LEFT JOIN calls c ON a.id = c.agent_id AND DATE(c.started_at) = DATE('now')
                    WHERE a.is_active = 1
                    GROUP BY a.id, a.name
                    ORDER BY calls_today DESC
                ''')
                
                agents = cursor.fetchall()
                
                if not agents:
                    print("No agent data found")
                    return
                    
                print(f"{'Agent':<20} {'Calls Today':<12} {'Completed':<10}")
                print("-" * 45)
                
                for agent in agents:
                    print(f"{agent['name']:<20} {agent['calls_today'] or 0:<12} {agent['completed_calls'] or 0:<10}")
                    
        except Exception as e:
            print(f"Error viewing agent performance: {str(e)}")
            
    def generate_reports(self):
        """Generate simple reports"""
        print("\n" + "-"*50)
        print("GENERATE REPORTS")
        print("-"*50)
        
        print("Report generation would be available in the full GUI version.")
        print("This console version shows basic statistics above.")
        
    def run(self):
        """Run the console application"""
        try:
            # Setup logging
            self.setup_logging()
            logging.info("Starting Telephonic App (Console Version)")
            
            # Check configuration
            if not self.check_configuration():
                print("Please configure the application first.")
                return
                
            # Initialize database
            logging.info("Database initialized")
            
            # Create default admin user if none exists
            admin_user = self.db_manager.get_agent_by_username('admin')
            if not admin_user:
                password_hash = bcrypt.hashpw('admin123'.encode('utf-8'), bcrypt.gensalt())
                self.db_manager.add_agent('admin', password_hash.decode('utf-8'), 'Administrator', 'admin')
                logging.info("Default admin user created (username: admin, password: admin123)")
            
            # Login loop
            while True:
                if not self.login():
                    break
                    
                # Main application loop
                while True:
                    if not self.show_main_menu():
                        break
                        
                self.current_user = None
                
        except KeyboardInterrupt:
            print("\n\nApplication terminated by user")
        except Exception as e:
            logging.error(f"Failed to start application: {str(e)}")
            print(f"Failed to start application: {str(e)}")

def main():
    """Main entry point"""
    app = ConsoleTelephonicApp()
    app.run()

if __name__ == "__main__":
    main()
