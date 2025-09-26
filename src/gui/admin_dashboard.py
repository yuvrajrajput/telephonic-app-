"""
Admin Dashboard for Telephonic App
Handles contact upload, DND checking, and agent management
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import pandas as pd
import logging
import threading
from pathlib import Path
from src.shared.database import DatabaseManager
from src.shared.dnd_checker import DNDChecker
from src.shared.config import config

class AdminDashboard:
    def __init__(self, parent, db_manager: DatabaseManager, user_data, logout_callback):
        self.parent = parent
        self.db_manager = db_manager
        self.user_data = user_data
        self.logout_callback = logout_callback
        self.dnd_checker = DNDChecker(config.DND_API_KEY, config.DND_API_URL)
        
        self.create_widgets()
        
    def create_widgets(self):
        """Create admin dashboard widgets"""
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
        """Create header with user info and logout"""
        header_frame = ttk.Frame(parent)
        header_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        header_frame.columnconfigure(1, weight=1)
        
        # User info
        role_title = "Admin" if self.user_data['role'] == 'admin' else "Manager"
        user_info = ttk.Label(header_frame, text=f"Welcome, {self.user_data['name']} ({role_title})", style='Header.TLabel')
        user_info.grid(row=0, column=0, sticky=tk.W)
        
        # Logout button
        logout_button = ttk.Button(header_frame, text="Logout", command=self.logout_callback)
        logout_button.grid(row=0, column=2, sticky=tk.E)
        
    def create_content_area(self, parent):
        """Create main content area with tabs"""
        # Create notebook for tabs
        self.notebook = ttk.Notebook(parent)
        self.notebook.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Contact Management Tab
        self.create_contact_tab()
        
        # DND Check Tab
        self.create_dnd_tab()
        
        # Agent Management Tab
        self.create_agent_tab()
        
        # System Status Tab
        self.create_status_tab()
        
    def create_contact_tab(self):
        """Create contact management tab"""
        contact_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(contact_frame, text="Contact Management")
        
        # Upload section
        upload_frame = ttk.LabelFrame(contact_frame, text="Upload Contacts", padding="10")
        upload_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        upload_frame.columnconfigure(1, weight=1)
        
        ttk.Label(upload_frame, text="Select File:").grid(row=0, column=0, sticky=tk.W, pady=5)
        
        self.file_path_var = tk.StringVar()
        file_entry = ttk.Entry(upload_frame, textvariable=self.file_path_var, state='readonly')
        file_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 5), pady=5)
        
        browse_button = ttk.Button(upload_frame, text="Browse", command=self.browse_file)
        browse_button.grid(row=0, column=2, pady=5)
        
        upload_button = ttk.Button(upload_frame, text="Upload Contacts", command=self.upload_contacts)
        upload_button.grid(row=1, column=0, columnspan=3, pady=10)
        
        # Progress bar
        self.upload_progress = ttk.Progressbar(upload_frame, mode='indeterminate')
        self.upload_progress.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        
        # Contact list section
        list_frame = ttk.LabelFrame(contact_frame, text="Contact List", padding="10")
        list_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)
        contact_frame.columnconfigure(0, weight=1)
        contact_frame.rowconfigure(1, weight=1)
        
        # Treeview for contacts
        columns = ('ID', 'Name', 'Phone', 'DND Status', 'Status', 'Notes')
        self.contact_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=15)
        
        for col in columns:
            self.contact_tree.heading(col, text=col)
            self.contact_tree.column(col, width=100)
            
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.contact_tree.yview)
        h_scrollbar = ttk.Scrollbar(list_frame, orient=tk.HORIZONTAL, command=self.contact_tree.xview)
        self.contact_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        self.contact_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        v_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        h_scrollbar.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        # Load existing contacts
        self.load_contacts()
        
    def create_dnd_tab(self):
        """Create DND check tab"""
        dnd_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(dnd_frame, text="DND Check")
        
        # DND check section
        check_frame = ttk.LabelFrame(dnd_frame, text="DND Status Check", padding="10")
        check_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        check_frame.columnconfigure(1, weight=1)
        
        ttk.Label(check_frame, text="Check Status:").grid(row=0, column=0, sticky=tk.W, pady=5)
        
        self.dnd_status_var = tk.StringVar(value="Ready to check")
        status_label = ttk.Label(check_frame, textvariable=self.dnd_status_var)
        status_label.grid(row=0, column=1, sticky=tk.W, padx=(10, 0), pady=5)
        
        check_button = ttk.Button(check_frame, text="Check All Non-DND Numbers", command=self.check_dnd_status)
        check_button.grid(row=1, column=0, columnspan=2, pady=10)
        
        # Progress bar
        self.dnd_progress = ttk.Progressbar(check_frame, mode='determinate')
        self.dnd_progress.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        # DND results section
        results_frame = ttk.LabelFrame(dnd_frame, text="DND Check Results", padding="10")
        results_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        results_frame.columnconfigure(0, weight=1)
        results_frame.rowconfigure(0, weight=1)
        dnd_frame.columnconfigure(0, weight=1)
        dnd_frame.rowconfigure(1, weight=1)
        
        # Treeview for DND results
        dnd_columns = ('Phone Number', 'DND Status', 'Checked At')
        self.dnd_tree = ttk.Treeview(results_frame, columns=dnd_columns, show='headings', height=15)
        
        for col in dnd_columns:
            self.dnd_tree.heading(col, text=col)
            self.dnd_tree.column(col, width=150)
            
        # Scrollbars
        dnd_v_scrollbar = ttk.Scrollbar(results_frame, orient=tk.VERTICAL, command=self.dnd_tree.yview)
        dnd_h_scrollbar = ttk.Scrollbar(results_frame, orient=tk.HORIZONTAL, command=self.dnd_tree.xview)
        self.dnd_tree.configure(yscrollcommand=dnd_v_scrollbar.set, xscrollcommand=dnd_h_scrollbar.set)
        
        self.dnd_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        dnd_v_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        dnd_h_scrollbar.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
    def create_agent_tab(self):
        """Create agent management tab"""
        agent_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(agent_frame, text="Agent Management")
        
        # Add agent section
        add_frame = ttk.LabelFrame(agent_frame, text="Add New Agent", padding="10")
        add_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        add_frame.columnconfigure(1, weight=1)
        
        ttk.Label(add_frame, text="Username:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.new_username_var = tk.StringVar()
        ttk.Entry(add_frame, textvariable=self.new_username_var).grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 0), pady=5)
        
        ttk.Label(add_frame, text="Name:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.new_name_var = tk.StringVar()
        ttk.Entry(add_frame, textvariable=self.new_name_var).grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(10, 0), pady=5)
        
        ttk.Label(add_frame, text="Password:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.new_password_var = tk.StringVar()
        ttk.Entry(add_frame, textvariable=self.new_password_var, show="*").grid(row=2, column=1, sticky=(tk.W, tk.E), padx=(10, 0), pady=5)
        
        ttk.Label(add_frame, text="Role:").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.new_role_var = tk.StringVar(value="agent")
        role_combo = ttk.Combobox(add_frame, textvariable=self.new_role_var, values=["agent", "manager"], state="readonly")
        role_combo.grid(row=3, column=1, sticky=(tk.W, tk.E), padx=(10, 0), pady=5)
        
        add_agent_button = ttk.Button(add_frame, text="Add Agent", command=self.add_agent)
        add_agent_button.grid(row=4, column=0, columnspan=2, pady=10)
        
        # Agent list section
        list_frame = ttk.LabelFrame(agent_frame, text="Agent List", padding="10")
        list_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)
        agent_frame.columnconfigure(0, weight=1)
        agent_frame.rowconfigure(1, weight=1)
        
        # Treeview for agents
        agent_columns = ('ID', 'Username', 'Name', 'Role', 'Status', 'Created')
        self.agent_tree = ttk.Treeview(list_frame, columns=agent_columns, show='headings', height=10)
        
        for col in agent_columns:
            self.agent_tree.heading(col, text=col)
            self.agent_tree.column(col, width=100)
            
        # Scrollbars
        agent_v_scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.agent_tree.yview)
        agent_h_scrollbar = ttk.Scrollbar(list_frame, orient=tk.HORIZONTAL, command=self.agent_tree.xview)
        self.agent_tree.configure(yscrollcommand=agent_v_scrollbar.set, xscrollcommand=agent_h_scrollbar.set)
        
        self.agent_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        agent_v_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        agent_h_scrollbar.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        # Load existing agents
        self.load_agents()
        
    def create_status_tab(self):
        """Create system status tab"""
        status_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(status_frame, text="System Status")
        
        # Configuration status
        config_frame = ttk.LabelFrame(status_frame, text="Configuration Status", padding="10")
        config_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.config_text = tk.Text(config_frame, height=10, width=60)
        self.config_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        config_scrollbar = ttk.Scrollbar(config_frame, orient=tk.VERTICAL, command=self.config_text.yview)
        config_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.config_text.configure(yscrollcommand=config_scrollbar.set)
        
        # Load configuration status
        self.load_config_status()
        
    def browse_file(self):
        """Browse for contact file"""
        file_path = filedialog.askopenfilename(
            title="Select Contact File",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("CSV files", "*.csv"), ("All files", "*.*")]
        )
        
        if file_path:
            self.file_path_var.set(file_path)
            
    def upload_contacts(self):
        """Upload contacts from file"""
        file_path = self.file_path_var.get()
        
        if not file_path:
            messagebox.showerror("Error", "Please select a file first")
            return
            
        try:
            self.upload_progress.start()
            
            # Read file based on extension
            if file_path.endswith(('.xlsx', '.xls')):
                df = pd.read_excel(file_path)
            elif file_path.endswith('.csv'):
                df = pd.read_csv(file_path)
            else:
                messagebox.showerror("Error", "Unsupported file format")
                return
                
            # Validate required columns
            required_columns = ['name', 'phone_number']
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                messagebox.showerror("Error", f"Missing required columns: {', '.join(missing_columns)}")
                return
                
            # Convert to list of dictionaries
            contacts = []
            for _, row in df.iterrows():
                contact = {
                    'name': str(row['name']).strip(),
                    'phone_number': str(row['phone_number']).strip(),
                    'notes': str(row.get('notes', '')).strip()
                }
                contacts.append(contact)
                
            # Add to database
            added_count = self.db_manager.add_contacts_batch(contacts)
            
            self.upload_progress.stop()
            messagebox.showinfo("Success", f"Successfully uploaded {added_count} contacts")
            
            # Refresh contact list
            self.load_contacts()
            
        except Exception as e:
            self.upload_progress.stop()
            logging.error(f"Upload error: {str(e)}")
            messagebox.showerror("Error", f"Upload failed: {str(e)}")
            
    def load_contacts(self):
        """Load contacts into the treeview"""
        try:
            # Clear existing items
            for item in self.contact_tree.get_children():
                self.contact_tree.delete(item)
                
            # Get all contacts
            with self.db_manager.get_connection() as conn:
                conn.row_factory = self.db_manager.get_connection().row_factory
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT id, name, phone_number, dnd_status, status, notes
                    FROM contacts
                    ORDER BY created_at DESC
                ''')
                
                for row in cursor.fetchall():
                    self.contact_tree.insert('', 'end', values=(
                        row[0], row[1], row[2], row[3], row[4], row[5]
                    ))
                    
        except Exception as e:
            logging.error(f"Error loading contacts: {str(e)}")
            
    def check_dnd_status(self):
        """Check DND status for all contacts"""
        try:
            # Get all phone numbers that haven't been checked
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT DISTINCT phone_number 
                    FROM contacts 
                    WHERE dnd_status = 'unknown' OR dnd_status IS NULL
                ''')
                
                phone_numbers = [row[0] for row in cursor.fetchall()]
                
            if not phone_numbers:
                messagebox.showinfo("Info", "All contacts have been checked for DND status")
                return
                
            # Start DND check in separate thread
            self.dnd_status_var.set(f"Checking {len(phone_numbers)} numbers...")
            self.dnd_progress['maximum'] = len(phone_numbers)
            self.dnd_progress['value'] = 0
            
            thread = threading.Thread(target=self._check_dnd_worker, args=(phone_numbers,))
            thread.daemon = True
            thread.start()
            
        except Exception as e:
            logging.error(f"Error starting DND check: {str(e)}")
            messagebox.showerror("Error", f"DND check failed: {str(e)}")
            
    def _check_dnd_worker(self, phone_numbers):
        """Worker thread for DND checking"""
        try:
            def progress_callback(current, total, phone_number, result):
                self.parent.after(0, lambda: self._update_dnd_progress(current, total, phone_number, result))
                
            results = self.dnd_checker.check_batch_numbers(phone_numbers, progress_callback)
            
            # Update database with results
            for phone_number, result in results.items():
                self.db_manager.update_dnd_status(
                    phone_number, 
                    result['is_dnd'], 
                    str(result.get('api_response', ''))
                )
                
            self.parent.after(0, lambda: self._dnd_check_complete(len(phone_numbers)))
            
        except Exception as e:
            logging.error(f"DND check worker error: {str(e)}")
            self.parent.after(0, lambda: messagebox.showerror("Error", f"DND check failed: {str(e)}"))
            
    def _update_dnd_progress(self, current, total, phone_number, result):
        """Update DND check progress"""
        self.dnd_progress['value'] = current
        self.dnd_status_var.set(f"Checking {current}/{total}: {phone_number}")
        
    def _dnd_check_complete(self, total_checked):
        """Handle DND check completion"""
        self.dnd_progress['value'] = self.dnd_progress['maximum']
        self.dnd_status_var.set(f"DND check complete! Checked {total_checked} numbers")
        messagebox.showinfo("Success", f"DND check completed for {total_checked} numbers")
        
    def add_agent(self):
        """Add new agent"""
        username = self.new_username_var.get().strip()
        name = self.new_name_var.get().strip()
        password = self.new_password_var.get()
        role = self.new_role_var.get()
        
        if not all([username, name, password]):
            messagebox.showerror("Error", "Please fill in all fields")
            return
            
        try:
            import bcrypt
            password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
            
            agent_id = self.db_manager.add_agent(username, password_hash.decode('utf-8'), name, role)
            
            messagebox.showinfo("Success", f"Agent added successfully (ID: {agent_id})")
            
            # Clear form
            self.new_username_var.set("")
            self.new_name_var.set("")
            self.new_password_var.set("")
            self.new_role_var.set("agent")
            
            # Refresh agent list
            self.load_agents()
            
        except Exception as e:
            logging.error(f"Error adding agent: {str(e)}")
            messagebox.showerror("Error", f"Failed to add agent: {str(e)}")
            
    def load_agents(self):
        """Load agents into the treeview"""
        try:
            # Clear existing items
            for item in self.agent_tree.get_children():
                self.agent_tree.delete(item)
                
            # Get all agents
            with self.db_manager.get_connection() as conn:
                conn.row_factory = self.db_manager.get_connection().row_factory
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT id, username, name, role, 
                           CASE WHEN is_active = 1 THEN 'Active' ELSE 'Inactive' END as status,
                           created_at
                    FROM agents
                    ORDER BY created_at DESC
                ''')
                
                for row in cursor.fetchall():
                    self.agent_tree.insert('', 'end', values=(
                        row[0], row[1], row[2], row[3], row[4], row[5]
                    ))
                    
        except Exception as e:
            logging.error(f"Error loading agents: {str(e)}")
            
    def load_config_status(self):
        """Load configuration status"""
        try:
            from src.shared.config import config
            
            status_text = "Configuration Status:\n\n"
            
            # Check each configuration item
            validation = config.validate_config()
            
            status_text += f"Twilio Configuration: {'✓' if validation['twilio_configured'] else '✗'}\n"
            status_text += f"OpenAI Configuration: {'✓' if validation['openai_configured'] else '✗'}\n"
            status_text += f"DND API Configuration: {'✓' if validation['dnd_api_configured'] else '✗'}\n"
            status_text += f"Database Path: {'✓' if validation['database_path_set'] else '✗'}\n\n"
            
            # Show missing configuration
            missing = config.get_missing_config()
            if missing:
                status_text += "Missing Configuration:\n"
                for item in missing:
                    status_text += f"- {item}\n"
                status_text += "\n"
                
            # Show current settings
            settings = config.to_dict()
            status_text += "Current Settings:\n"
            for key, value in settings.items():
                status_text += f"{key}: {value}\n"
                
            self.config_text.delete(1.0, tk.END)
            self.config_text.insert(1.0, status_text)
            
        except Exception as e:
            logging.error(f"Error loading config status: {str(e)}")
            self.config_text.delete(1.0, tk.END)
            self.config_text.insert(1.0, f"Error loading configuration: {str(e)}")
