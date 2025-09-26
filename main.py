"""
Main entry point for Telephonic App
Desktop application for managing telephonic operations
"""

import sys
import os
import logging
from pathlib import Path

# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.shared.config import config
from src.shared.database import DatabaseManager
from src.gui.main_window import MainWindow
import tkinter as tk
from tkinter import messagebox

def setup_logging():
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

def check_configuration():
    """Check if required configuration is present"""
    missing_config = config.get_missing_config()
    
    if missing_config:
        error_msg = f"Missing required configuration:\n{', '.join(missing_config)}\n\n"
        error_msg += "Please create a .env file with the required configuration.\n"
        error_msg += "See config.env.example for reference."
        
        messagebox.showerror("Configuration Error", error_msg)
        return False
        
    return True

def main():
    """Main application entry point"""
    try:
        # Setup logging
        setup_logging()
        logging.info("Starting Telephonic App")
        
        # Check configuration
        if not check_configuration():
            sys.exit(1)
            
        # Initialize database
        db_manager = DatabaseManager(config.DATABASE_PATH)
        logging.info("Database initialized")
        
        # Create default admin user if none exists
        admin_user = db_manager.get_agent_by_username('admin')
        if not admin_user:
            import bcrypt
            password_hash = bcrypt.hashpw('admin123'.encode('utf-8'), bcrypt.gensalt())
            db_manager.add_agent('admin', password_hash.decode('utf-8'), 'Administrator', 'admin')
            logging.info("Default admin user created (username: admin, password: admin123)")
        
        # Create and run the main application
        root = tk.Tk()
        app = MainWindow(root, db_manager)
        
        logging.info("Application started successfully")
        root.mainloop()
        
    except Exception as e:
        logging.error(f"Failed to start application: {str(e)}")
        messagebox.showerror("Startup Error", f"Failed to start application:\n{str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()

