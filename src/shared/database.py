"""
Database management module for Telephonic App
Handles SQLite database operations for contacts, calls, agents, and reports
"""

import sqlite3
import logging
from datetime import datetime
from typing import List, Dict, Optional, Tuple
import os

class DatabaseManager:
    def __init__(self, db_path: str = "./data/telephonic_app.db"):
        self.db_path = db_path
        self.ensure_data_directory()
        self.init_database()
        
    def ensure_data_directory(self):
        """Ensure data directory exists"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
    def get_connection(self):
        """Get database connection"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
        
    def init_database(self):
        """Initialize database with required tables"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Agents table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS agents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    name TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'agent',
                    is_active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Contacts table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS contacts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    phone_number TEXT NOT NULL,
                    notes TEXT,
                    dnd_status TEXT DEFAULT 'unknown',
                    is_dnd BOOLEAN DEFAULT 0,
                    assigned_agent_id INTEGER,
                    status TEXT DEFAULT 'not_called',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (assigned_agent_id) REFERENCES agents (id)
                )
            ''')
            
            # Calls table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS calls (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    contact_id INTEGER NOT NULL,
                    agent_id INTEGER NOT NULL,
                    call_type TEXT NOT NULL, -- 'outbound' or 'inbound'
                    status TEXT NOT NULL, -- 'completed', 'no_answer', 'busy', 'failed'
                    duration INTEGER DEFAULT 0, -- in seconds
                    recording_path TEXT,
                    transcription TEXT,
                    ai_summary TEXT,
                    outcome TEXT, -- 'interested', 'not_interested', 'follow_up'
                    key_points TEXT,
                    manual_notes TEXT,
                    started_at TIMESTAMP,
                    ended_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (contact_id) REFERENCES contacts (id),
                    FOREIGN KEY (agent_id) REFERENCES agents (id)
                )
            ''')
            
            # Call logs for detailed tracking
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS call_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    call_id INTEGER NOT NULL,
                    event_type TEXT NOT NULL, -- 'started', 'answered', 'ended', 'transferred'
                    event_data TEXT, -- JSON data for additional info
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (call_id) REFERENCES calls (id)
                )
            ''')
            
            # DND check results
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS dnd_checks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    phone_number TEXT NOT NULL,
                    is_dnd BOOLEAN NOT NULL,
                    checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    api_response TEXT
                )
            ''')
            
            conn.commit()
            
    def add_agent(self, username: str, password_hash: str, name: str, role: str = 'agent') -> int:
        """Add a new agent"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO agents (username, password_hash, name, role)
                VALUES (?, ?, ?, ?)
            ''', (username, password_hash, name, role))
            return cursor.lastrowid
            
    def get_agent_by_username(self, username: str) -> Optional[Dict]:
        """Get agent by username"""
        with self.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM agents WHERE username = ?', (username,))
            row = cursor.fetchone()
            return dict(row) if row else None
            
    def get_user_by_username(self, username: str) -> Optional[Dict]:
        """Get user by username (alias for get_agent_by_username)"""
        return self.get_agent_by_username(username)
            
    def add_contacts_batch(self, contacts: List[Dict]) -> int:
        """Add multiple contacts from CSV/Excel upload"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            added_count = 0
            
            for contact in contacts:
                try:
                    cursor.execute('''
                        INSERT INTO contacts (name, phone_number, notes)
                        VALUES (?, ?, ?)
                    ''', (contact['name'], contact['phone_number'], contact.get('notes', '')))
                    added_count += 1
                except sqlite3.IntegrityError:
                    # Skip duplicate phone numbers
                    continue
                    
            conn.commit()
            return added_count
            
    def get_contacts_for_agent(self, agent_id: int, status: str = None) -> List[Dict]:
        """Get contacts assigned to an agent"""
        with self.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            query = '''
                SELECT * FROM contacts 
                WHERE assigned_agent_id = ? AND is_dnd = 0
            '''
            params = [agent_id]
            
            if status:
                query += ' AND status = ?'
                params.append(status)
                
            query += ' ORDER BY created_at ASC'
            
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
            
    def update_contact_status(self, contact_id: int, status: str):
        """Update contact call status"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE contacts 
                SET status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (status, contact_id))
            
    def update_dnd_status(self, phone_number: str, is_dnd: bool, api_response: str = None):
        """Update DND status for a phone number"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Update contacts table
            cursor.execute('''
                UPDATE contacts 
                SET dnd_status = ?, is_dnd = ?, updated_at = CURRENT_TIMESTAMP
                WHERE phone_number = ?
            ''', ('dnd' if is_dnd else 'non_dnd', is_dnd, phone_number))
            
            # Log DND check
            cursor.execute('''
                INSERT INTO dnd_checks (phone_number, is_dnd, api_response)
                VALUES (?, ?, ?)
            ''', (phone_number, is_dnd, api_response))
            
    def add_call(self, contact_id: int, agent_id: int, call_type: str) -> int:
        """Add a new call record"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO calls (contact_id, agent_id, call_type, status, started_at)
                VALUES (?, ?, ?, 'in_progress', CURRENT_TIMESTAMP)
            ''', (contact_id, agent_id, call_type))
            return cursor.lastrowid
            
    def update_call(self, call_id: int, **kwargs):
        """Update call record with provided fields"""
        if not kwargs:
            return
            
        set_clause = ', '.join([f"{key} = ?" for key in kwargs.keys()])
        values = list(kwargs.values()) + [call_id]
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f'''
                UPDATE calls 
                SET {set_clause}
                WHERE id = ?
            ''', values)
            
    def get_agent_stats(self, agent_id: int, date_from: str = None, date_to: str = None) -> Dict:
        """Get statistics for an agent"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Base query
            query = '''
                SELECT 
                    COUNT(*) as total_calls,
                    SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed_calls,
                    SUM(CASE WHEN outcome = 'interested' THEN 1 ELSE 0 END) as interested_calls,
                    SUM(CASE WHEN outcome = 'not_interested' THEN 1 ELSE 0 END) as not_interested_calls,
                    SUM(CASE WHEN outcome = 'follow_up' THEN 1 ELSE 0 END) as follow_up_calls,
                    SUM(duration) as total_duration
                FROM calls 
                WHERE agent_id = ?
            '''
            params = [agent_id]
            
            if date_from:
                query += ' AND DATE(started_at) >= ?'
                params.append(date_from)
                
            if date_to:
                query += ' AND DATE(started_at) <= ?'
                params.append(date_to)
                
            cursor.execute(query, params)
            result = cursor.fetchone()
            
            return {
                'total_calls': result[0] or 0,
                'completed_calls': result[1] or 0,
                'interested_calls': result[2] or 0,
                'not_interested_calls': result[3] or 0,
                'follow_up_calls': result[4] or 0,
                'total_duration': result[5] or 0
            }
            
    def get_manager_dashboard_data(self) -> Dict:
        """Get data for manager dashboard"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Total contacts and DND stats
            cursor.execute('''
                SELECT 
                    COUNT(*) as total_contacts,
                    SUM(CASE WHEN is_dnd = 1 THEN 1 ELSE 0 END) as dnd_contacts,
                    SUM(CASE WHEN is_dnd = 0 THEN 1 ELSE 0 END) as non_dnd_contacts
                FROM contacts
            ''')
            contact_stats = cursor.fetchone()
            
            # Call statistics
            cursor.execute('''
                SELECT 
                    COUNT(*) as total_calls,
                    SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed_calls,
                    SUM(CASE WHEN outcome = 'interested' THEN 1 ELSE 0 END) as interested_calls,
                    SUM(duration) as total_duration
                FROM calls
                WHERE DATE(started_at) = DATE('now')
            ''')
            call_stats = cursor.fetchone()
            
            # Agent performance
            cursor.execute('''
                SELECT 
                    a.name,
                    COUNT(c.id) as calls_today,
                    SUM(CASE WHEN c.status = 'completed' THEN 1 ELSE 0 END) as completed_calls
                FROM agents a
                LEFT JOIN calls c ON a.id = c.agent_id AND DATE(c.started_at) = DATE('now')
                WHERE a.is_active = 1
                GROUP BY a.id, a.name
            ''')
            agent_stats = cursor.fetchall()
            
            return {
                'contact_stats': {
                    'total': contact_stats[0] or 0,
                    'dnd': contact_stats[1] or 0,
                    'non_dnd': contact_stats[2] or 0
                },
                'call_stats': {
                    'total': call_stats[0] or 0,
                    'completed': call_stats[1] or 0,
                    'interested': call_stats[2] or 0,
                    'total_duration': call_stats[3] or 0
                },
                'agent_stats': [
                    {'name': row[0], 'calls_today': row[1] or 0, 'completed_calls': row[2] or 0}
                    for row in agent_stats
                ]
            }
