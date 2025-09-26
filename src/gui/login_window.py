"""
Login window for Telephonic App
Handles user authentication
"""

import tkinter as tk
from tkinter import ttk, messagebox
import logging
import bcrypt
from src.shared.database import DatabaseManager

class LoginWindow:
    def __init__(self, parent, on_success_callback):
        self.parent = parent
        self.on_success_callback = on_success_callback
        self.db_manager = DatabaseManager()
        
        self.create_widgets()
        
    def create_widgets(self):
        """Create login window widgets"""
        # Main frame
        main_frame = ttk.Frame(self.parent, padding="50")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.parent.columnconfigure(0, weight=1)
        self.parent.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="Telephonic App", style='Title.TLabel')
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 30))
        
        # Username
        ttk.Label(main_frame, text="Username:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.username_var = tk.StringVar()
        self.username_entry = ttk.Entry(main_frame, textvariable=self.username_var, width=30)
        self.username_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=5, padx=(10, 0))
        
        # Password
        ttk.Label(main_frame, text="Password:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.password_var = tk.StringVar()
        self.password_entry = ttk.Entry(main_frame, textvariable=self.password_var, show="*", width=30)
        self.password_entry.grid(row=2, column=1, sticky=(tk.W, tk.E), pady=5, padx=(10, 0))
        
        # Login button
        login_button = ttk.Button(main_frame, text="Login", command=self.login)
        login_button.grid(row=3, column=0, columnspan=2, pady=20)
        
        # Bind Enter key to login
        self.parent.bind('<Return>', lambda e: self.login())
        
        # Focus on username entry
        self.username_entry.focus()
        
        # Default credentials info
        info_frame = ttk.Frame(main_frame)
        info_frame.grid(row=4, column=0, columnspan=2, pady=20)
        
        ttk.Label(info_frame, text="Default Admin Credentials:", font=('Arial', 9, 'bold')).pack()
        ttk.Label(info_frame, text="Username: admin", font=('Arial', 9)).pack()
        ttk.Label(info_frame, text="Password: admin123", font=('Arial', 9)).pack()
        
    def login(self):
        """Handle login attempt"""
        username = self.username_var.get().strip()
        password = self.password_var.get()
        
        if not username or not password:
            messagebox.showerror("Error", "Please enter both username and password")
            return
            
        try:
            # Get user from database
            user = self.db_manager.get_agent_by_username(username)
            
            if not user:
                messagebox.showerror("Error", "Invalid username or password")
                return
                
            if not user['is_active']:
                messagebox.showerror("Error", "Account is deactivated")
                return
                
            # Verify password
            if not self.verify_password(password, user['password_hash']):
                messagebox.showerror("Error", "Invalid username or password")
                return
                
            # Login successful
            user_data = {
                'id': user['id'],
                'username': user['username'],
                'name': user['name'],
                'role': user['role']
            }
            
            self.on_success_callback(user_data)
            
        except Exception as e:
            logging.error(f"Login error: {str(e)}")
            messagebox.showerror("Error", f"Login failed: {str(e)}")
            
    def verify_password(self, password: str, password_hash: str) -> bool:
        """Verify password against hash"""
        try:
            return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
        except Exception as e:
            logging.error(f"Password verification error: {str(e)}")
            return False

