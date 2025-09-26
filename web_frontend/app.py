"""
Flask web application for Telephonic App
Modern web frontend with API backend
"""

from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import os
import sys
import logging
import bcrypt
from datetime import datetime, timedelta
import sqlite3
import time
import random
import threading

# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

# Ensure we can import from the parent directory
parent_dir = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, parent_dir)

from src.shared.config import config
from src.shared.database import DatabaseManager
from src.shared.telephony import TelephonyManager
from src.shared.ai_services import AIServices
from src.shared.dnd_checker import DNDChecker

# Import Hindi AI Voice System
try:
    from exotel_hindi_ai import exotel_hindi_ai as hindi_ai_voice
    HINDI_AI_AVAILABLE = True
    print("Exotel Hindi AI Voice system loaded")
except ImportError:
    try:
        from hindi_ai_simple import simple_hindi_ai as hindi_ai_voice
        HINDI_AI_AVAILABLE = True
        print("Hindi AI Voice system loaded (simplified version)")
    except ImportError:
        try:
            from hindi_ai_voice import hindi_ai_voice
            HINDI_AI_AVAILABLE = True
            print("Hindi AI Voice system loaded (full version)")
        except ImportError:
            HINDI_AI_AVAILABLE = False
            print("Hindi AI Voice system not available - install required packages")

app = Flask(__name__)
app.secret_key = 'telephonic_app_secret_key_2024'

# Initialize services
# Initialize database with correct path
parent_dir = os.path.dirname(os.path.dirname(__file__))
db_path = os.path.join(parent_dir, 'data', 'telephonic_app.db')
db_manager = DatabaseManager(db_path)
telephony_manager = None
ai_services = None
dnd_checker = None

# Initialize services if API keys are available
try:
    if config.TWILIO_ACCOUNT_SID and config.TWILIO_AUTH_TOKEN and config.TWILIO_PHONE_NUMBER:
        telephony_manager = TelephonyManager(
            config.TWILIO_ACCOUNT_SID,
            config.TWILIO_AUTH_TOKEN,
            config.TWILIO_PHONE_NUMBER
        )
    
    if config.OPENAI_API_KEY:
        ai_services = AIServices(config.OPENAI_API_KEY)
        
    dnd_checker = DNDChecker(config.DND_API_KEY, config.DND_API_URL)
    
except Exception as e:
    logging.error(f"Error initializing services: {str(e)}")

# Setup logging
logging.basicConfig(level=logging.INFO)

def require_auth(f):
    """Decorator to require authentication"""
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

def require_role(required_roles):
    """Decorator to require specific roles"""
    def decorator(f):
        def decorated_function(*args, **kwargs):
            if 'user_role' not in session:
                return redirect(url_for('login'))
            if session['user_role'] not in required_roles:
                return jsonify({'error': 'Insufficient permissions'}), 403
            return f(*args, **kwargs)
        decorated_function.__name__ = f.__name__
        return decorated_function
    return decorator

@app.route('/')
def index():
    """Home page"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        selected_role = request.form.get('role', 'agent')
        
        if not username or not password:
            return render_template('login.html', error='Please enter both username and password')
        
        try:
            # Check both agents and users tables
            user = db_manager.get_agent_by_username(username)
            if not user:
                user = db_manager.get_user_by_username(username)
            
            logging.info(f"Login attempt: username={username}, role={selected_role}, user_found={user is not None}")
            if user:
                logging.info(f"User details: {user['username']}, {user['role']}, active={user['is_active']}")
            
            if not user or not user['is_active']:
                return render_template('login.html', error='Invalid username or password')
            
            if not bcrypt.checkpw(password.encode('utf-8'), user['password_hash'].encode('utf-8')):
                return render_template('login.html', error='Invalid username or password')
            
            # Check if user role matches selected role
            if user['role'] != selected_role:
                return render_template('login.html', error=f'Invalid role. Please select {user["role"].title()} role.')
            
            # Set session
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['user_name'] = user['name']
            session['user_role'] = user['role']
            
            logging.info(f"User logged in: {username} ({user['role']})")
            return redirect(url_for('dashboard'))
            
        except Exception as e:
            logging.error(f"Login error: {str(e)}")
            return render_template('login.html', error='Login failed')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    """Logout"""
    session.clear()
    return redirect(url_for('login'))

@app.route('/test')
def test_template():
    """Test template rendering"""
    return render_template('test_simple_template.html')

@app.route('/dashboard')
@require_auth
def dashboard():
    """Main dashboard"""
    user_role = session['user_role']
    
    if user_role == 'admin':
        return render_template('admin_dashboard.html')
    else:  # agent
        return render_template('agent_dashboard.html')

# API Routes

@app.route('/api/contacts', methods=['GET'])
@require_auth
def get_contacts():
    """Get contacts"""
    try:
        user_role = session['user_role']
        user_id = session['user_id']
        
        if user_role == 'admin':
            # Admin can see all contacts
            with db_manager.get_connection() as conn:
                conn.row_factory = db_manager.get_connection().row_factory
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT c.id, c.name, c.phone_number, c.dnd_status, c.status, c.notes,
                           a.name as agent_name, c.created_at
                    FROM contacts c
                    LEFT JOIN agents a ON c.assigned_agent_id = a.id
                    ORDER BY c.created_at DESC
                ''')
                contacts = [dict(row) for row in cursor.fetchall()]
        else:
            # Agent can only see assigned contacts
            contacts = db_manager.get_contacts_for_agent(user_id)
        
        return jsonify({'success': True, 'contacts': contacts})
        
    except Exception as e:
        logging.error(f"Error getting contacts: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/agent/uploaded-contacts', methods=['GET'])
@require_auth
def get_uploaded_contacts():
    """Get all uploaded contacts for agent view (excluding completed calls)"""
    try:
        user_role = session['user_role']
        user_id = session['user_id']
        
        if user_role != 'agent':
            return jsonify({'error': 'Access denied'}), 403
        
        with db_manager.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT c.id, c.name, c.phone_number, c.dnd_status, c.status, c.notes,
                       a.name as assigned_agent_name, c.created_at, c.updated_at
                FROM contacts c
                LEFT JOIN agents a ON c.assigned_agent_id = a.id
                WHERE c.id NOT IN (
                    SELECT DISTINCT contact_id 
                    FROM calls 
                    WHERE agent_id = ? AND status = 'completed'
                )
                ORDER BY c.created_at DESC
            ''', (user_id,))
            contacts = [dict(row) for row in cursor.fetchall()]
        
        return jsonify({'success': True, 'contacts': contacts})
        
    except Exception as e:
        logging.error(f"Error getting uploaded contacts: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/agent/add-to-queue', methods=['POST'])
@require_auth
def add_contact_to_queue():
    """Add a contact to the agent's call queue"""
    try:
        user_role = session['user_role']
        user_id = session['user_id']
        
        if user_role != 'agent':
            return jsonify({'error': 'Access denied'}), 403
        
        data = request.get_json()
        contact_id = data.get('contact_id')
        
        if not contact_id:
            return jsonify({'success': False, 'error': 'Contact ID is required'}), 400
        
        with db_manager.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Check if contact exists
            cursor.execute('SELECT id, name, phone_number, notes FROM contacts WHERE id = ?', (contact_id,))
            contact = cursor.fetchone()
            
            if not contact:
                return jsonify({'success': False, 'error': 'Contact not found'}), 404
            
            # Check if contact is already in agent's queue
            cursor.execute('''
                SELECT id FROM calls 
                WHERE contact_id = ? AND agent_id = ? AND status IN ('pending', 'in_progress')
            ''', (contact_id, user_id))
            
            existing_call = cursor.fetchone()
            if existing_call:
                return jsonify({'success': False, 'error': 'Contact already in your queue'}), 400
            
            # Add to agent's queue by creating a pending call
            cursor.execute('''
                INSERT INTO calls (contact_id, agent_id, call_type, status, created_at)
                VALUES (?, ?, 'outbound', 'pending', datetime('now'))
            ''', (contact_id, user_id))
            
            conn.commit()
        
        return jsonify({
            'success': True, 
            'message': f'Contact {contact["name"]} added to your call queue'
        })
        
    except Exception as e:
        logging.error(f"Error adding contact to queue: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/agent/queue', methods=['GET'])
@require_auth
def get_agent_queue():
    """Get agent's call queue"""
    try:
        user_role = session['user_role']
        user_id = session['user_id']
        
        if user_role != 'agent':
            return jsonify({'error': 'Access denied'}), 403
        
        with db_manager.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Get agent's pending and in-progress calls
            cursor.execute('''
                SELECT c.id, c.status, c.created_at, c.started_at, c.ended_at,
                       co.name, co.phone_number, co.notes
                FROM calls c
                JOIN contacts co ON c.contact_id = co.id
                WHERE c.agent_id = ? AND c.status IN ('pending', 'in_progress')
                ORDER BY c.created_at ASC
            ''', (user_id,))
            
            calls = [dict(row) for row in cursor.fetchall()]
        
        return jsonify({'success': True, 'calls': calls})
        
    except Exception as e:
        logging.error(f"Error getting agent queue: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/agent/calls', methods=['GET'])
@require_auth
def get_agent_calls():
    """Get agent's call history for debugging"""
    try:
        user_role = session['user_role']
        user_id = session['user_id']
        
        if user_role != 'agent':
            return jsonify({'error': 'Access denied'}), 403
        
        with db_manager.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT c.id, c.contact_id, c.agent_id, c.call_type, c.status, 
                       c.started_at, c.ended_at, c.duration, c.outcome, c.manual_notes
                FROM calls c
                WHERE c.agent_id = ?
                ORDER BY c.started_at DESC
                LIMIT 10
            ''', (user_id,))
            calls = [dict(row) for row in cursor.fetchall()]
        
        return jsonify({'success': True, 'calls': calls})
        
    except Exception as e:
        logging.error(f"Error getting agent calls: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/contacts', methods=['POST'])
@require_auth
@require_role(['admin'])
def add_contacts():
    """Add contacts"""
    try:
        data = request.get_json()
        contacts = data.get('contacts', [])
        
        if not contacts:
            return jsonify({'success': False, 'error': 'No contacts provided'})
        
        added_count = db_manager.add_contacts_batch(contacts)
        return jsonify({'success': True, 'added_count': added_count})
        
    except Exception as e:
        logging.error(f"Error adding contacts: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/contacts/<int:contact_id>', methods=['PUT'])
@require_auth
def update_contact(contact_id):
    """Update contact"""
    try:
        data = request.get_json()
        
        # Update contact status
        if 'status' in data:
            db_manager.update_contact_status(contact_id, data['status'])
        
        return jsonify({'success': True})
        
    except Exception as e:
        logging.error(f"Error updating contact: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/dnd/check', methods=['POST'])
@require_auth
@require_role(['admin'])
def check_dnd_status():
    """Check DND status for contacts"""
    try:
        if not dnd_checker:
            return jsonify({'success': False, 'error': 'DND checker not configured'})
        
        # Get unchecked contacts
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT DISTINCT phone_number 
                FROM contacts 
                WHERE dnd_status = 'unknown' OR dnd_status IS NULL
                LIMIT 50
            ''')
            phone_numbers = [row[0] for row in cursor.fetchall()]
        
        if not phone_numbers:
            return jsonify({'success': True, 'message': 'All contacts already checked'})
        
        # Check DND status
        results = dnd_checker.check_batch_numbers(phone_numbers)
        
        # Update database
        for phone_number, result in results.items():
            db_manager.update_dnd_status(
                phone_number, 
                result['is_dnd'], 
                str(result.get('api_response', ''))
            )
        
        return jsonify({'success': True, 'checked_count': len(phone_numbers)})
        
    except Exception as e:
        logging.error(f"Error checking DND status: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/agents', methods=['GET'])
@require_auth
@require_role(['admin'])
def get_agents():
    """Get agents"""
    try:
        with db_manager.get_connection() as conn:
            conn.row_factory = db_manager.get_connection().row_factory
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, username, name, role, 
                       CASE WHEN is_active = 1 THEN 'Active' ELSE 'Inactive' END as status,
                       created_at
                FROM agents
                ORDER BY created_at DESC
            ''')
            agents = [dict(row) for row in cursor.fetchall()]
        
        return jsonify({'success': True, 'agents': agents})
        
    except Exception as e:
        logging.error(f"Error getting agents: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/agents', methods=['POST'])
@require_auth
@require_role(['admin'])
def add_agent():
    """Add agent"""
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        name = data.get('name', '').strip()
        password = data.get('password', '')
        role = data.get('role', 'agent')
        
        if not all([username, name, password]):
            return jsonify({'success': False, 'error': 'All fields required'})
        
        password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        agent_id = db_manager.add_agent(username, password_hash.decode('utf-8'), name, role)
        
        return jsonify({'success': True, 'agent_id': agent_id})
        
    except Exception as e:
        logging.error(f"Error adding agent: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/calls', methods=['POST'])
@require_auth
def make_call():
    """Make a call"""
    try:
        data = request.get_json()
        contact_id = data.get('contact_id')
        
        if not contact_id:
            return jsonify({'success': False, 'error': 'Contact ID required'})
        
        # Get contact details
        with db_manager.get_connection() as conn:
            conn.row_factory = db_manager.get_connection().row_factory
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM contacts WHERE id = ?', (contact_id,))
            contact = cursor.fetchone()
            
            if not contact:
                return jsonify({'success': False, 'error': 'Contact not found'})
        
        # Create call record
        call_id = db_manager.add_call(contact_id, session['user_id'], 'outbound')
        
        # Update contact status
        db_manager.update_contact_status(contact_id, 'in_progress')
        
        # If telephony manager is available, make actual call
        call_info = {'call_id': call_id, 'status': 'initiated'}
        if telephony_manager:
            try:
                twilio_call = telephony_manager.make_call(contact['phone_number'])
                if 'call_sid' in twilio_call:
                    call_info['call_sid'] = twilio_call['call_sid']
                    call_info['status'] = 'connected'
            except Exception as e:
                logging.error(f"Error making Twilio call: {str(e)}")
                call_info['status'] = 'failed'
                call_info['error'] = str(e)
        
        return jsonify({'success': True, 'call': call_info})
        
    except Exception as e:
        logging.error(f"Error making call: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/calls/<int:call_id>', methods=['PUT'])
@require_auth
def update_call(call_id):
    """Update call"""
    try:
        data = request.get_json()
        
        # Update call record
        db_manager.update_call(call_id, **data)
        
        # Update contact status if outcome provided
        if 'outcome' in data:
            contact_id = data.get('contact_id')
            if contact_id:
                new_status = 'follow_up' if data['outcome'] == 'follow_up' else 'completed'
                db_manager.update_contact_status(contact_id, new_status)
        
        return jsonify({'success': True})
        
    except Exception as e:
        logging.error(f"Error updating call: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/dashboard/stats')
@require_auth
def get_dashboard_stats():
    """Get dashboard statistics with time filtering"""
    try:
        user_role = session['user_role']
        user_id = session['user_id']
        time_filter = request.args.get('filter', 'today')  # today, week, month
        
        if user_role in ['admin', 'manager']:
            # Admin/Manager dashboard stats
            with db_manager.get_connection() as conn:
                conn.row_factory = db_manager.get_connection().row_factory
                cursor = conn.cursor()
                
                # Build time filter condition
                time_condition = ""
                if time_filter == 'today':
                    time_condition = "AND DATE(c.started_at) = DATE('now')"
                elif time_filter == 'week':
                    time_condition = "AND c.started_at >= DATE('now', '-7 days')"
                elif time_filter == 'month':
                    time_condition = "AND c.started_at >= DATE('now', '-30 days')"
                
                # Total calls made
                cursor.execute(f'SELECT COUNT(*) as count FROM calls c WHERE 1=1 {time_condition}')
                total_calls = cursor.fetchone()['count']
                
                # Total minutes (sum of call durations)
                cursor.execute(f'SELECT SUM(duration) as total_seconds FROM calls c WHERE duration IS NOT NULL {time_condition}')
                total_seconds = cursor.fetchone()['total_seconds'] or 0
                total_minutes = total_seconds // 60
                
                # Status breakdown
                cursor.execute(f'''
                    SELECT 
                        SUM(CASE WHEN outcome = 'interested' THEN 1 ELSE 0 END) as interested,
                        SUM(CASE WHEN outcome = 'not_interested' THEN 1 ELSE 0 END) as not_interested,
                        SUM(CASE WHEN outcome = 'follow_up' THEN 1 ELSE 0 END) as follow_up
                    FROM calls c WHERE outcome IS NOT NULL {time_condition}
                ''')
                status_data = cursor.fetchone()
                
                # DND filtered numbers (always show total, not time-filtered)
                cursor.execute('SELECT COUNT(*) as count FROM contacts WHERE dnd_status = "dnd"')
                dnd_filtered = cursor.fetchone()['count']
            
            stats = {
                'total_calls': total_calls,
                'total_minutes': total_minutes,
                'status_breakdown': {
                    'interested': status_data['interested'] or 0,
                    'not_interested': status_data['not_interested'] or 0,
                    'follow_up': status_data['follow_up'] or 0
                },
                'dnd_filtered': dnd_filtered,
                'time_filter': time_filter
            }
            return jsonify({'success': True, 'stats': stats})
        else:
            # Agent dashboard stats
            stats = db_manager.get_agent_stats(user_id)
            return jsonify({'success': True, 'stats': stats})
        
    except Exception as e:
        logging.error(f"Error getting dashboard stats: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/agents/performance', methods=['GET'])
@require_auth
def get_agent_performance():
    """Get agent performance data with time filtering"""
    try:
        user_role = session['user_role']
        user_id = session['user_id']
        time_filter = request.args.get('filter', 'today')  # today, week, month
        
        # Get agent performance data
        with db_manager.get_connection() as conn:
            conn.row_factory = db_manager.get_connection().row_factory
            cursor = conn.cursor()
            
            # Build time filter condition
            time_condition = ""
            if time_filter == 'today':
                time_condition = "AND DATE(c.started_at) = DATE('now')"
            elif time_filter == 'week':
                time_condition = "AND c.started_at >= DATE('now', '-7 days')"
            elif time_filter == 'month':
                time_condition = "AND c.started_at >= DATE('now', '-30 days')"
            
            cursor.execute(f'''
                SELECT 
                    a.id,
                    a.name,
                    a.username,
                    a.role,
                    COUNT(c.id) as calls_made,
                    AVG(c.duration) as avg_duration_seconds,
                    SUM(CASE WHEN c.outcome = 'follow_up' THEN 1 ELSE 0 END) as follow_ups,
                    ROUND(
                        (SUM(CASE WHEN c.outcome = 'interested' THEN 1 ELSE 0 END) * 100.0) / 
                        NULLIF(COUNT(c.id), 0), 0
                    ) as success_rate
                FROM agents a
                LEFT JOIN calls c ON a.id = c.agent_id {time_condition}
                WHERE a.is_active = 1
                GROUP BY a.id, a.name, a.username, a.role
                ORDER BY calls_made DESC, a.name ASC
            ''')
            
            agents = []
            for row in cursor.fetchall():
                agent = dict(row)
                # Format duration
                if agent['avg_duration_seconds']:
                    minutes = int(agent['avg_duration_seconds'] // 60)
                    seconds = int(agent['avg_duration_seconds'] % 60)
                    agent['avg_duration'] = f"{minutes}m {seconds}s"
                else:
                    agent['avg_duration'] = "0m 0s"
                
                # Ensure we have default values
                agent['calls_made'] = agent['calls_made'] or 0
                agent['follow_ups'] = agent['follow_ups'] or 0
                agent['success_rate'] = agent['success_rate'] or 0
                
                agents.append(agent)
        
        return jsonify({'success': True, 'agents': agents, 'time_filter': time_filter})
        
    except Exception as e:
        logging.error(f"Error getting agent performance: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/agent/start-call', methods=['POST'])
@require_auth
def start_call():
    """Agent starts a call - updates database"""
    try:
        user_role = session['user_role']
        user_id = session['user_id']
        
        if user_role != 'agent':
            return jsonify({'error': 'Access denied'}), 403
        
        data = request.get_json()
        contact_id = data.get('contact_id')
        call_id = data.get('call_id')
        
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            
            if call_id:
                # Update existing call to in_progress
                cursor.execute('''
                    UPDATE calls 
                    SET status = 'in_progress', started_at = CURRENT_TIMESTAMP
                    WHERE id = ? AND agent_id = ?
                ''', (call_id, user_id))
                
                if cursor.rowcount == 0:
                    return jsonify({'error': 'Call not found or access denied'}), 404
                
                # Get contact_id from the call
                cursor.execute('SELECT contact_id FROM calls WHERE id = ?', (call_id,))
                result = cursor.fetchone()
                if result:
                    contact_id = result[0]
                
            elif contact_id:
                # Create new call record
                cursor.execute('SELECT id FROM contacts WHERE id = ?', (contact_id,))
                if not cursor.fetchone():
                    return jsonify({'error': 'Contact not found'}), 404
                
                cursor.execute('''
                    INSERT INTO calls (contact_id, agent_id, call_type, status, started_at)
                    VALUES (?, ?, 'outbound', 'in_progress', CURRENT_TIMESTAMP)
                ''', (contact_id, user_id))
                call_id = cursor.lastrowid
            else:
                return jsonify({'error': 'Contact ID or Call ID required'}), 400
            
            # Update contact status
            cursor.execute('''
                UPDATE contacts SET status = 'in_progress' WHERE id = ?
            ''', (contact_id,))
            
            conn.commit()
        
        return jsonify({'success': True, 'call_id': call_id})
        
    except Exception as e:
        logging.error(f"Error starting call: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/agent/end-call', methods=['POST'])
@require_auth
def end_call():
    """Agent ends a call - updates database with results"""
    try:
        user_role = session['user_role']
        user_id = session['user_id']
        
        if user_role != 'agent':
            return jsonify({'error': 'Access denied'}), 403
        
        data = request.get_json()
        call_id = data.get('call_id')
        outcome = data.get('outcome', 'not_interested')
        duration = data.get('duration', 120)  # Default 2 minutes
        notes = data.get('notes', '')
        
        if not call_id:
            return jsonify({'error': 'Call ID required'}), 400
        
        # Update call record
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            
            # Check if call exists and belongs to this agent
            cursor.execute('SELECT id, agent_id FROM calls WHERE id = ?', (call_id,))
            call_record = cursor.fetchone()
            
            if not call_record:
                return jsonify({'error': 'Call not found'}), 404
            
            if call_record[1] != user_id:
                return jsonify({'error': 'Call does not belong to this agent'}), 403
            
            # Update the call record
            cursor.execute('''
                UPDATE calls 
                SET status = 'completed', outcome = ?, duration = ?, 
                    manual_notes = ?, ended_at = CURRENT_TIMESTAMP
                WHERE id = ? AND agent_id = ?
            ''', (outcome, duration, notes, call_id, user_id))
            
            # Get contact_id for status update
            cursor.execute('SELECT contact_id FROM calls WHERE id = ?', (call_id,))
            result = cursor.fetchone()
            if result:
                contact_id = result[0]
                
                # Update contact status based on outcome
                new_status = 'completed' if outcome in ['interested', 'not_interested'] else 'follow_up'
                cursor.execute('''
                    UPDATE contacts SET status = ?, notes = ? WHERE id = ?
                ''', (new_status, notes, contact_id))
        
        return jsonify({'success': True})
        
    except Exception as e:
        logging.error(f"Error ending call: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/agent/simulate-activity', methods=['POST'])
@require_auth
def simulate_agent_activity():
    """Simulate agent activity for demo purposes"""
    try:
        user_role = session['user_role']
        user_id = session['user_id']
        
        if user_role != 'agent':
            return jsonify({'error': 'Access denied'}), 403
        
        # Simulate a call
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get a random contact
            cursor.execute('SELECT id FROM contacts LIMIT 1')
            contact = cursor.fetchone()
            
            if contact:
                contact_id = contact[0]
                
                # Create call record
                cursor.execute('''
                    INSERT INTO calls (contact_id, agent_id, call_type, status, 
                                     duration, outcome, started_at, ended_at)
                    VALUES (?, ?, 'outbound', 'completed', ?, ?, 
                           datetime('now', '-2 minutes'), datetime('now'))
                ''', (contact_id, user_id, 120, 'interested'))
                
                # Update contact status
                cursor.execute('''
                    UPDATE contacts SET status = 'completed', 
                                      notes = 'Customer showed interest in product demo'
                    WHERE id = ?
                ''', (contact_id,))
        
        return jsonify({'success': True, 'message': 'Activity simulated'})
        
    except Exception as e:
        logging.error(f"Error simulating activity: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/reports/export', methods=['GET'])
@require_auth
@require_role(['admin'])
def export_reports():
    """Export reports as CSV"""
    try:
        import csv
        import io
        from flask import make_response
        
        # Create CSV data
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Get comprehensive data
        with db_manager.get_connection() as conn:
            conn.row_factory = db_manager.get_connection().row_factory
            cursor = conn.cursor()
            
            # 1. Dashboard Summary
            writer.writerow(['=== DASHBOARD SUMMARY ==='])
            writer.writerow(['Metric', 'Value'])
            
            cursor.execute('SELECT COUNT(*) as count FROM calls')
            total_calls = cursor.fetchone()['count']
            writer.writerow(['Total Calls Made', total_calls])
            
            cursor.execute('SELECT SUM(duration) as total_seconds FROM calls WHERE duration IS NOT NULL')
            total_seconds = cursor.fetchone()['total_seconds'] or 0
            total_minutes = total_seconds // 60
            writer.writerow(['Total Minutes', total_minutes])
            
            cursor.execute('SELECT COUNT(*) as count FROM contacts WHERE dnd_status = "dnd"')
            dnd_count = cursor.fetchone()['count']
            writer.writerow(['DND Filtered Numbers', dnd_count])
            
            # Status breakdown
            cursor.execute('''
                SELECT 
                    SUM(CASE WHEN outcome = 'interested' THEN 1 ELSE 0 END) as interested,
                    SUM(CASE WHEN outcome = 'not_interested' THEN 1 ELSE 0 END) as not_interested,
                    SUM(CASE WHEN outcome = 'follow_up' THEN 1 ELSE 0 END) as follow_up
                FROM calls WHERE outcome IS NOT NULL
            ''')
            status_data = cursor.fetchone()
            writer.writerow(['Interested', status_data['interested'] or 0])
            writer.writerow(['Not Interested', status_data['not_interested'] or 0])
            writer.writerow(['Follow-up', status_data['follow_up'] or 0])
            
            writer.writerow([])  # Empty row
            
            # 2. Agent Performance
            writer.writerow(['=== AGENT PERFORMANCE ==='])
            writer.writerow(['Agent Name', 'Calls Made', 'Avg Duration (min)', 'Follow-ups', 'Success Rate (%)'])
            
            cursor.execute('''
                SELECT 
                    a.name,
                    COUNT(c.id) as calls_made,
                    ROUND(AVG(c.duration) / 60.0, 1) as avg_duration_minutes,
                    SUM(CASE WHEN c.outcome = 'follow_up' THEN 1 ELSE 0 END) as follow_ups,
                    ROUND(
                        (SUM(CASE WHEN c.outcome = 'interested' THEN 1 ELSE 0 END) * 100.0) / 
                        NULLIF(COUNT(c.id), 0), 0
                    ) as success_rate
                FROM agents a
                LEFT JOIN calls c ON a.id = c.agent_id
                WHERE a.is_active = 1
                GROUP BY a.id, a.name
                ORDER BY calls_made DESC
            ''')
            
            for row in cursor.fetchall():
                writer.writerow([
                    row['name'],
                    row['calls_made'],
                    row['avg_duration_minutes'] or 0,
                    row['follow_ups'],
                    row['success_rate'] or 0
                ])
            
            writer.writerow([])  # Empty row
            
            # 3. Call Details
            writer.writerow(['=== CALL DETAILS ==='])
            writer.writerow(['Contact Name', 'Phone', 'Agent', 'Outcome', 'Duration (sec)', 'Notes', 'Date'])
            
            cursor.execute('''
                SELECT 
                    co.name as contact_name,
                    co.phone_number,
                    a.name as agent_name,
                    c.outcome,
                    c.duration,
                    c.manual_notes,
                    c.started_at
                FROM calls c
                JOIN contacts co ON c.contact_id = co.id
                JOIN agents a ON c.agent_id = a.id
                ORDER BY c.started_at DESC
            ''')
            
            for row in cursor.fetchall():
                writer.writerow([
                    row['contact_name'],
                    row['phone_number'],
                    row['agent_name'],
                    row['outcome'] or 'N/A',
                    row['duration'] or 0,
                    row['manual_notes'] or '',
                    row['started_at']
                ])
        
        # Create response
        output.seek(0)
        response = make_response(output.getvalue())
        response.headers['Content-Type'] = 'text/csv'
        response.headers['Content-Disposition'] = 'attachment; filename=telephonic_reports.csv'
        
        return response
        
    except Exception as e:
        logging.error(f"Error exporting reports: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/agent/exported-data', methods=['GET'])
@require_auth
def get_exported_data():
    """Get exported data for agent view"""
    try:
        user_role = session['user_role']
        user_id = session['user_id']
        
        if user_role != 'agent':
            return jsonify({'error': 'Access denied'}), 403
        
        # Get data that would be in the CSV export
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get agent's own performance
            cursor.execute('''
                SELECT 
                    COUNT(c.id) as calls_made,
                    ROUND(AVG(c.duration) / 60.0, 1) as avg_duration_minutes,
                    SUM(CASE WHEN c.outcome = 'follow_up' THEN 1 ELSE 0 END) as follow_ups,
                    ROUND(
                        (SUM(CASE WHEN c.outcome = 'interested' THEN 1 ELSE 0 END) * 100.0) / 
                        NULLIF(COUNT(c.id), 0), 0
                    ) as success_rate
                FROM calls c
                WHERE c.agent_id = ?
            ''', (user_id,))
            
            agent_stats = cursor.fetchone()
            if agent_stats:
                agent_stats = {
                    'calls_made': agent_stats[0],
                    'avg_duration_minutes': agent_stats[1] or 0,
                    'follow_ups': agent_stats[2] or 0,
                    'success_rate': agent_stats[3] or 0
                }
            
            # Get agent's call history
            cursor.execute('''
                SELECT 
                    co.name as contact_name,
                    co.phone_number,
                    c.outcome,
                    c.duration,
                    c.manual_notes,
                    c.started_at
                FROM calls c
                JOIN contacts co ON c.contact_id = co.id
                WHERE c.agent_id = ?
                ORDER BY c.started_at DESC
                LIMIT 20
            ''', (user_id,))
            
            call_history = []
            for row in cursor.fetchall():
                call_history.append({
                    'contact_name': row[0],
                    'phone_number': row[1],
                    'outcome': row[2],
                    'duration': row[3],
                    'manual_notes': row[4],
                    'started_at': row[5]
                })
            
            # Get overall team stats (limited view for agent)
            cursor.execute('SELECT COUNT(*) FROM calls')
            total_calls = cursor.fetchone()[0]
            
            cursor.execute('''
                SELECT 
                    SUM(CASE WHEN outcome = 'interested' THEN 1 ELSE 0 END) as interested,
                    SUM(CASE WHEN outcome = 'not_interested' THEN 1 ELSE 0 END) as not_interested,
                    SUM(CASE WHEN outcome = 'follow_up' THEN 1 ELSE 0 END) as follow_up
                FROM calls WHERE outcome IS NOT NULL
            ''')
            team_stats = cursor.fetchone()
            if team_stats:
                team_stats = {
                    'interested': team_stats[0] or 0,
                    'not_interested': team_stats[1] or 0,
                    'follow_up': team_stats[2] or 0
                }
        
        return jsonify({
            'success': True,
            'data': {
                'agent_stats': agent_stats if agent_stats else {
                    'calls_made': 0,
                    'avg_duration_minutes': 0,
                    'follow_ups': 0,
                    'success_rate': 0
                },
                'call_history': call_history,
                'team_stats': {
                    'total_calls': total_calls,
                    'interested': team_stats['interested'] if team_stats else 0,
                    'not_interested': team_stats['not_interested'] if team_stats else 0,
                    'follow_up': team_stats['follow_up'] if team_stats else 0
                }
            }
        })
        
    except Exception as e:
        logging.error(f"Error getting exported data: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/contacts/upload', methods=['POST'])
@require_auth
@require_role(['admin'])
def upload_contacts():
    """Upload contacts from CSV/Excel file - Universal file handler"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'}), 400
        
        # Universal file reader - handles any format
        import csv
        import io
        import pandas as pd
        
        contacts_data = []
        filename = file.filename.lower()
        
        try:
            # Try Excel first
            if filename.endswith('.xlsx') or filename.endswith('.xls'):
                file.seek(0)
                df = pd.read_excel(file)
                contacts_data = df.to_dict('records')
            else:
                # Try CSV
                file.seek(0)
                file_content = file.read().decode('utf-8')
                csv_reader = csv.DictReader(io.StringIO(file_content))
                contacts_data = list(csv_reader)
        except Exception as e:
            # If both fail, try to read as plain text and parse manually
            try:
                file.seek(0)
                content = file.read().decode('utf-8')
                lines = content.strip().split('\n')
                if len(lines) > 1:
                    # Assume first line is header
                    headers = [h.strip() for h in lines[0].split(',')]
                    for line in lines[1:]:
                        values = [v.strip() for v in line.split(',')]
                        if len(values) >= 2:  # At least name and phone
                            row_dict = {}
                            for i, header in enumerate(headers):
                                if i < len(values):
                                    row_dict[header] = values[i]
                            contacts_data.append(row_dict)
            except Exception as e2:
                return jsonify({'success': False, 'error': f'Could not read file: {str(e2)}'}), 400
        
        contacts = []
        for row in contacts_data:
            # Smart column detection - find the best match for each field
            name = ''
            phone = ''
            status = 'ONGOING'
            notes = ''
            
            # Find name field (most flexible)
            for key, value in row.items():
                if value and isinstance(value, str):
                    key_lower = key.lower().strip()
                    value = str(value).strip()
                    
                    # Name detection
                    if not name and any(word in key_lower for word in ['name', 'customer', 'client', 'person']):
                        name = value
                    
                    # Phone detection
                    elif not phone and any(word in key_lower for word in ['phone', 'mobile', 'contact', 'number']):
                        phone = value
                    
                    # Notes detection
                    elif not notes and any(word in key_lower for word in ['note', 'comment', 'remark', 'description']):
                        notes = value
                    
                    # Status detection
                    elif status == 'ONGOING' and any(word in key_lower for word in ['status', 'state', 'stage']):
                        status = value or 'ONGOING'
            
            # If we still don't have name/phone, try to get from first two columns
            if not name or not phone:
                values = [str(v).strip() for v in row.values() if v and str(v).strip()]
                if len(values) >= 2:
                    if not name:
                        name = values[0]
                    if not phone:
                        phone = values[1]
                elif len(values) >= 1 and not name:
                    name = values[0]
            
            if name and phone:
                contacts.append({
                    'name': name,
                    'phone_number': phone,
                    'notes': f"{notes} | Status: {status}",
                    'dnd_status': 'pending'
                })
            else:
                # Log what we couldn't process
                logging.info(f"Could not process row: {row} - Name: '{name}', Phone: '{phone}'")
        
        # Add contacts to database
        added_count = 0
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            for contact in contacts:
                try:
                    cursor.execute('''
                        INSERT INTO contacts (name, phone_number, notes, dnd_status)
                        VALUES (?, ?, ?, ?)
                    ''', (contact['name'], contact['phone_number'], contact['notes'], contact['dnd_status']))
                    added_count += 1
                except sqlite3.IntegrityError:
                    # Skip duplicates
                    pass
                except Exception as e:
                    logging.warning(f"Error adding contact {contact['name']}: {str(e)}")
                    pass
            
            # Commit the transaction
            conn.commit()
                
        return jsonify({
            'success': True, 
            'count': added_count, 
            'total_processed': len(contacts),
            'message': f'Successfully uploaded {added_count} contacts from {len(contacts_data)} rows'
        })
                
    except Exception as e:
        logging.error(f"Error uploading contacts: {str(e)}")
        logging.error(f"Error type: {type(e).__name__}")
        import traceback
        logging.error(f"Traceback: {traceback.format_exc()}")
        return jsonify({'success': False, 'error': f'Upload failed: {str(e)}'})

@app.route('/api/contacts/upload-multiple', methods=['POST'])
@require_auth
@require_role(['admin'])
def upload_multiple_contacts():
    """Upload multiple contact files at once"""
    try:
        if 'files' not in request.files:
            return jsonify({'success': False, 'error': 'No files provided'}), 400
        
        files = request.files.getlist('files')
        if not files or all(f.filename == '' for f in files):
            return jsonify({'success': False, 'error': 'No files selected'}), 400
        
        total_contacts = 0
        total_processed = 0
        file_results = []
        
        for file in files:
            if file.filename == '':
                continue
                
            # Process each file using the same logic as single upload
            import csv
            import io
            import pandas as pd
            
            contacts_data = []
            filename = file.filename.lower()
            
            try:
                # Try Excel first
                if filename.endswith('.xlsx') or filename.endswith('.xls'):
                    file.seek(0)
                    df = pd.read_excel(file)
                    contacts_data = df.to_dict('records')
                else:
                    # Try CSV
                    file.seek(0)
                    file_content = file.read().decode('utf-8')
                    csv_reader = csv.DictReader(io.StringIO(file_content))
                    contacts_data = list(csv_reader)
            except Exception as e:
                file_results.append({
                    'filename': file.filename,
                    'success': False,
                    'error': f'Could not read file: {str(e)}'
                })
                continue
            
            contacts = []
            for row in contacts_data:
                # Smart column detection - same logic as single upload
                name = ''
                phone = ''
                status = 'ONGOING'
                notes = ''
                
                for key, value in row.items():
                    if value and isinstance(value, str):
                        key_lower = key.lower().strip()
                        value = str(value).strip()
                        
                        if not name and any(word in key_lower for word in ['name', 'customer', 'client', 'person']):
                            name = value
                        elif not phone and any(word in key_lower for word in ['phone', 'mobile', 'contact', 'number']):
                            phone = value
                        elif not notes and any(word in key_lower for word in ['note', 'comment', 'remark', 'description']):
                            notes = value
                        elif status == 'ONGOING' and any(word in key_lower for word in ['status', 'state', 'stage']):
                            status = value or 'ONGOING'
                
                if not name or not phone:
                    values = [str(v).strip() for v in row.values() if v and str(v).strip()]
                    if len(values) >= 2:
                        if not name:
                            name = values[0]
                        if not phone:
                            phone = values[1]
                    elif len(values) >= 1 and not name:
                        name = values[0]
                
                if name and phone:
                    contacts.append({
                        'name': name,
                        'phone_number': phone,
                        'notes': f"{notes} | Status: {status}",
                        'dnd_status': 'pending'
                    })
            
            # Add contacts to database
            added_count = 0
            with db_manager.get_connection() as conn:
                cursor = conn.cursor()
                for contact in contacts:
                    try:
                        cursor.execute('''
                            INSERT INTO contacts (name, phone_number, notes, dnd_status)
                            VALUES (?, ?, ?, ?)
                        ''', (contact['name'], contact['phone_number'], contact['notes'], contact['dnd_status']))
                        added_count += 1
                    except sqlite3.IntegrityError:
                        pass
                    except Exception as e:
                        logging.warning(f"Error adding contact {contact['name']}: {str(e)}")
                        pass
                
                conn.commit()
            
            file_results.append({
                'filename': file.filename,
                'success': True,
                'count': added_count,
                'total_processed': len(contacts)
            })
            
            total_contacts += added_count
            total_processed += len(contacts)
        
        return jsonify({
            'success': True,
            'total_files': len(file_results),
            'total_contacts': total_contacts,
            'total_processed': total_processed,
            'file_results': file_results,
            'message': f'Successfully processed {len(file_results)} files, uploaded {total_contacts} contacts'
        })
        
    except Exception as e:
        logging.error(f"Error uploading multiple contacts: {str(e)}")
        return jsonify({'success': False, 'error': f'Upload failed: {str(e)}'})

@app.route('/api/contacts/export', methods=['GET'])
@require_auth
@require_role(['admin'])
def export_contacts():
    """Export all contacts to CSV"""
    try:
        with db_manager.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT c.id, c.name, c.phone_number, c.dnd_status, c.status, c.notes,
                       a.name as assigned_agent_name, c.created_at, c.updated_at
                FROM contacts c
                LEFT JOIN agents a ON c.assigned_agent_id = a.id
                ORDER BY c.created_at DESC
            ''')
            contacts = [dict(row) for row in cursor.fetchall()]
        
        # Create CSV content
        import csv
        import io
        
        output = io.StringIO()
        if contacts:
            fieldnames = ['id', 'name', 'phone_number', 'dnd_status', 'status', 'notes', 'assigned_agent_name', 'created_at', 'updated_at']
            writer = csv.DictWriter(output, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(contacts)
        
        csv_content = output.getvalue()
        output.close()
        
        from flask import Response
        return Response(
            csv_content,
            mimetype='text/csv',
            headers={'Content-Disposition': 'attachment; filename=contacts_export.csv'}
        )
        
    except Exception as e:
        logging.error(f"Error exporting contacts: {str(e)}")
        return jsonify({'error': 'Export failed'}), 500

@app.route('/api/calls/export', methods=['GET'])
@require_auth
@require_role(['admin'])
def export_calls():
    """Export all call history to CSV"""
    try:
        with db_manager.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT c.id, co.name as contact_name, co.phone_number as contact_phone, 
                       a.name as agent_name, c.duration, c.status, c.outcome as review, 
                       c.manual_notes as customer_notes, c.started_at as created_at, c.ended_at as updated_at
                FROM calls c
                JOIN contacts co ON c.contact_id = co.id
                JOIN agents a ON c.agent_id = a.id
                ORDER BY c.started_at DESC
            ''')
            calls = [dict(row) for row in cursor.fetchall()]
        
        # Create CSV content
        import csv
        import io
        
        output = io.StringIO()
        fieldnames = ['id', 'contact_name', 'contact_phone', 'agent_name', 'duration', 'status', 'review', 'customer_notes', 'created_at', 'updated_at']
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        if calls:
            writer.writerows(calls)
        
        csv_content = output.getvalue()
        output.close()
        
        from flask import Response
        return Response(
            csv_content,
            mimetype='text/csv',
            headers={'Content-Disposition': 'attachment; filename=calls_export.csv'}
        )
        
    except Exception as e:
        logging.error(f"Error exporting calls: {str(e)}")
        import traceback
        logging.error(f"Traceback: {traceback.format_exc()}")
        return jsonify({'error': f'Export failed: {str(e)}'}), 500

@app.route('/api/agents/export', methods=['GET'])
@require_auth
@require_role(['admin'])
def export_agents():
    """Export all agents to CSV"""
    try:
        with db_manager.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, name, username, role, is_active, created_at
                FROM agents
                ORDER BY created_at DESC
            ''')
            agents = [dict(row) for row in cursor.fetchall()]
        
        # Create CSV content
        import csv
        import io
        
        output = io.StringIO()
        fieldnames = ['id', 'name', 'username', 'role', 'is_active', 'created_at']
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        if agents:
            writer.writerows(agents)
        
        csv_content = output.getvalue()
        output.close()
        
        from flask import Response
        return Response(
            csv_content,
            mimetype='text/csv',
            headers={'Content-Disposition': 'attachment; filename=agents_export.csv'}
        )
        
    except Exception as e:
        logging.error(f"Error exporting agents: {str(e)}")
        import traceback
        logging.error(f"Traceback: {traceback.format_exc()}")
        return jsonify({'error': f'Export failed: {str(e)}'}), 500

@app.route('/api/dashboard/export-all', methods=['GET'])
@require_auth
@require_role(['admin'])
def export_all_data():
    """Export all dashboard data to Excel file"""
    try:
        import pandas as pd
        import io
        
        with db_manager.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            
            # Get contacts
            cursor = conn.cursor()
            cursor.execute('''
                SELECT c.id, c.name, c.phone_number, c.dnd_status, c.status, c.notes,
                       a.name as assigned_agent_name, c.created_at, c.updated_at
                FROM contacts c
                LEFT JOIN agents a ON c.assigned_agent_id = a.id
                ORDER BY c.created_at DESC
            ''')
            contacts = [dict(row) for row in cursor.fetchall()]
            
            # Get calls
            cursor.execute('''
                SELECT c.id, co.name as contact_name, co.phone_number as contact_phone, 
                       a.name as agent_name, c.duration, c.status, c.outcome as review, 
                       c.manual_notes as customer_notes, c.started_at as created_at, c.ended_at as updated_at
                FROM calls c
                JOIN contacts co ON c.contact_id = co.id
                JOIN agents a ON c.agent_id = a.id
                ORDER BY c.started_at DESC
            ''')
            calls = [dict(row) for row in cursor.fetchall()]
            
            # Get agents
            cursor.execute('''
                SELECT id, name, username, role, is_active, created_at
                FROM agents
                ORDER BY created_at DESC
            ''')
            agents = [dict(row) for row in cursor.fetchall()]
        
        # Create Excel file with multiple sheets
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            if contacts:
                pd.DataFrame(contacts).to_excel(writer, sheet_name='Contacts', index=False)
            if calls:
                pd.DataFrame(calls).to_excel(writer, sheet_name='Calls', index=False)
            if agents:
                pd.DataFrame(agents).to_excel(writer, sheet_name='Agents', index=False)
        
        output.seek(0)
        
        from flask import Response
        return Response(
            output.getvalue(),
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            headers={'Content-Disposition': 'attachment; filename=dashboard_export.xlsx'}
        )
        
    except Exception as e:
        logging.error(f"Error exporting all data: {str(e)}")
        return jsonify({'error': 'Export failed'}), 500

@app.route('/api/dnd/check-all', methods=['POST'])
@require_auth
@require_role(['admin'])
def check_all_dnd():
    """Check DND status for all pending contacts"""
    try:
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get all pending contacts
            cursor.execute('SELECT id FROM contacts WHERE dnd_status = "pending"')
            pending_contacts = cursor.fetchall()
            
            checked_count = 0
            for contact in pending_contacts:
                # Simulate DND check (random assignment)
                dnd_status = 'dnd' if contact[0] % 3 == 0 else 'non_dnd'
                cursor.execute('''
                    UPDATE contacts SET dnd_status = ? WHERE id = ?
                ''', (dnd_status, contact[0]))
                checked_count += 1
        
        return jsonify({'success': True, 'checked': checked_count})
        
    except Exception as e:
        logging.error(f"Error checking DND: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/contacts/assign-all', methods=['POST'])
@require_auth
@require_role(['admin'])
def assign_all_contacts():
    """Assign all non-DND contacts to an agent"""
    try:
        data = request.get_json()
        agent_id = data.get('agent_id')
        
        if not agent_id:
            return jsonify({'success': False, 'error': 'Agent ID required'}), 400
        
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get all non-DND contacts
            cursor.execute('SELECT id FROM contacts WHERE dnd_status = "non_dnd"')
            non_dnd_contacts = cursor.fetchall()
            
            assigned_count = 0
            for contact in non_dnd_contacts:
                cursor.execute('''
                    UPDATE contacts SET assigned_agent_id = ? WHERE id = ?
                ''', (agent_id, contact[0]))
                assigned_count += 1
        
        return jsonify({'success': True, 'assigned': assigned_count})
        
    except Exception as e:
        logging.error(f"Error assigning contacts: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/agents/<int:agent_id>/deactivate', methods=['POST'])
@require_auth
@require_role(['admin'])
def deactivate_agent(agent_id):
    """Deactivate an agent"""
    try:
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('UPDATE agents SET is_active = 0 WHERE id = ?', (agent_id,))
            
            if cursor.rowcount > 0:
                return jsonify({'success': True})
            else:
                return jsonify({'success': False, 'error': 'Agent not found'}), 404
        
    except Exception as e:
        logging.error(f"Error deactivating agent: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/system/reset', methods=['POST'])
@require_auth
@require_role(['admin'])
def reset_database():
    """Reset database (WARNING: This will delete all data)"""
    try:
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            
            # Clear all data
            cursor.execute('DELETE FROM calls')
            cursor.execute('DELETE FROM contacts')
            cursor.execute('DELETE FROM agents WHERE role = "agent"')  # Keep admin users
            
            # Recreate default agent
            cursor.execute('''
                INSERT INTO agents (username, password_hash, name, role)
                VALUES (?, ?, ?, ?)
            ''', ('agent', 'hashed_password', 'Default Agent', 'agent'))
        
        return jsonify({'success': True})
        
    except Exception as e:
        logging.error(f"Error resetting database: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/system/backup', methods=['GET'])
@require_auth
@require_role(['admin'])
def backup_data():
    """Create a backup of all data"""
    try:
        import json
        
        backup_data = {}
        
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            
            # Backup contacts
            cursor.execute('SELECT * FROM contacts')
            backup_data['contacts'] = [dict(row) for row in cursor.fetchall()]
            
            # Backup agents
            cursor.execute('SELECT * FROM agents')
            backup_data['agents'] = [dict(row) for row in cursor.fetchall()]
            
            # Backup calls
            cursor.execute('SELECT * FROM calls')
            backup_data['calls'] = [dict(row) for row in cursor.fetchall()]
        
        # Create JSON response
        response = make_response(json.dumps(backup_data, indent=2))
        response.headers['Content-Type'] = 'application/json'
        response.headers['Content-Disposition'] = 'attachment; filename=telephonic_backup.json'
        
        return response
        
    except Exception as e:
        logging.error(f"Error creating backup: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/system/logs', methods=['GET'])
@require_auth
@require_role(['admin'])
def get_system_logs():
    """Get system logs"""
    try:
        # For demo purposes, return sample logs
        logs = """System Logs:
        
2025-09-24 16:30:00 - INFO - System started
2025-09-24 16:30:01 - INFO - Database initialized
2025-09-24 16:30:02 - INFO - Admin user logged in
2025-09-24 16:30:15 - INFO - Agent user logged in
2025-09-24 16:30:20 - INFO - Call started: Contact ID 1
2025-09-24 16:30:25 - INFO - Call completed: Duration 120s
2025-09-24 16:30:30 - INFO - CSV export requested
2025-09-24 16:30:35 - INFO - DND check completed: 10 contacts processed"""
        
        return jsonify({'success': True, 'logs': logs})
        
    except Exception as e:
        logging.error(f"Error getting logs: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/reports/call_summary')
@require_auth
@require_role(['admin'])
def generate_call_summary_report():
    """Generate call summary report"""
    try:
        with db_manager.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Get call summary data
            cursor.execute('''
                SELECT 
                    COUNT(*) as total_calls,
                    SUM(duration) as total_duration,
                    AVG(duration) as avg_duration,
                    SUM(CASE WHEN outcome = 'interested' THEN 1 ELSE 0 END) as interested_calls,
                    SUM(CASE WHEN outcome = 'not_interested' THEN 1 ELSE 0 END) as not_interested_calls,
                    SUM(CASE WHEN outcome = 'follow_up' THEN 1 ELSE 0 END) as follow_up_calls
                FROM calls
            ''')
            
            summary = dict(cursor.fetchone())
            
            # Get calls by date
            cursor.execute('''
                SELECT DATE(started_at) as call_date, COUNT(*) as calls_count
                FROM calls
                GROUP BY DATE(started_at)
                ORDER BY call_date DESC
                LIMIT 7
            ''')
            
            daily_calls = [dict(row) for row in cursor.fetchall()]
            
            report = {
                'summary': summary,
                'daily_calls': daily_calls,
                'generated_at': datetime.now().isoformat()
            }
            
        return jsonify({'success': True, 'report': report})
        
    except Exception as e:
        logging.error(f"Error generating call summary report: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/reports/agent_performance')
@require_auth
@require_role(['admin'])
def generate_agent_performance_report():
    """Generate agent performance report"""
    try:
        with db_manager.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT 
                    a.id,
                    a.name,
                    a.username,
                    COUNT(c.id) as total_calls,
                    SUM(c.duration) as total_duration,
                    AVG(c.duration) as avg_duration,
                    SUM(CASE WHEN c.outcome = 'interested' THEN 1 ELSE 0 END) as interested_calls,
                    SUM(CASE WHEN c.outcome = 'not_interested' THEN 1 ELSE 0 END) as not_interested_calls,
                    SUM(CASE WHEN c.outcome = 'follow_up' THEN 1 ELSE 0 END) as follow_up_calls,
                    ROUND(
                        (SUM(CASE WHEN c.outcome = 'interested' THEN 1 ELSE 0 END) * 100.0) / 
                        NULLIF(COUNT(c.id), 0), 2
                    ) as success_rate
                FROM agents a
                LEFT JOIN calls c ON a.id = c.agent_id
                WHERE a.is_active = 1
                GROUP BY a.id, a.name, a.username
                ORDER BY total_calls DESC
            ''')
            
            agents = [dict(row) for row in cursor.fetchall()]
            
            report = {
                'agents': agents,
                'generated_at': datetime.now().isoformat()
            }
            
        return jsonify({'success': True, 'report': report})
        
    except Exception as e:
        logging.error(f"Error generating agent performance report: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/calls/history')
@require_auth
@require_role(['admin', 'agent'])
def get_call_history():
    """Get detailed call history with reviews"""
    try:
        time_filter = request.args.get('filter', 'today')
        
        # Calculate date range based on filter
        if time_filter == 'today':
            date_condition = "DATE(c.started_at) = DATE('now')"
        elif time_filter == 'week':
            date_condition = "c.started_at >= datetime('now', '-7 days')"
        elif time_filter == 'month':
            date_condition = "c.started_at >= datetime('now', '-30 days')"
        else:  # all
            date_condition = "1=1"
        
        with db_manager.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute(f'''
                SELECT 
                    c.id,
                    c.started_at,
                    c.ended_at,
                    c.duration,
                    c.outcome,
                    c.manual_notes,
                    c.ai_summary,
                    a.name as agent_name,
                    a.username as agent_username,
                    co.name as customer_name,
                    co.phone_number,
                    co.notes as customer_notes
                FROM calls c
                JOIN agents a ON c.agent_id = a.id
                JOIN contacts co ON c.contact_id = co.id
                WHERE {date_condition}
                ORDER BY c.started_at DESC
                LIMIT 100
            ''')
            
            calls = []
            for row in cursor.fetchall():
                call = dict(row)
                
                # Format duration
                if call['duration']:
                    minutes = call['duration'] // 60
                    seconds = call['duration'] % 60
                    call['duration_formatted'] = f"{minutes}m {seconds}s"
                else:
                    call['duration_formatted'] = "N/A"
                
                # Format date
                if call['started_at']:
                    call['date_formatted'] = call['started_at'][:16].replace('T', ' ')
                else:
                    call['date_formatted'] = "N/A"
                
                # Extract customer query and solution from AI summary
                ai_summary = call.get('ai_summary', '')
                if ai_summary:
                    # Try to extract query and solution from AI summary
                    call['customer_query'] = ai_summary.split('Query: ')[1].split('\n')[0] if 'Query: ' in ai_summary else 'N/A'
                    call['solution_provided'] = ai_summary.split('Solution: ')[1].split('\n')[0] if 'Solution: ' in ai_summary else 'N/A'
                else:
                    call['customer_query'] = 'N/A'
                    call['solution_provided'] = 'N/A'
                
                calls.append(call)
            
        return jsonify({'success': True, 'calls': calls})
        
    except Exception as e:
        logging.error(f"Error getting call history: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/reports/<report_type>')
@require_auth
@require_role(['admin'])
def generate_report(report_type):
    """Generate reports"""
    try:
        # This would generate and return report data
        # For now, return a placeholder
        return jsonify({'success': True, 'message': f'Report {report_type} generated'})
        
    except Exception as e:
        logging.error(f"Error generating report: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

if __name__ == '__main__':
    # Create default admin user if none exists
    try:
        admin_user = db_manager.get_agent_by_username('admin')
        if not admin_user:
            password_hash = bcrypt.hashpw('admin123'.encode('utf-8'), bcrypt.gensalt())
            db_manager.add_agent('admin', password_hash.decode('utf-8'), 'Administrator', 'admin')
            logging.info("Default admin user created (username: admin, password: admin123)")
    except Exception as e:
        logging.error(f"Error creating default admin: {str(e)}")

# AI Agent System for Automated Calling
class AIAgent:
    def __init__(self):
        self.is_running = False
        self.current_calls = {}
        self.conversation_templates = {
            'greeting': [
                "Hello! This is {agent_name} calling from our company. How are you doing today?",
                "Hi there! I'm {agent_name} and I'm calling to discuss an exciting opportunity. Do you have a moment?",
                "Good day! This is {agent_name} calling. I hope I'm not catching you at a bad time?"
            ],
            'interest_check': [
                "I'm calling about our premium services that could really benefit your business. Are you interested in learning more?",
                "We have some amazing solutions that could help improve your operations. Would you like to hear about them?",
                "I'd love to tell you about our latest offerings that many businesses are finding very valuable. Are you interested?"
            ],
            'objection_handling': [
                "I understand your concern. Let me explain how this actually saves you money in the long run.",
                "That's a common concern, but let me share how other customers have benefited from this solution.",
                "I appreciate you sharing that. Let me show you how we can work around that challenge."
            ],
            'closing': [
                "Based on our conversation, it sounds like this could be a great fit for you. Would you like to schedule a follow-up?",
                "I think this solution would really help your business. Shall we set up a demo for next week?",
                "It seems like you're interested. Would you like me to send you more information and schedule a call?"
            ]
        }
    
    def simulate_conversation(self, customer_name, phone_number):
        """Simulate an AI conversation with a customer"""
        conversation = []
        
        # Greeting
        greeting = random.choice(self.conversation_templates['greeting']).format(agent_name="AI Agent")
        conversation.append(f"AI Agent: {greeting}")
        
        # Simulate customer response
        customer_responses = [
            f"{customer_name}: Hello, yes I have a moment.",
            f"{customer_name}: Hi, what's this about?",
            f"{customer_name}: I'm a bit busy, but go ahead.",
            f"{customer_name}: Sure, I can listen for a few minutes."
        ]
        conversation.append(random.choice(customer_responses))
        
        # Interest check
        interest_check = random.choice(self.conversation_templates['interest_check'])
        conversation.append(f"AI Agent: {interest_check}")
        
        # Simulate customer interest level
        interest_levels = [
            f"{customer_name}: That sounds interesting, tell me more.",
            f"{customer_name}: I'm not sure, what exactly do you offer?",
            f"{customer_name}: I might be interested, but I need to know more details.",
            f"{customer_name}: I'm not really looking for anything right now."
        ]
        conversation.append(random.choice(interest_levels))
        
        # AI response based on interest
        if "not really looking" in conversation[-1]:
            conversation.append("AI Agent: I understand. Let me just quickly share how this has helped similar businesses, and then I'll let you go.")
            conversation.append(f"{customer_name}: Okay, but make it quick.")
        else:
            conversation.append("AI Agent: Great! Let me explain our key benefits and how they can help your business specifically.")
        
        # Closing
        closing = random.choice(self.conversation_templates['closing'])
        conversation.append(f"AI Agent: {closing}")
        
        # Final customer response
        final_responses = [
            f"{customer_name}: Yes, that sounds good. Send me the information.",
            f"{customer_name}: I'll think about it and get back to you.",
            f"{customer_name}: Not interested right now, but maybe in the future.",
            f"{customer_name}: Sure, let's schedule something for next week."
        ]
        conversation.append(random.choice(final_responses))
        
        return conversation
    
    def analyze_conversation(self, conversation):
        """Analyze conversation to determine outcome and generate review"""
        conversation_text = " ".join(conversation).lower()
        
        # Determine outcome based on conversation
        if any(word in conversation_text for word in ["yes", "interested", "schedule", "demo", "information"]):
            outcome = "interested"
        elif any(word in conversation_text for word in ["think", "consider", "maybe", "future"]):
            outcome = "follow_up"
        else:
            outcome = "not_interested"
        
        # Generate AI review
        if outcome == "interested":
            review = "Customer showed strong interest in our services. They requested more information and are open to scheduling a follow-up meeting. High potential for conversion."
        elif outcome == "follow_up":
            review = "Customer showed moderate interest but needs time to consider. They're open to future contact and may be interested after evaluation. Good follow-up candidate."
        else:
            review = "Customer is not currently interested in our services. They may be open to future contact when their situation changes. Low immediate potential."
        
        return outcome, review

# Global AI Agent instance
ai_agent = AIAgent()

@app.route('/api/ai-agent/start-automation', methods=['POST'])
@require_auth
@require_role('admin')
def start_ai_automation():
    """Start automated AI calling system"""
    try:
        data = request.get_json()
        agent_id = data.get('agent_id')
        
        if not agent_id:
            return jsonify({'success': False, 'error': 'Agent ID required'})
        
        # Check if agent exists
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT id, name FROM agents WHERE id = ?', (agent_id,))
            agent = cursor.fetchone()
            
            if not agent:
                return jsonify({'success': False, 'error': 'Agent not found or inactive'})
        
        # Start automation in background thread
        if not ai_agent.is_running:
            ai_agent.is_running = True
            automation_thread = threading.Thread(
                target=run_automated_calling,
                args=(agent_id, agent[1]),
                daemon=True
            )
            automation_thread.start()
            
            return jsonify({
                'success': True,
                'message': f'AI automation started for agent {agent[1]}'
            })
        else:
            return jsonify({'success': False, 'error': 'AI automation is already running'})
            
    except Exception as e:
        logging.error(f"Error starting AI automation: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/ai-agent/stop-automation', methods=['POST'])
@require_auth
@require_role('admin')
def stop_ai_automation():
    """Stop automated AI calling system"""
    try:
        ai_agent.is_running = False
        return jsonify({
            'success': True,
            'message': 'AI automation stopped'
        })
    except Exception as e:
        logging.error(f"Error stopping AI automation: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/ai-agent/status', methods=['GET'])
@require_auth
@require_role('admin')
def get_ai_automation_status():
    """Get AI automation status"""
    try:
        return jsonify({
            'success': True,
            'is_running': ai_agent.is_running,
            'current_calls': len(ai_agent.current_calls),
            'active_agents': list(ai_agent.current_calls.keys())
        })
    except Exception as e:
        logging.error(f"Error getting AI automation status: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

def run_automated_calling(agent_id, agent_name):
    """Run automated calling process"""
    try:
        logging.info(f"Starting automated calling for agent {agent_name} (ID: {agent_id})")
        
        while ai_agent.is_running:
            # Get pending contacts for this agent
            with db_manager.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT id, name, phone_number, notes 
                    FROM contacts 
                    WHERE dnd_status != 'dnd' 
                    AND status IN ('not_called', 'ONGOING')
                    ORDER BY RANDOM()
                    LIMIT 1
                ''')
                contact = cursor.fetchone()
                
                if not contact:
                    logging.info("No more contacts to call. Stopping automation.")
                    break
                
                contact_id, customer_name, phone_number, notes = contact
                
                # Start call
                logging.info(f"AI Agent calling {customer_name} at {phone_number}")
                
                # Simulate call duration (30-300 seconds)
                call_duration = random.randint(30, 300)
                
                # Simulate conversation
                conversation = ai_agent.simulate_conversation(customer_name, phone_number)
                
                # Analyze conversation
                outcome, review = ai_agent.analyze_conversation(conversation)
                
                # Create call record
                cursor.execute('''
                    INSERT INTO calls (agent_id, contact_id, started_at, ended_at, duration, outcome, manual_notes, ai_summary, status)
                    VALUES (?, ?, datetime('now'), datetime('now', '+{} seconds'), ?, ?, ?, ?, 'completed')
                '''.format(call_duration), (
                    agent_id, contact_id, call_duration, outcome, review, 
                    f"AI Conversation:\n" + "\n".join(conversation)
                ))
                
                # Update contact status
                cursor.execute('''
                    UPDATE contacts 
                    SET status = ?, notes = ?
                    WHERE id = ?
                ''', (outcome.upper(), f"{notes}\nAI Call: {review}", contact_id))
                
                conn.commit()
                
                logging.info(f"AI call completed: {customer_name} - Outcome: {outcome}")
                
                # Wait between calls (30-120 seconds)
                wait_time = random.randint(30, 120)
                time.sleep(wait_time)
                
    except Exception as e:
        logging.error(f"Error in automated calling: {str(e)}")
    finally:
        ai_agent.is_running = False
        logging.info("Automated calling stopped")

@app.route('/api/admin/contacts', methods=['GET'])
@require_auth
@require_role('admin')
def get_all_contacts():
    """Get all contacts for admin"""
    try:
        with db_manager.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, name, phone_number, status, dnd_status, notes, assigned_agent_id
                FROM contacts
                ORDER BY id DESC
            ''')
            
            contacts = cursor.fetchall()
            
            result = []
            for contact in contacts:
                result.append({
                    'id': contact['id'],
                    'name': contact['name'],
                    'phone_number': contact['phone_number'],
                    'status': contact['status'],
                    'dnd_status': contact['dnd_status'],
                    'notes': contact['notes'],
                    'assigned_agent_id': contact['assigned_agent_id']
                })
            
            return jsonify({'success': True, 'contacts': result})
            
    except Exception as e:
        logging.error(f"Error getting contacts: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/ai-agent/test-conversation', methods=['POST'])
@require_auth
@require_role('admin')
def test_ai_conversation():
    """Test AI conversation system"""
    try:
        data = request.get_json()
        customer_name = data.get('customer_name', 'Test Customer')
        phone_number = data.get('phone_number', '1234567890')
        
        # Simulate AI conversation
        conversation = ai_agent.simulate_conversation(customer_name, phone_number)
        outcome, review = ai_agent.analyze_conversation(conversation)
        
        return jsonify({
            'success': True,
            'conversation': conversation,
            'outcome': outcome,
            'review': review
        })
        
    except Exception as e:
        logging.error(f"Error testing AI conversation: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/ai-agent/conversation-history', methods=['GET'])
@require_auth
@require_role('admin')
def get_ai_conversation_history():
    """Get AI conversation history"""
    try:
        with db_manager.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT 
                    c.id,
                    c.started_at,
                    c.ended_at,
                    c.duration,
                    c.outcome,
                    c.manual_notes,
                    c.ai_summary,
                    a.name as agent_name,
                    co.name as customer_name,
                    co.phone_number
                FROM calls c
                JOIN agents a ON c.agent_id = a.id
                JOIN contacts co ON c.contact_id = co.id
                WHERE c.ai_summary IS NOT NULL
                ORDER BY c.started_at DESC
                LIMIT 50
            ''')
            
            calls = cursor.fetchall()
            
            result = []
            for call in calls:
                result.append({
                    'id': call['id'],
                    'date_formatted': call['started_at'][:16].replace('T', ' '),
                    'agent_name': call['agent_name'],
                    'customer_name': call['customer_name'],
                    'phone_number': call['phone_number'],
                    'duration': call['duration'],
                    'duration_formatted': f"{call['duration']//60}m {call['duration']%60}s" if call['duration'] else "N/A",
                    'outcome': call['outcome'],
                    'ai_review': call['manual_notes'],
                    'conversation': call['ai_summary']
                })
            
            return jsonify({'success': True, 'calls': result})
            
    except Exception as e:
        logging.error(f"Error getting AI conversation history: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

# Hindi AI Voice System Endpoints
@app.route('/api/hindi-ai/test', methods=['GET'])
@require_auth
@require_role('admin')
def test_hindi_ai():
    """Test Hindi AI voice system"""
    if not HINDI_AI_AVAILABLE:
        return jsonify({'error': 'Hindi AI system not available'}), 503
    
    try:
        # Test TTS
        test_text = "नमस्ते! मैं सारा हूं ABC कंपनी से।"
        audio_data = hindi_ai_voice.text_to_hindi_speech(test_text)
        
        # Test AI response
        test_response = hindi_ai_voice.generate_hindi_ai_response("हां, बताइए", {})
        
        result = {
            'status': 'success',
            'tts_working': audio_data is not None,
            'ai_response': test_response,
            'script': hindi_ai_voice.get_script()
        }
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/hindi-ai/script', methods=['GET', 'POST'])
@require_auth
@require_role('admin')
def manage_hindi_script():
    """Manage Hindi conversation script"""
    if not HINDI_AI_AVAILABLE:
        return jsonify({'error': 'Hindi AI system not available'}), 503
    
    try:
        if request.method == 'GET':
            # Return current script
            script = hindi_ai_voice.get_script()
            return jsonify(script)
        
        elif request.method == 'POST':
            # Update script
            new_script = request.get_json()
            hindi_ai_voice.update_script(new_script)
            
            return jsonify({'status': 'success', 'message': 'Script updated'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/hindi-ai/call', methods=['POST'])
@require_auth
@require_role('admin')
def make_hindi_ai_call():
    """Make a Hindi AI call to customer"""
    if not HINDI_AI_AVAILABLE:
        return jsonify({'error': 'Hindi AI system not available'}), 503
    
    try:
        data = request.get_json()
        customer_phone = data.get('phone')
        customer_name = data.get('name', 'Customer')
        
        if not customer_phone:
            return jsonify({'error': 'Phone number required'}), 400
        
        # Make the call
        call_sid = hindi_ai_voice.make_hindi_ai_call(customer_phone, customer_name)
        
        if call_sid:
            return jsonify({
                'status': 'success',
                'call_sid': call_sid,
                'message': f'Hindi AI call initiated to {customer_phone}'
            })
        else:
            return jsonify({'error': 'Failed to initiate call'}), 500
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/hindi-ai/calls', methods=['GET'])
@require_auth
@require_role('admin')
def get_hindi_ai_calls():
    """Get all Hindi AI call history"""
    if not HINDI_AI_AVAILABLE:
        return jsonify({'error': 'Hindi AI system not available'}), 503
    
    try:
        # Get conversation states
        calls = []
        for call_sid, conversation in hindi_ai_voice.conversation_state.items():
            call_data = {
                'call_sid': call_sid,
                'start_time': conversation.get('start_time'),
                'step': conversation.get('step'),
                'responses_count': len(conversation.get('customer_responses', [])),
                'last_response': conversation.get('customer_responses', [''])[-1] if conversation.get('customer_responses') else '',
                'ai_responses': conversation.get('ai_responses', [])
            }
            calls.append(call_data)
        
        return jsonify(calls)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/hindi-ai/call/<call_sid>/summary', methods=['GET'])
@require_auth
@require_role('admin')
def get_hindi_ai_call_summary(call_sid):
    """Get detailed summary of a Hindi AI call"""
    if not HINDI_AI_AVAILABLE:
        return jsonify({'error': 'Hindi AI system not available'}), 503
    
    try:
        summary = hindi_ai_voice.generate_call_summary(call_sid)
        return jsonify(summary)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
