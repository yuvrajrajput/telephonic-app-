"""
Manager Dashboard for Telephonic App
Handles metrics, reports, and team management
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import logging
import threading
from datetime import datetime, timedelta
import csv
from src.shared.database import DatabaseManager
from src.shared.config import config

class ManagerDashboard:
    def __init__(self, parent, db_manager: DatabaseManager, user_data, logout_callback):
        self.parent = parent
        self.db_manager = db_manager
        self.user_data = user_data
        self.logout_callback = logout_callback
        
        self.create_widgets()
        self.load_dashboard_data()
        
    def create_widgets(self):
        """Create manager dashboard widgets"""
        # Main container
        main_frame = ttk.Frame(self.parent, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.parent.columnconfigure(0, weight=1)
        self.parent.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        # Header
        self.create_header(main_frame)
        
        # Main content area
        self.create_content_area(main_frame)
        
    def create_header(self, parent):
        """Create header with user info and controls"""
        header_frame = ttk.Frame(parent)
        header_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        header_frame.columnconfigure(1, weight=1)
        
        # User info
        user_info = ttk.Label(header_frame, text=f"Welcome, {self.user_data['name']} (Manager)", style='Header.TLabel')
        user_info.grid(row=0, column=0, sticky=tk.W)
        
        # Date range selection
        date_frame = ttk.Frame(header_frame)
        date_frame.grid(row=0, column=1, sticky=tk.E)
        
        ttk.Label(date_frame, text="Date Range:").grid(row=0, column=0, padx=(0, 5))
        
        self.date_range_var = tk.StringVar(value="today")
        date_combo = ttk.Combobox(date_frame, textvariable=self.date_range_var,
                                 values=["today", "yesterday", "last_7_days", "last_30_days", "this_month"],
                                 state="readonly", width=15)
        date_combo.grid(row=0, column=1, padx=(0, 10))
        date_combo.bind('<<ComboboxSelected>>', lambda e: self.load_dashboard_data())
        
        refresh_button = ttk.Button(date_frame, text="Refresh", command=self.load_dashboard_data)
        refresh_button.grid(row=0, column=2, padx=(0, 10))
        
        # Logout button
        logout_button = ttk.Button(header_frame, text="Logout", command=self.logout_callback)
        logout_button.grid(row=0, column=2, sticky=tk.E)
        
    def create_content_area(self, parent):
        """Create main content area with tabs"""
        # Create notebook for tabs
        self.notebook = ttk.Notebook(parent)
        self.notebook.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Overview Tab
        self.create_overview_tab()
        
        # Agent Performance Tab
        self.create_agent_performance_tab()
        
        # Reports Tab
        self.create_reports_tab()
        
        # Contact Management Tab
        self.create_contact_management_tab()
        
    def create_overview_tab(self):
        """Create overview tab with key metrics"""
        overview_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(overview_frame, text="Overview")
        
        # Key metrics frame
        metrics_frame = ttk.LabelFrame(overview_frame, text="Key Metrics", padding="10")
        metrics_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        metrics_frame.columnconfigure(0, weight=1)
        metrics_frame.columnconfigure(1, weight=1)
        metrics_frame.columnconfigure(2, weight=1)
        metrics_frame.columnconfigure(3, weight=1)
        
        # Metric labels
        self.total_calls_label = ttk.Label(metrics_frame, text="Total Calls\n0", style='Header.TLabel')
        self.total_calls_label.grid(row=0, column=0, padx=10, pady=5)
        
        self.completed_calls_label = ttk.Label(metrics_frame, text="Completed Calls\n0", style='Header.TLabel')
        self.completed_calls_label.grid(row=0, column=1, padx=10, pady=5)
        
        self.interested_calls_label = ttk.Label(metrics_frame, text="Interested\n0", style='Header.TLabel')
        self.interested_calls_label.grid(row=0, column=2, padx=10, pady=5)
        
        self.total_duration_label = ttk.Label(metrics_frame, text="Total Duration\n0 min", style='Header.TLabel')
        self.total_duration_label.grid(row=0, column=3, padx=10, pady=5)
        
        # Contact statistics frame
        contact_frame = ttk.LabelFrame(overview_frame, text="Contact Statistics", padding="10")
        contact_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        contact_frame.columnconfigure(0, weight=1)
        contact_frame.columnconfigure(1, weight=1)
        contact_frame.columnconfigure(2, weight=1)
        
        self.total_contacts_label = ttk.Label(contact_frame, text="Total Contacts\n0", style='Header.TLabel')
        self.total_contacts_label.grid(row=0, column=0, padx=10, pady=5)
        
        self.dnd_contacts_label = ttk.Label(contact_frame, text="DND Contacts\n0", style='Header.TLabel')
        self.dnd_contacts_label.grid(row=0, column=1, padx=10, pady=5)
        
        self.non_dnd_contacts_label = ttk.Label(contact_frame, text="Non-DND Contacts\n0", style='Header.TLabel')
        self.non_dnd_contacts_label.grid(row=0, column=2, padx=10, pady=5)
        
        # Recent activity frame
        activity_frame = ttk.LabelFrame(overview_frame, text="Recent Activity", padding="10")
        activity_frame.grid(row=2, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        activity_frame.columnconfigure(0, weight=1)
        activity_frame.rowconfigure(0, weight=1)
        overview_frame.columnconfigure(0, weight=1)
        overview_frame.rowconfigure(2, weight=1)
        
        # Activity treeview
        activity_columns = ('Time', 'Agent', 'Contact', 'Action', 'Outcome')
        self.activity_tree = ttk.Treeview(activity_frame, columns=activity_columns, show='headings', height=10)
        
        for col in activity_columns:
            self.activity_tree.heading(col, text=col)
            self.activity_tree.column(col, width=120)
            
        # Activity scrollbars
        activity_v_scrollbar = ttk.Scrollbar(activity_frame, orient=tk.VERTICAL, command=self.activity_tree.yview)
        activity_h_scrollbar = ttk.Scrollbar(activity_frame, orient=tk.HORIZONTAL, command=self.activity_tree.xview)
        self.activity_tree.configure(yscrollcommand=activity_v_scrollbar.set, xscrollcommand=activity_h_scrollbar.set)
        
        self.activity_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        activity_v_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        activity_h_scrollbar.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
    def create_agent_performance_tab(self):
        """Create agent performance tab"""
        performance_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(performance_frame, text="Agent Performance")
        
        # Agent performance treeview
        perf_columns = ('Agent', 'Calls Today', 'Completed', 'Interested', 'Not Interested', 'Follow-up', 'Total Duration')
        self.perf_tree = ttk.Treeview(performance_frame, columns=perf_columns, show='headings', height=15)
        
        for col in perf_columns:
            self.perf_tree.heading(col, text=col)
            self.perf_tree.column(col, width=100)
            
        # Performance scrollbars
        perf_v_scrollbar = ttk.Scrollbar(performance_frame, orient=tk.VERTICAL, command=self.perf_tree.yview)
        perf_h_scrollbar = ttk.Scrollbar(performance_frame, orient=tk.HORIZONTAL, command=self.perf_tree.xview)
        self.perf_tree.configure(yscrollcommand=perf_v_scrollbar.set, xscrollcommand=perf_h_scrollbar.set)
        
        self.perf_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        perf_v_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        perf_h_scrollbar.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        performance_frame.columnconfigure(0, weight=1)
        performance_frame.rowconfigure(0, weight=1)
        
    def create_reports_tab(self):
        """Create reports tab"""
        reports_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(reports_frame, text="Reports")
        
        # Report controls
        controls_frame = ttk.LabelFrame(reports_frame, text="Generate Reports", padding="10")
        controls_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        controls_frame.columnconfigure(1, weight=1)
        
        ttk.Label(controls_frame, text="Report Type:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.report_type_var = tk.StringVar(value="call_summary")
        report_combo = ttk.Combobox(controls_frame, textvariable=self.report_type_var,
                                   values=["call_summary", "agent_performance", "contact_analysis", "dnd_report"],
                                   state="readonly", width=20)
        report_combo.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 0), pady=5)
        
        ttk.Label(controls_frame, text="Format:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.report_format_var = tk.StringVar(value="csv")
        format_combo = ttk.Combobox(controls_frame, textvariable=self.report_format_var,
                                   values=["csv", "excel"],
                                   state="readonly", width=20)
        format_combo.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(10, 0), pady=5)
        
        generate_button = ttk.Button(controls_frame, text="Generate Report", command=self.generate_report)
        generate_button.grid(row=2, column=0, columnspan=2, pady=10)
        
        # Report preview
        preview_frame = ttk.LabelFrame(reports_frame, text="Report Preview", padding="10")
        preview_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        preview_frame.columnconfigure(0, weight=1)
        preview_frame.rowconfigure(0, weight=1)
        reports_frame.columnconfigure(0, weight=1)
        reports_frame.rowconfigure(1, weight=1)
        
        # Report text area
        self.report_text = tk.Text(preview_frame, height=15, width=80)
        self.report_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        report_scrollbar = ttk.Scrollbar(preview_frame, orient=tk.VERTICAL, command=self.report_text.yview)
        report_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.report_text.configure(yscrollcommand=report_scrollbar.set)
        
    def create_contact_management_tab(self):
        """Create contact management tab"""
        contact_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(contact_frame, text="Contact Management")
        
        # Contact list
        contact_columns = ('ID', 'Name', 'Phone', 'DND Status', 'Call Status', 'Agent', 'Last Call', 'Notes')
        self.contact_tree = ttk.Treeview(contact_frame, columns=contact_columns, show='headings', height=15)
        
        for col in contact_columns:
            self.contact_tree.heading(col, text=col)
            self.contact_tree.column(col, width=100)
            
        # Contact scrollbars
        contact_v_scrollbar = ttk.Scrollbar(contact_frame, orient=tk.VERTICAL, command=self.contact_tree.yview)
        contact_h_scrollbar = ttk.Scrollbar(contact_frame, orient=tk.HORIZONTAL, command=self.contact_tree.xview)
        self.contact_tree.configure(yscrollcommand=contact_v_scrollbar.set, xscrollcommand=contact_h_scrollbar.set)
        
        self.contact_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        contact_v_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        contact_h_scrollbar.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        contact_frame.columnconfigure(0, weight=1)
        contact_frame.rowconfigure(0, weight=1)
        
    def load_dashboard_data(self):
        """Load dashboard data based on selected date range"""
        try:
            # Get date range
            date_from, date_to = self.get_date_range()
            
            # Load overview data
            self.load_overview_data(date_from, date_to)
            
            # Load agent performance data
            self.load_agent_performance_data(date_from, date_to)
            
            # Load contact data
            self.load_contact_data()
            
        except Exception as e:
            logging.error(f"Error loading dashboard data: {str(e)}")
            
    def get_date_range(self):
        """Get date range based on selection"""
        today = datetime.now().date()
        
        if self.date_range_var.get() == "today":
            return today, today
        elif self.date_range_var.get() == "yesterday":
            yesterday = today - timedelta(days=1)
            return yesterday, yesterday
        elif self.date_range_var.get() == "last_7_days":
            return today - timedelta(days=7), today
        elif self.date_range_var.get() == "last_30_days":
            return today - timedelta(days=30), today
        elif self.date_range_var.get() == "this_month":
            first_day = today.replace(day=1)
            return first_day, today
        else:
            return today, today
            
    def load_overview_data(self, date_from, date_to):
        """Load overview metrics"""
        try:
            # Get dashboard data
            dashboard_data = self.db_manager.get_manager_dashboard_data()
            
            # Update metric labels
            call_stats = dashboard_data['call_stats']
            self.total_calls_label.config(text=f"Total Calls\n{call_stats['total']}")
            self.completed_calls_label.config(text=f"Completed Calls\n{call_stats['completed']}")
            self.interested_calls_label.config(text=f"Interested\n{call_stats['interested']}")
            
            # Convert duration to minutes
            duration_min = call_stats['total_duration'] // 60 if call_stats['total_duration'] else 0
            self.total_duration_label.config(text=f"Total Duration\n{duration_min} min")
            
            # Update contact statistics
            contact_stats = dashboard_data['contact_stats']
            self.total_contacts_label.config(text=f"Total Contacts\n{contact_stats['total']}")
            self.dnd_contacts_label.config(text=f"DND Contacts\n{contact_stats['dnd']}")
            self.non_dnd_contacts_label.config(text=f"Non-DND Contacts\n{contact_stats['non_dnd']}")
            
            # Load recent activity
            self.load_recent_activity()
            
        except Exception as e:
            logging.error(f"Error loading overview data: {str(e)}")
            
    def load_recent_activity(self):
        """Load recent activity"""
        try:
            # Clear existing items
            for item in self.activity_tree.get_children():
                self.activity_tree.delete(item)
                
            # Get recent calls
            with self.db_manager.get_connection() as conn:
                conn.row_factory = self.db_manager.get_connection().row_factory
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT c.started_at, a.name, co.name, c.call_type, c.outcome
                    FROM calls c
                    JOIN agents a ON c.agent_id = a.id
                    JOIN contacts co ON c.contact_id = co.id
                    ORDER BY c.started_at DESC
                    LIMIT 20
                ''')
                
                for row in cursor.fetchall():
                    self.activity_tree.insert('', 'end', values=(
                        row['started_at'][:16] if row['started_at'] else 'N/A',
                        row['name'],
                        row['name'],
                        row['call_type'],
                        row['outcome'] or 'N/A'
                    ))
                    
        except Exception as e:
            logging.error(f"Error loading recent activity: {str(e)}")
            
    def load_agent_performance_data(self, date_from, date_to):
        """Load agent performance data"""
        try:
            # Clear existing items
            for item in self.perf_tree.get_children():
                self.perf_tree.delete(item)
                
            # Get agent performance data
            with self.db_manager.get_connection() as conn:
                conn.row_factory = self.db_manager.get_connection().row_factory
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT 
                        a.name,
                        COUNT(c.id) as calls_today,
                        SUM(CASE WHEN c.status = 'completed' THEN 1 ELSE 0 END) as completed,
                        SUM(CASE WHEN c.outcome = 'interested' THEN 1 ELSE 0 END) as interested,
                        SUM(CASE WHEN c.outcome = 'not_interested' THEN 1 ELSE 0 END) as not_interested,
                        SUM(CASE WHEN c.outcome = 'follow_up' THEN 1 ELSE 0 END) as follow_up,
                        SUM(c.duration) as total_duration
                    FROM agents a
                    LEFT JOIN calls c ON a.id = c.agent_id 
                        AND DATE(c.started_at) BETWEEN ? AND ?
                    WHERE a.is_active = 1
                    GROUP BY a.id, a.name
                    ORDER BY calls_today DESC
                ''', (date_from, date_to))
                
                for row in cursor.fetchall():
                    duration_min = (row['total_duration'] or 0) // 60
                    self.perf_tree.insert('', 'end', values=(
                        row['name'],
                        row['calls_today'] or 0,
                        row['completed'] or 0,
                        row['interested'] or 0,
                        row['not_interested'] or 0,
                        row['follow_up'] or 0,
                        f"{duration_min} min"
                    ))
                    
        except Exception as e:
            logging.error(f"Error loading agent performance: {str(e)}")
            
    def load_contact_data(self):
        """Load contact data"""
        try:
            # Clear existing items
            for item in self.contact_tree.get_children():
                self.contact_tree.delete(item)
                
            # Get contact data
            with self.db_manager.get_connection() as conn:
                conn.row_factory = self.db_manager.get_connection().row_factory
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT 
                        c.id, c.name, c.phone_number, c.dnd_status, c.status,
                        a.name as agent_name,
                        (SELECT MAX(started_at) FROM calls WHERE contact_id = c.id) as last_call,
                        c.notes
                    FROM contacts c
                    LEFT JOIN agents a ON c.assigned_agent_id = a.id
                    ORDER BY c.created_at DESC
                ''')
                
                for row in cursor.fetchall():
                    last_call = row['last_call'][:16] if row['last_call'] else 'Never'
                    notes = (row['notes'][:30] + '...') if row['notes'] and len(row['notes']) > 30 else (row['notes'] or '')
                    
                    self.contact_tree.insert('', 'end', values=(
                        row['id'],
                        row['name'],
                        row['phone_number'],
                        row['dnd_status'] or 'Unknown',
                        row['status'],
                        row['agent_name'] or 'Unassigned',
                        last_call,
                        notes
                    ))
                    
        except Exception as e:
            logging.error(f"Error loading contact data: {str(e)}")
            
    def generate_report(self):
        """Generate and export report"""
        try:
            report_type = self.report_type_var.get()
            report_format = self.report_format_var.get()
            
            # Get file path for export
            file_ext = 'csv' if report_format == 'csv' else 'xlsx'
            file_path = filedialog.asksaveasfilename(
                title=f"Save {report_type} Report",
                defaultextension=f".{file_ext}",
                filetypes=[(f"{report_format.upper()} files", f"*.{file_ext}"), ("All files", "*.*")]
            )
            
            if not file_path:
                return
                
            # Generate report based on type
            if report_type == "call_summary":
                self.generate_call_summary_report(file_path, report_format)
            elif report_type == "agent_performance":
                self.generate_agent_performance_report(file_path, report_format)
            elif report_type == "contact_analysis":
                self.generate_contact_analysis_report(file_path, report_format)
            elif report_type == "dnd_report":
                self.generate_dnd_report(file_path, report_format)
                
            messagebox.showinfo("Success", f"Report generated successfully: {file_path}")
            
        except Exception as e:
            logging.error(f"Error generating report: {str(e)}")
            messagebox.showerror("Error", f"Failed to generate report: {str(e)}")
            
    def generate_call_summary_report(self, file_path, format_type):
        """Generate call summary report"""
        try:
            with self.db_manager.get_connection() as conn:
                conn.row_factory = self.db_manager.get_connection().row_factory
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT 
                        c.started_at,
                        a.name as agent_name,
                        co.name as contact_name,
                        co.phone_number,
                        c.call_type,
                        c.status,
                        c.outcome,
                        c.duration,
                        c.manual_notes
                    FROM calls c
                    JOIN agents a ON c.agent_id = a.id
                    JOIN contacts co ON c.contact_id = co.id
                    ORDER BY c.started_at DESC
                ''')
                
                data = cursor.fetchall()
                
            if format_type == 'csv':
                with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile)
                    writer.writerow(['Date', 'Agent', 'Contact', 'Phone', 'Type', 'Status', 'Outcome', 'Duration (s)', 'Notes'])
                    
                    for row in data:
                        writer.writerow([
                            row['started_at'],
                            row['agent_name'],
                            row['contact_name'],
                            row['phone_number'],
                            row['call_type'],
                            row['status'],
                            row['outcome'],
                            row['duration'],
                            row['manual_notes']
                        ])
            else:  # Excel
                import pandas as pd
                df = pd.DataFrame(data)
                df.to_excel(file_path, index=False)
                
        except Exception as e:
            logging.error(f"Error generating call summary report: {str(e)}")
            raise
            
    def generate_agent_performance_report(self, file_path, format_type):
        """Generate agent performance report"""
        try:
            with self.db_manager.get_connection() as conn:
                conn.row_factory = self.db_manager.get_connection().row_factory
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT 
                        a.name,
                        COUNT(c.id) as total_calls,
                        SUM(CASE WHEN c.status = 'completed' THEN 1 ELSE 0 END) as completed_calls,
                        SUM(CASE WHEN c.outcome = 'interested' THEN 1 ELSE 0 END) as interested_calls,
                        SUM(CASE WHEN c.outcome = 'not_interested' THEN 1 ELSE 0 END) as not_interested_calls,
                        SUM(CASE WHEN c.outcome = 'follow_up' THEN 1 ELSE 0 END) as follow_up_calls,
                        SUM(c.duration) as total_duration
                    FROM agents a
                    LEFT JOIN calls c ON a.id = c.agent_id
                    WHERE a.is_active = 1
                    GROUP BY a.id, a.name
                    ORDER BY total_calls DESC
                ''')
                
                data = cursor.fetchall()
                
            if format_type == 'csv':
                with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile)
                    writer.writerow(['Agent', 'Total Calls', 'Completed', 'Interested', 'Not Interested', 'Follow-up', 'Total Duration (s)'])
                    
                    for row in data:
                        writer.writerow([
                            row['name'],
                            row['total_calls'] or 0,
                            row['completed_calls'] or 0,
                            row['interested_calls'] or 0,
                            row['not_interested_calls'] or 0,
                            row['follow_up_calls'] or 0,
                            row['total_duration'] or 0
                        ])
            else:  # Excel
                import pandas as pd
                df = pd.DataFrame(data)
                df.to_excel(file_path, index=False)
                
        except Exception as e:
            logging.error(f"Error generating agent performance report: {str(e)}")
            raise
            
    def generate_contact_analysis_report(self, file_path, format_type):
        """Generate contact analysis report"""
        try:
            with self.db_manager.get_connection() as conn:
                conn.row_factory = self.db_manager.get_connection().row_factory
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT 
                        c.name,
                        c.phone_number,
                        c.dnd_status,
                        c.status,
                        a.name as assigned_agent,
                        COUNT(call.id) as call_count,
                        MAX(call.started_at) as last_call_date
                    FROM contacts c
                    LEFT JOIN agents a ON c.assigned_agent_id = a.id
                    LEFT JOIN calls call ON c.id = call.contact_id
                    GROUP BY c.id, c.name, c.phone_number, c.dnd_status, c.status, a.name
                    ORDER BY c.created_at DESC
                ''')
                
                data = cursor.fetchall()
                
            if format_type == 'csv':
                with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile)
                    writer.writerow(['Name', 'Phone', 'DND Status', 'Call Status', 'Assigned Agent', 'Call Count', 'Last Call'])
                    
                    for row in data:
                        writer.writerow([
                            row['name'],
                            row['phone_number'],
                            row['dnd_status'] or 'Unknown',
                            row['status'],
                            row['assigned_agent'] or 'Unassigned',
                            row['call_count'] or 0,
                            row['last_call_date'] or 'Never'
                        ])
            else:  # Excel
                import pandas as pd
                df = pd.DataFrame(data)
                df.to_excel(file_path, index=False)
                
        except Exception as e:
            logging.error(f"Error generating contact analysis report: {str(e)}")
            raise
            
    def generate_dnd_report(self, file_path, format_type):
        """Generate DND report"""
        try:
            with self.db_manager.get_connection() as conn:
                conn.row_factory = self.db_manager.get_connection().row_factory
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT 
                        phone_number,
                        is_dnd,
                        checked_at,
                        api_response
                    FROM dnd_checks
                    ORDER BY checked_at DESC
                ''')
                
                data = cursor.fetchall()
                
            if format_type == 'csv':
                with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile)
                    writer.writerow(['Phone Number', 'Is DND', 'Checked At', 'API Response'])
                    
                    for row in data:
                        writer.writerow([
                            row['phone_number'],
                            'Yes' if row['is_dnd'] else 'No',
                            row['checked_at'],
                            row['api_response']
                        ])
            else:  # Excel
                import pandas as pd
                df = pd.DataFrame(data)
                df.to_excel(file_path, index=False)
                
        except Exception as e:
            logging.error(f"Error generating DND report: {str(e)}")
            raise

