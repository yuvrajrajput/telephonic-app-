"""
Agent Dashboard for Telephonic App
Handles call queue, call management, and call logging
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import logging
import threading
import time
from datetime import datetime
from src.shared.database import DatabaseManager
from src.shared.telephony import TelephonyManager
from src.shared.ai_services import AIServices
from src.shared.config import config

class AgentDashboard:
    def __init__(self, parent, db_manager: DatabaseManager, user_data, logout_callback):
        self.parent = parent
        self.db_manager = db_manager
        self.user_data = user_data
        self.logout_callback = logout_callback
        
        # Initialize services
        self.telephony_manager = None
        self.ai_services = None
        self.current_call = None
        self.call_start_time = None
        
        self.initialize_services()
        self.create_widgets()
        self.load_call_queue()
        
    def initialize_services(self):
        """Initialize telephony and AI services"""
        try:
            # Initialize telephony manager
            if config.TWILIO_ACCOUNT_SID and config.TWILIO_AUTH_TOKEN and config.TWILIO_PHONE_NUMBER:
                self.telephony_manager = TelephonyManager(
                    config.TWILIO_ACCOUNT_SID,
                    config.TWILIO_AUTH_TOKEN,
                    config.TWILIO_PHONE_NUMBER
                )
                
            # Initialize AI services
            if config.OPENAI_API_KEY:
                self.ai_services = AIServices(config.OPENAI_API_KEY)
                
        except Exception as e:
            logging.error(f"Error initializing services: {str(e)}")
            
    def create_widgets(self):
        """Create agent dashboard widgets"""
        # Main container
        main_frame = ttk.Frame(self.parent, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.parent.columnconfigure(0, weight=1)
        self.parent.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        # Header
        self.create_header(main_frame)
        
        # Main content area
        self.create_content_area(main_frame)
        
    def create_header(self, parent):
        """Create header with user info and call status"""
        header_frame = ttk.Frame(parent)
        header_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        header_frame.columnconfigure(1, weight=1)
        
        # User info
        user_info = ttk.Label(header_frame, text=f"Welcome, {self.user_data['name']} (Agent)", style='Header.TLabel')
        user_info.grid(row=0, column=0, sticky=tk.W)
        
        # Call status
        self.call_status_var = tk.StringVar(value="Ready")
        call_status = ttk.Label(header_frame, textvariable=self.call_status_var, style='Header.TLabel')
        call_status.grid(row=0, column=1, sticky=tk.W, padx=(20, 0))
        
        # Logout button
        logout_button = ttk.Button(header_frame, text="Logout", command=self.logout_callback)
        logout_button.grid(row=0, column=2, sticky=tk.E)
        
    def create_content_area(self, parent):
        """Create main content area"""
        # Left panel - Call Queue
        left_frame = ttk.LabelFrame(parent, text="Call Queue", padding="10")
        left_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 5))
        left_frame.columnconfigure(0, weight=1)
        left_frame.rowconfigure(1, weight=1)
        
        # Queue controls
        queue_controls = ttk.Frame(left_frame)
        queue_controls.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        queue_controls.columnconfigure(1, weight=1)
        
        ttk.Label(queue_controls, text="Status Filter:").grid(row=0, column=0, sticky=tk.W)
        self.status_filter_var = tk.StringVar(value="all")
        status_combo = ttk.Combobox(queue_controls, textvariable=self.status_filter_var, 
                                   values=["all", "not_called", "in_progress", "completed", "follow_up"],
                                   state="readonly", width=15)
        status_combo.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 0))
        status_combo.bind('<<ComboboxSelected>>', lambda e: self.load_call_queue())
        
        refresh_button = ttk.Button(queue_controls, text="Refresh", command=self.load_call_queue)
        refresh_button.grid(row=0, column=2, padx=(10, 0))
        
        # Call queue treeview
        queue_columns = ('ID', 'Name', 'Phone', 'Status', 'Notes')
        self.queue_tree = ttk.Treeview(left_frame, columns=queue_columns, show='headings', height=15)
        
        for col in queue_columns:
            self.queue_tree.heading(col, text=col)
            self.queue_tree.column(col, width=100)
            
        # Queue scrollbars
        queue_v_scrollbar = ttk.Scrollbar(left_frame, orient=tk.VERTICAL, command=self.queue_tree.yview)
        queue_h_scrollbar = ttk.Scrollbar(left_frame, orient=tk.HORIZONTAL, command=self.queue_tree.xview)
        self.queue_tree.configure(yscrollcommand=queue_v_scrollbar.set, xscrollcommand=queue_h_scrollbar.set)
        
        self.queue_tree.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        queue_v_scrollbar.grid(row=1, column=1, sticky=(tk.N, tk.S))
        queue_h_scrollbar.grid(row=2, column=0, sticky=(tk.W, tk.E))
        
        # Bind selection event
        self.queue_tree.bind('<<TreeviewSelect>>', self.on_contact_select)
        
        # Right panel - Call Management
        right_frame = ttk.LabelFrame(parent, text="Call Management", padding="10")
        right_frame.grid(row=1, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(5, 0))
        right_frame.columnconfigure(0, weight=1)
        right_frame.rowconfigure(2, weight=1)
        
        # Contact info
        contact_frame = ttk.LabelFrame(right_frame, text="Contact Information", padding="5")
        contact_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        contact_frame.columnconfigure(1, weight=1)
        
        ttk.Label(contact_frame, text="Name:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.contact_name_var = tk.StringVar()
        ttk.Label(contact_frame, textvariable=self.contact_name_var).grid(row=0, column=1, sticky=tk.W, padx=(10, 0), pady=2)
        
        ttk.Label(contact_frame, text="Phone:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.contact_phone_var = tk.StringVar()
        ttk.Label(contact_frame, textvariable=self.contact_phone_var).grid(row=1, column=1, sticky=tk.W, padx=(10, 0), pady=2)
        
        ttk.Label(contact_frame, text="Notes:").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.contact_notes_var = tk.StringVar()
        ttk.Label(contact_frame, textvariable=self.contact_notes_var, wraplength=200).grid(row=2, column=1, sticky=tk.W, padx=(10, 0), pady=2)
        
        # Call controls
        call_controls = ttk.Frame(right_frame)
        call_controls.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        call_controls.columnconfigure(0, weight=1)
        call_controls.columnconfigure(1, weight=1)
        call_controls.columnconfigure(2, weight=1)
        
        self.call_button = ttk.Button(call_controls, text="Call", command=self.start_call, state='disabled')
        self.call_button.grid(row=0, column=0, padx=(0, 5), sticky=(tk.W, tk.E))
        
        self.end_call_button = ttk.Button(call_controls, text="End Call", command=self.end_call, state='disabled')
        self.end_call_button.grid(row=0, column=1, padx=5, sticky=(tk.W, tk.E))
        
        self.save_button = ttk.Button(call_controls, text="Save Notes", command=self.save_call_notes, state='disabled')
        self.save_button.grid(row=0, column=2, padx=(5, 0), sticky=(tk.W, tk.E))
        
        # Call notes and outcome
        notes_frame = ttk.LabelFrame(right_frame, text="Call Notes & Outcome", padding="5")
        notes_frame.grid(row=2, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        notes_frame.columnconfigure(0, weight=1)
        notes_frame.rowconfigure(1, weight=1)
        
        # Outcome selection
        outcome_frame = ttk.Frame(notes_frame)
        outcome_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        
        ttk.Label(outcome_frame, text="Outcome:").grid(row=0, column=0, sticky=tk.W)
        self.outcome_var = tk.StringVar(value="interested")
        outcome_combo = ttk.Combobox(outcome_frame, textvariable=self.outcome_var,
                                    values=["interested", "not_interested", "follow_up", "no_answer", "busy"],
                                    state="readonly", width=15)
        outcome_combo.grid(row=0, column=1, sticky=tk.W, padx=(10, 0))
        
        # Notes text area
        self.notes_text = scrolledtext.ScrolledText(notes_frame, height=8, width=40)
        self.notes_text.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Call history
        history_frame = ttk.LabelFrame(right_frame, text="Call History", padding="5")
        history_frame.grid(row=3, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        history_frame.columnconfigure(0, weight=1)
        history_frame.rowconfigure(0, weight=1)
        
        history_columns = ('Date', 'Duration', 'Outcome', 'Notes')
        self.history_tree = ttk.Treeview(history_frame, columns=history_columns, show='headings', height=6)
        
        for col in history_columns:
            self.history_tree.heading(col, text=col)
            self.history_tree.column(col, width=80)
            
        history_v_scrollbar = ttk.Scrollbar(history_frame, orient=tk.VERTICAL, command=self.history_tree.yview)
        self.history_tree.configure(yscrollcommand=history_v_scrollbar.set)
        
        self.history_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        history_v_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
    def load_call_queue(self):
        """Load call queue for the agent"""
        try:
            # Clear existing items
            for item in self.queue_tree.get_children():
                self.queue_tree.delete(item)
                
            # Get contacts for this agent
            status_filter = self.status_filter_var.get()
            contacts = self.db_manager.get_contacts_for_agent(
                self.user_data['id'], 
                status_filter if status_filter != 'all' else None
            )
            
            for contact in contacts:
                self.queue_tree.insert('', 'end', values=(
                    contact['id'],
                    contact['name'],
                    contact['phone_number'],
                    contact['status'],
                    contact['notes'][:50] + '...' if len(contact['notes']) > 50 else contact['notes']
                ))
                
        except Exception as e:
            logging.error(f"Error loading call queue: {str(e)}")
            
    def on_contact_select(self, event):
        """Handle contact selection"""
        selection = self.queue_tree.selection()
        if not selection:
            return
            
        item = self.queue_tree.item(selection[0])
        contact_id = item['values'][0]
        
        # Load contact details
        self.load_contact_details(contact_id)
        
    def load_contact_details(self, contact_id):
        """Load contact details and call history"""
        try:
            # Get contact details
            with self.db_manager.get_connection() as conn:
                conn.row_factory = self.db_manager.get_connection().row_factory
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM contacts WHERE id = ?', (contact_id,))
                contact = cursor.fetchone()
                
                if contact:
                    self.contact_name_var.set(contact['name'])
                    self.contact_phone_var.set(contact['phone_number'])
                    self.contact_notes_var.set(contact['notes'] or '')
                    
                    # Enable call button if not currently on a call
                    if not self.current_call:
                        self.call_button.config(state='normal')
                        
                    # Load call history
                    self.load_call_history(contact_id)
                    
        except Exception as e:
            logging.error(f"Error loading contact details: {str(e)}")
            
    def load_call_history(self, contact_id):
        """Load call history for the contact"""
        try:
            # Clear existing items
            for item in self.history_tree.get_children():
                self.history_tree.delete(item)
                
            # Get call history
            with self.db_manager.get_connection() as conn:
                conn.row_factory = self.db_manager.get_connection().row_factory
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT started_at, duration, outcome, manual_notes
                    FROM calls
                    WHERE contact_id = ?
                    ORDER BY started_at DESC
                    LIMIT 10
                ''', (contact_id,))
                
                for row in cursor.fetchall():
                    duration_str = f"{row['duration']}s" if row['duration'] else "N/A"
                    notes_str = (row['manual_notes'][:30] + '...') if row['manual_notes'] and len(row['manual_notes']) > 30 else (row['manual_notes'] or '')
                    
                    self.history_tree.insert('', 'end', values=(
                        row['started_at'][:16] if row['started_at'] else 'N/A',
                        duration_str,
                        row['outcome'] or 'N/A',
                        notes_str
                    ))
                    
        except Exception as e:
            logging.error(f"Error loading call history: {str(e)}")
            
    def start_call(self):
        """Start a call to the selected contact"""
        selection = self.queue_tree.selection()
        if not selection:
            messagebox.showerror("Error", "Please select a contact first")
            return
            
        if not self.telephony_manager:
            messagebox.showerror("Error", "Telephony service not configured")
            return
            
        item = self.queue_tree.item(selection[0])
        contact_id = item['values'][0]
        phone_number = item['values'][2]
        
        try:
            # Start the call
            call_info = self.telephony_manager.make_call(phone_number)
            
            if 'error' in call_info:
                messagebox.showerror("Error", f"Failed to start call: {call_info['error']}")
                return
                
            # Create call record in database
            call_id = self.db_manager.add_call(contact_id, self.user_data['id'], 'outbound')
            
            # Update contact status
            self.db_manager.update_contact_status(contact_id, 'in_progress')
            
            # Update UI
            self.current_call = {
                'call_id': call_id,
                'contact_id': contact_id,
                'call_sid': call_info['call_sid'],
                'start_time': datetime.now()
            }
            
            self.call_start_time = time.time()
            self.call_status_var.set("Call in progress...")
            self.call_button.config(state='disabled')
            self.end_call_button.config(state='normal')
            self.save_button.config(state='normal')
            
            # Start call monitoring
            self.monitor_call_status()
            
            logging.info(f"Call started: {call_info['call_sid']} to {phone_number}")
            
        except Exception as e:
            logging.error(f"Error starting call: {str(e)}")
            messagebox.showerror("Error", f"Failed to start call: {str(e)}")
            
    def end_call(self):
        """End the current call"""
        if not self.current_call:
            return
            
        try:
            # End the call via Twilio
            if self.telephony_manager:
                self.telephony_manager.end_call(self.current_call['call_sid'])
                
            # Calculate call duration
            duration = int(time.time() - self.call_start_time) if self.call_start_time else 0
            
            # Update call record
            self.db_manager.update_call(
                self.current_call['call_id'],
                status='completed',
                duration=duration,
                ended_at=datetime.now().isoformat()
            )
            
            # Update contact status based on outcome
            outcome = self.outcome_var.get()
            if outcome == 'follow_up':
                new_status = 'follow_up'
            elif outcome in ['interested', 'not_interested']:
                new_status = 'completed'
            else:
                new_status = 'completed'
                
            self.db_manager.update_contact_status(self.current_call['contact_id'], new_status)
            
            # Reset UI
            self.current_call = None
            self.call_start_time = None
            self.call_status_var.set("Call ended")
            self.call_button.config(state='normal')
            self.end_call_button.config(state='disabled')
            
            # Refresh queue
            self.load_call_queue()
            
            logging.info(f"Call ended: duration {duration}s")
            
        except Exception as e:
            logging.error(f"Error ending call: {str(e)}")
            messagebox.showerror("Error", f"Failed to end call: {str(e)}")
            
    def monitor_call_status(self):
        """Monitor call status in background"""
        if not self.current_call or not self.telephony_manager:
            return
            
        def monitor():
            try:
                status_info = self.telephony_manager.get_call_status(self.current_call['call_sid'])
                if status_info and status_info['status'] in ['completed', 'failed', 'busy', 'no-answer']:
                    # Call ended automatically
                    self.parent.after(0, self.end_call)
                    
            except Exception as e:
                logging.error(f"Error monitoring call: {str(e)}")
                
        # Check status every 5 seconds
        self.parent.after(5000, self.monitor_call_status)
        
    def save_call_notes(self):
        """Save call notes and outcome"""
        if not self.current_call:
            messagebox.showerror("Error", "No active call to save")
            return
            
        try:
            notes = self.notes_text.get(1.0, tk.END).strip()
            outcome = self.outcome_var.get()
            
            # Update call record
            self.db_manager.update_call(
                self.current_call['call_id'],
                outcome=outcome,
                manual_notes=notes
            )
            
            # If AI services are available, process the call
            if self.ai_services and notes:
                self.process_call_with_ai(notes)
                
            messagebox.showinfo("Success", "Call notes saved successfully")
            
            # Clear notes
            self.notes_text.delete(1.0, tk.END)
            
        except Exception as e:
            logging.error(f"Error saving call notes: {str(e)}")
            messagebox.showerror("Error", f"Failed to save notes: {str(e)}")
            
    def process_call_with_ai(self, notes):
        """Process call with AI for transcription and summary"""
        if not self.ai_services:
            return
            
        def ai_worker():
            try:
                # Generate AI summary
                summary = self.ai_services.generate_call_summary(notes)
                
                # Update call record with AI summary
                self.db_manager.update_call(
                    self.current_call['call_id'],
                    ai_summary=summary.get('summary', ''),
                    key_points=str(summary.get('key_points', [])),
                    outcome=summary.get('outcome', self.outcome_var.get())
                )
                
                logging.info("AI processing completed")
                
            except Exception as e:
                logging.error(f"Error in AI processing: {str(e)}")
                
        # Run AI processing in background
        thread = threading.Thread(target=ai_worker, daemon=True)
        thread.start()

