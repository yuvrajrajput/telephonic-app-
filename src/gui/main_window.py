"""
Main window for Telephonic App
Handles login and navigation between different modules
"""

import tkinter as tk
from tkinter import ttk, messagebox
import logging
import bcrypt
from src.shared.database import DatabaseManager
from src.gui.login_window import LoginWindow
from src.gui.admin_dashboard import AdminDashboard
from src.gui.agent_dashboard import AgentDashboard
from src.gui.manager_dashboard import ManagerDashboard

class MainWindow:
    def __init__(self, root, db_manager: DatabaseManager):
        self.root = root
        self.db_manager = db_manager
        self.current_user = None
        self.current_window = None
        
        self.setup_window()
        self.show_login()
        
    def setup_window(self):
        """Setup main window properties"""
        self.root.title("Telephonic App")
        self.root.geometry("1200x800")
        self.root.minsize(800, 600)
        
        # Center the window
        self.center_window()
        
        # Configure style
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure colors
        style.configure('Title.TLabel', font=('Arial', 16, 'bold'))
        style.configure('Header.TLabel', font=('Arial', 12, 'bold'))
        style.configure('Success.TLabel', foreground='green')
        style.configure('Error.TLabel', foreground='red')
        
    def center_window(self):
        """Center the window on screen"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
        
    def show_login(self):
        """Show login window"""
        self.clear_window()
        self.current_window = LoginWindow(self.root, self.on_login_success)
        
    def on_login_success(self, user_data):
        """Handle successful login"""
        self.current_user = user_data
        logging.info(f"User logged in: {user_data['username']} ({user_data['role']})")
        
        # Navigate based on user role
        if user_data['role'] in ['admin', 'manager']:
            self.show_admin_dashboard()
        else:  # agent
            self.show_agent_dashboard()
            
    def show_admin_dashboard(self):
        """Show admin dashboard"""
        self.clear_window()
        self.current_window = AdminDashboard(self.root, self.db_manager, self.current_user, self.on_logout)
        
    def show_agent_dashboard(self):
        """Show agent dashboard"""
        self.clear_window()
        self.current_window = AgentDashboard(self.root, self.db_manager, self.current_user, self.on_logout)
        
    def show_manager_dashboard(self):
        """Show manager dashboard (now redirects to admin dashboard)"""
        self.show_admin_dashboard()
        
    def on_logout(self):
        """Handle logout"""
        self.current_user = None
        self.current_window = None
        logging.info("User logged out")
        self.show_login()
        
    def clear_window(self):
        """Clear all widgets from the window"""
        for widget in self.root.winfo_children():
            widget.destroy()
            
    def verify_password(self, password: str, password_hash: str) -> bool:
        """Verify password against hash"""
        try:
            return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
        except Exception as e:
            logging.error(f"Password verification error: {str(e)}")
            return False
