// Global JavaScript functions for Telephonic App

// Show toast notification
function showToast(message, type = 'info') {
    const toast = document.getElementById('toast');
    const toastBody = document.getElementById('toast-body');
    
    // Set message
    toastBody.textContent = message;
    
    // Set type-specific styling
    const toastHeader = toast.querySelector('.toast-header');
    const icon = toastHeader.querySelector('i');
    
    // Remove existing classes
    icon.className = 'fas me-2';
    
    switch(type) {
        case 'success':
            icon.classList.add('fa-check-circle', 'text-success');
            break;
        case 'error':
            icon.classList.add('fa-exclamation-triangle', 'text-danger');
            break;
        case 'warning':
            icon.classList.add('fa-exclamation-circle', 'text-warning');
            break;
        default:
            icon.classList.add('fa-info-circle', 'text-primary');
    }
    
    // Show toast
    const bsToast = new bootstrap.Toast(toast);
    bsToast.show();
}

// Show loading modal
function showLoading() {
    const loadingModal = new bootstrap.Modal(document.getElementById('loadingModal'));
    loadingModal.show();
}

// Hide loading modal
function hideLoading() {
    const loadingModal = bootstrap.Modal.getInstance(document.getElementById('loadingModal'));
    if (loadingModal) {
        loadingModal.hide();
    }
}

// Format phone number
function formatPhoneNumber(phone) {
    // Remove all non-digit characters
    const cleaned = phone.replace(/\D/g, '');
    
    // Format based on length
    if (cleaned.length === 10) {
        return `(${cleaned.slice(0, 3)}) ${cleaned.slice(3, 6)}-${cleaned.slice(6)}`;
    } else if (cleaned.length === 11 && cleaned[0] === '1') {
        return `+1 (${cleaned.slice(1, 4)}) ${cleaned.slice(4, 7)}-${cleaned.slice(7)}`;
    }
    
    return phone; // Return original if can't format
}

// Format date
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'});
}

// Format duration
function formatDuration(seconds) {
    if (!seconds) return '0s';
    
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = seconds % 60;
    
    if (hours > 0) {
        return `${hours}h ${minutes}m ${secs}s`;
    } else if (minutes > 0) {
        return `${minutes}m ${secs}s`;
    } else {
        return `${secs}s`;
    }
}

// Get status badge class
function getStatusBadgeClass(status) {
    switch(status) {
        case 'completed':
            return 'bg-success';
        case 'in_progress':
            return 'bg-warning';
        case 'not_called':
            return 'bg-secondary';
        case 'follow_up':
            return 'bg-info';
        case 'interested':
            return 'bg-success';
        case 'not_interested':
            return 'bg-danger';
        case 'no_answer':
            return 'bg-warning';
        case 'busy':
            return 'bg-danger';
        default:
            return 'bg-secondary';
    }
}

// Get DND badge class
function getDNDBadgeClass(dndStatus) {
    switch(dndStatus) {
        case 'dnd':
            return 'bg-danger';
        case 'non_dnd':
            return 'bg-success';
        default:
            return 'bg-secondary';
    }
}

// Get role badge class
function getRoleBadgeClass(role) {
    switch(role) {
        case 'admin':
            return 'bg-danger';
        case 'manager':
            return 'bg-warning';
        case 'agent':
            return 'bg-info';
        default:
            return 'bg-secondary';
    }
}

// Validate email
function validateEmail(email) {
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return re.test(email);
}

// Validate phone number
function validatePhone(phone) {
    const cleaned = phone.replace(/\D/g, '');
    return cleaned.length >= 10 && cleaned.length <= 15;
}

// Debounce function
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Throttle function
function throttle(func, limit) {
    let inThrottle;
    return function() {
        const args = arguments;
        const context = this;
        if (!inThrottle) {
            func.apply(context, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    };
}

// Copy to clipboard
function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(function() {
        showToast('Copied to clipboard', 'success');
    }, function(err) {
        showToast('Failed to copy to clipboard', 'error');
    });
}

// Download CSV
function downloadCSV(data, filename) {
    const csv = convertToCSV(data);
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    window.URL.revokeObjectURL(url);
}

// Convert data to CSV
function convertToCSV(data) {
    if (!data || data.length === 0) return '';
    
    const headers = Object.keys(data[0]);
    const csvContent = [
        headers.join(','),
        ...data.map(row => headers.map(header => `"${row[header] || ''}"`).join(','))
    ].join('\n');
    
    return csvContent;
}

// Export to Excel (requires SheetJS library)
function exportToExcel(data, filename) {
    if (typeof XLSX === 'undefined') {
        showToast('Excel export not available. Please install SheetJS library.', 'error');
        return;
    }
    
    const ws = XLSX.utils.json_to_sheet(data);
    const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, ws, 'Data');
    XLSX.writeFile(wb, filename);
}

// Search and filter table
function filterTable(tableId, searchTerm) {
    const table = document.getElementById(tableId);
    const rows = table.getElementsByTagName('tr');
    
    for (let i = 1; i < rows.length; i++) {
        const row = rows[i];
        const text = row.textContent.toLowerCase();
        if (text.includes(searchTerm.toLowerCase())) {
            row.style.display = '';
        } else {
            row.style.display = 'none';
        }
    }
}

// Sort table
function sortTable(tableId, columnIndex, ascending = true) {
    const table = document.getElementById(tableId);
    const tbody = table.getElementsByTagName('tbody')[0];
    const rows = Array.from(tbody.getElementsByTagName('tr'));
    
    rows.sort((a, b) => {
        const aVal = a.cells[columnIndex].textContent.trim();
        const bVal = b.cells[columnIndex].textContent.trim();
        
        // Try to parse as numbers
        const aNum = parseFloat(aVal);
        const bNum = parseFloat(bVal);
        
        if (!isNaN(aNum) && !isNaN(bNum)) {
            return ascending ? aNum - bNum : bNum - aNum;
        }
        
        // Sort as strings
        return ascending ? aVal.localeCompare(bVal) : bVal.localeCompare(aVal);
    });
    
    // Reorder rows
    rows.forEach(row => tbody.appendChild(row));
}

// Auto-refresh data
function startAutoRefresh(callback, interval = 30000) {
    return setInterval(callback, interval);
}

// Stop auto-refresh
function stopAutoRefresh(intervalId) {
    if (intervalId) {
        clearInterval(intervalId);
    }
}

// Handle API errors
function handleApiError(xhr, status, error) {
    let message = 'An error occurred';
    
    if (xhr.responseJSON && xhr.responseJSON.error) {
        message = xhr.responseJSON.error;
    } else if (xhr.status === 0) {
        message = 'Network error. Please check your connection.';
    } else if (xhr.status === 401) {
        message = 'Session expired. Please login again.';
        setTimeout(() => window.location.href = '/login', 2000);
    } else if (xhr.status === 403) {
        message = 'Access denied. Insufficient permissions.';
    } else if (xhr.status === 404) {
        message = 'Resource not found.';
    } else if (xhr.status >= 500) {
        message = 'Server error. Please try again later.';
    }
    
    showToast(message, 'error');
}

// Global AJAX error handler
$(document).ajaxError(function(event, xhr, settings) {
    // Don't show error for login page
    if (window.location.pathname === '/login') return;
    
    handleApiError(xhr, xhr.status, xhr.statusText);
});

// Initialize tooltips
$(document).ready(function() {
    // Initialize Bootstrap tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Initialize popovers
    var popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    var popoverList = popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });
});

// Navigation functions
function showContacts() {
    if (typeof loadContacts === 'function') {
        loadContacts();
    }
    // Switch to contacts tab if available
    const contactsTab = document.getElementById('contacts-tab');
    if (contactsTab) {
        contactsTab.click();
    }
}

function showAgents() {
    if (typeof loadAgents === 'function') {
        loadAgents();
    }
    // Switch to agents tab if available
    const agentsTab = document.getElementById('agents-tab');
    if (agentsTab) {
        agentsTab.click();
    }
}

function showReports() {
    if (typeof loadReports === 'function') {
        loadReports();
    }
    // Switch to reports tab if available
    const reportsTab = document.getElementById('reports-tab');
    if (reportsTab) {
        reportsTab.click();
    }
}

function showCallQueue() {
    if (typeof loadCallQueue === 'function') {
        loadCallQueue();
    }
}

function showProfile() {
    showToast('Profile management coming soon', 'info');
}


