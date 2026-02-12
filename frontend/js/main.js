// Main JavaScript File with Authentication

// DOM Elements
const navToggle = document.querySelector('.nav-toggle');
const navMenu = document.querySelector('.nav-menu');
const currentYear = new Date().getFullYear();

// Authentication state
let currentUser = null;

// Initialize the application
document.addEventListener('DOMContentLoaded', async function() {
    // Set current year in footer
    document.querySelectorAll('.current-year').forEach(el => {
        el.textContent = currentYear;
    });
    
    // Initialize mobile menu
    initMobileMenu();
    
    // Check authentication
    await checkAuth();
    
    // Set current month in dropdown
    const currentMonth = new Date().getMonth() + 1;
    const monthSelect = document.getElementById('month');
    if (monthSelect) {
        monthSelect.value = currentMonth;
    }
    
    // Set current year in input
    const yearInput = document.getElementById('year');
    if (yearInput) {
        yearInput.value = currentYear;
    }
});

// Check authentication
async function checkAuth() {
    try {
        const response = await fetch('/api/current-user');
        const userData = await response.json();
        
        if (userData.authenticated === false) {
            // Not logged in - show login modal or redirect to login page
            showLoginModal();
        } else {
            // User is logged in
            currentUser = userData;
            updateUIForUser();
            showSection('dashboard');
            loadDashboardStats();
            loadRecentActivity();
        }
    } catch (error) {
        console.error('Auth check failed:', error);
        // If backend is not reachable, show demo mode
        currentUser = {
            username: 'demo',
            name: 'Demo User',
            role: 'demo'
        };
        updateUIForUser();
        showSection('dashboard');
    }
}

// Show login modal instead of redirecting
function showLoginModal() {
    const modal = document.createElement('div');
    modal.className = 'modal-overlay';
    modal.innerHTML = `
        <div class="modal" style="max-width: 400px;">
            <div class="modal-header">
                <h3>Login Required</h3>
                <button class="modal-close">&times;</button>
            </div>
            <div class="modal-body">
                <p>Please login to continue.</p>
                <div class="form-group">
                    <label for="loginUsername">Username</label>
                    <input type="text" id="loginUsername" placeholder="Enter username" value="admin">
                </div>
                <div class="form-group">
                    <label for="loginPassword">Password</label>
                    <input type="password" id="loginPassword" placeholder="Enter password" value="admin123">
                </div>
                <div class="demo-credentials">
                    <p><strong>Demo Credentials:</strong></p>
                    <ul>
                        <li><strong>admin</strong> / admin123</li>
                        <li><strong>manager</strong> / manager123</li>
                        <li><strong>hr</strong> / hr123</li>
                        <li><strong>demo</strong> / demo123</li>
                    </ul>
                </div>
            </div>
            <div class="modal-footer">
                <button class="btn-secondary" onclick="this.closest('.modal-overlay').remove(); showDemoMode()">Use Demo Mode</button>
                <button class="btn-primary" onclick="submitLoginForm()">Login</button>
            </div>
        </div>
    `;
    
    document.body.appendChild(modal);
    
    // Close on X click
    modal.querySelector('.modal-close').addEventListener('click', () => modal.remove());
    
    // Close on outside click
    modal.addEventListener('click', (e) => {
        if (e.target === modal) {
            modal.remove();
            showDemoMode();
        }
    });
    
    // Auto-focus on username
    setTimeout(() => {
        const usernameInput = document.getElementById('loginUsername');
        if (usernameInput) usernameInput.focus();
    }, 100);
}

function showDemoMode() {
    currentUser = {
        username: 'demo',
        name: 'Demo User',
        role: 'demo'
    };
    updateUIForUser();
    showSection('dashboard');
    showNotification('Using demo mode with limited features', 'info');
}

async function submitLoginForm() {
    const username = document.getElementById('loginUsername').value;
    const password = document.getElementById('loginPassword').value;
    
    if (!username || !password) {
        showNotification('Please enter username and password', 'error');
        return;
    }
    
    try {
        const response = await fetch('/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            },
            body: JSON.stringify({
                username: username,
                password: password
            }),
            credentials: 'include'  // Important for session cookies
        });
        
        const result = await response.json();
        
        if (result.success) {
            showNotification('Login successful!', 'success');
            // Remove modal
            document.querySelector('.modal-overlay')?.remove();
            // Reload to get updated user info
            setTimeout(() => window.location.reload(), 1000);
        } else {
            showNotification(result.message || 'Login failed', 'error');
        }
    } catch (error) {
        console.error('Login error:', error);
        showNotification('Login failed. Please try again.', 'error');
    }
}

// Update UI based on user role
function updateUIForUser() {
    // Update user info in navbar
    const userInfoElements = document.querySelectorAll('.user-name, .user-role');
    userInfoElements.forEach(el => {
        if (el.classList.contains('user-name')) {
            el.textContent = currentUser.name;
        } else if (el.classList.contains('user-role')) {
            el.textContent = currentUser.role.toUpperCase();
        }
    });
    
    // Update avatar
    const userAvatar = document.querySelector('.user-avatar');
    if (userAvatar) {
        userAvatar.src = getAvatarForUser(currentUser.name);
    }
    
    // Show/hide features based on role
    if (currentUser.role === 'viewer' || currentUser.role === 'demo') {
        // Hide sensitive actions for viewers
        document.querySelectorAll('.btn-primary').forEach(btn => {
            if (btn.textContent.includes('Add') || btn.textContent.includes('Delete')) {
                btn.style.display = 'none';
            }
        });
    }
    
    // Update logout button visibility
    const logoutBtn = document.querySelector('.logout-btn');
    if (logoutBtn) {
        logoutBtn.style.display = currentUser.role !== 'demo' ? 'block' : 'none';
    }
}

// Get avatar based on user name
function getAvatarForUser(name) {
    const colors = ['#667eea', '#764ba2', '#f56565', '#ed8936', '#ecc94b', '#48bb78', '#38b2ac'];
    const color = colors[name.length % colors.length];
    
    // Create SVG avatar
    const svg = `<svg width="40" height="40" viewBox="0 0 40 40">
        <rect width="40" height="40" fill="${color}" rx="20"/>
        <text x="20" y="25" text-anchor="middle" fill="white" font-family="Arial" font-size="16" font-weight="bold">
            ${name.charAt(0).toUpperCase()}
        </text>
    </svg>`;
    
    return 'data:image/svg+xml;base64,' + btoa(svg);
}

// Login function (for direct calls if needed)
async function login(username, password) {
    try {
        const response = await fetch('/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            },
            body: JSON.stringify({
                username: username,
                password: password
            }),
            credentials: 'include'
        });
        
        const result = await response.json();
        
        if (result.success) {
            showNotification('Login successful!', 'success');
            // Reload to get updated user info
            setTimeout(() => window.location.reload(), 1000);
            return true;
        } else {
            showNotification(result.message, 'error');
            return false;
        }
    } catch (error) {
        console.error('Login error:', error);
        showNotification('Login failed. Please try again.', 'error');
        return false;
    }
}

// Logout function
async function logout() {
    try {
        const response = await fetch('/logout', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({}),
            credentials: 'include'
        });
        
        const result = await response.json();
        
        if (result.success) {
            showNotification('Logged out successfully', 'success');
        }
    } catch (error) {
        console.error('Logout failed:', error);
    }
    
    // Clear local state
    currentUser = null;
    sessionStorage.clear();
    localStorage.clear();
    
    // Show login modal
    setTimeout(() => showLoginModal(), 500);
}

// Change password
async function changePassword(currentPassword, newPassword) {
    try {
        const response = await fetch('/api/users/change-password', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                current_password: currentPassword,
                new_password: newPassword
            }),
            credentials: 'include'
        });
        
        const result = await response.json();
        
        if (result.success) {
            showNotification('Password changed successfully!', 'success');
            return true;
        } else {
            showNotification(result.message, 'error');
            return false;
        }
    } catch (error) {
        showNotification('Failed to change password', 'error');
        return false;
    }
}

// Mobile Menu Toggle
function initMobileMenu() {
    if (navToggle) {
        navToggle.addEventListener('click', function() {
            navMenu.classList.toggle('show');
            const icon = this.querySelector('i');
            if (icon.classList.contains('fa-bars')) {
                icon.classList.remove('fa-bars');
                icon.classList.add('fa-times');
            } else {
                icon.classList.remove('fa-times');
                icon.classList.add('fa-bars');
            }
        });
    }
    
    // Close mobile menu when clicking outside
    document.addEventListener('click', function(event) {
        if (!event.target.closest('.nav-container') && navMenu.classList.contains('show')) {
            navMenu.classList.remove('show');
            const icon = navToggle.querySelector('i');
            icon.classList.remove('fa-times');
            icon.classList.add('fa-bars');
        }
    });
}

// Section Navigation
function showSection(sectionId) {
    // Hide all sections
    document.querySelectorAll('.section').forEach(section => {
        section.classList.remove('active');
    });
    
    // Show selected section
    const targetSection = document.getElementById(sectionId);
    if (targetSection) {
        targetSection.classList.add('active');
    }
    
    // Update active nav link
    document.querySelectorAll('.nav-link').forEach(link => {
        link.classList.remove('active');
    });
    
    // Update active state based on section
    const navLinks = {
        'dashboard': '.nav-link:first-child',
        'calculator': '.nav-link:nth-child(2)',
        'employees': '.nav-link:nth-child(3)',
        'reports': '.nav-link:nth-child(4)'
    };
    
    if (navLinks[sectionId]) {
        const activeLink = document.querySelector(navLinks[sectionId]);
        if (activeLink) {
            activeLink.classList.add('active');
        }
    }
    
    // Close mobile menu if open
    if (navMenu.classList.contains('show')) {
        navMenu.classList.remove('show');
        const icon = navToggle.querySelector('i');
        if (icon) {
            icon.classList.remove('fa-times');
            icon.classList.add('fa-bars');
        }
    }
    
    // Load section-specific content
    switch(sectionId) {
        case 'dashboard':
            loadDashboardStats();
            loadRecentActivity();
            break;
        case 'employees':
            loadEmployees();
            break;
        case 'reports':
            loadReports();
            break;
    }
}

// Notification System
function showNotification(message, type = 'info') {
    // Remove existing notifications
    document.querySelectorAll('.notification').forEach(n => n.remove());
    
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.innerHTML = `
        <i class="fas fa-${type === 'success' ? 'check-circle' : 
                         type === 'error' ? 'exclamation-circle' : 
                         type === 'warning' ? 'exclamation-triangle' : 'info-circle'}"></i>
        <span>${message}</span>
        <button class="notification-close">
            <i class="fas fa-times"></i>
        </button>
    `;
    
    document.body.appendChild(notification);
    
    // Add styles if not already present
    if (!document.querySelector('#notification-styles')) {
        const style = document.createElement('style');
        style.id = 'notification-styles';
        style.textContent = `
            .notification {
                position: fixed;
                top: 20px;
                right: 20px;
                background: white;
                border-radius: 8px;
                padding: 15px 20px;
                box-shadow: 0 5px 20px rgba(0,0,0,0.15);
                display: flex;
                align-items: center;
                gap: 10px;
                z-index: 9999;
                animation: slideIn 0.3s ease;
                border-left: 4px solid #667eea;
                max-width: 350px;
                min-width: 300px;
            }
            
            .notification.success {
                border-left-color: #10b981;
                background: #d1fae5;
            }
            
            .notification.error {
                border-left-color: #ef4444;
                background: #fee2e2;
            }
            
            .notification.warning {
                border-left-color: #f59e0b;
                background: #fef3c7;
            }
            
            .notification.info {
                border-left-color: #3b82f6;
                background: #dbeafe;
            }
            
            .notification i:first-child {
                font-size: 20px;
            }
            
            .notification.success i:first-child {
                color: #10b981;
            }
            
            .notification.error i:first-child {
                color: #ef4444;
            }
            
            .notification.warning i:first-child {
                color: #f59e0b;
            }
            
            .notification.info i:first-child {
                color: #3b82f6;
            }
            
            .notification span {
                flex: 1;
                font-size: 14px;
                color: #1f2937;
            }
            
            .notification-close {
                background: none;
                border: none;
                color: #6b7280;
                cursor: pointer;
                padding: 5px;
                font-size: 14px;
                transition: color 0.2s;
            }
            
            .notification-close:hover {
                color: #374151;
            }
            
            @keyframes slideIn {
                from {
                    transform: translateX(100%);
                    opacity: 0;
                }
                to {
                    transform: translateX(0);
                    opacity: 1;
                }
            }
            
            @keyframes slideOut {
                from {
                    transform: translateX(0);
                    opacity: 1;
                }
                to {
                    transform: translateX(100%);
                    opacity: 0;
                }
            }
        `;
        document.head.appendChild(style);
    }
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => notification.remove(), 300);
    }, 5000);
    
    // Close button
    notification.querySelector('.notification-close').addEventListener('click', () => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => notification.remove(), 300);
    });
}

// Loading Spinner
function showLoading(element, text = 'Loading...') {
    const spinner = document.createElement('div');
    spinner.className = 'loading-container';
    spinner.innerHTML = `
        <div class="loading-spinner"></div>
        <span class="loading-text">${text}</span>
    `;
    
    // Add styles if not present
    if (!document.querySelector('#loading-container-styles')) {
        const style = document.createElement('style');
        style.id = 'loading-container-styles';
        style.textContent = `
            .loading-container {
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: center;
                padding: 40px;
                gap: 15px;
            }
            
            .loading-spinner {
                width: 40px;
                height: 40px;
                border: 4px solid #e5e7eb;
                border-top: 4px solid #667eea;
                border-radius: 50%;
                animation: spin 1s linear infinite;
            }
            
            .loading-text {
                color: #6b7280;
                font-size: 14px;
                font-weight: 500;
            }
            
            @keyframes spin {
                0% { transform: rotate(0deg); }
                100% { transform: rotate(360deg); }
            }
        `;
        document.head.appendChild(style);
    }
    
    element.appendChild(spinner);
    return spinner;
}

function hideLoading(spinner) {
    if (spinner && spinner.parentNode) {
        spinner.parentNode.removeChild(spinner);
    }
}

// Form Validation
function validateForm(formId) {
    const form = document.getElementById(formId);
    if (!form) return true;
    
    const inputs = form.querySelectorAll('input[required], select[required]');
    let isValid = true;
    
    inputs.forEach(input => {
        if (!input.value.trim()) {
            input.style.borderColor = '#ef4444';
            isValid = false;
            
            // Show error message
            let errorMsg = input.parentNode.querySelector('.error-message');
            if (!errorMsg) {
                errorMsg = document.createElement('div');
                errorMsg.className = 'error-message';
                errorMsg.style.color = '#ef4444';
                errorMsg.style.fontSize = '12px';
                errorMsg.style.marginTop = '5px';
                input.parentNode.appendChild(errorMsg);
            }
            errorMsg.textContent = 'This field is required';
        } else {
            input.style.borderColor = '';
            const errorMsg = input.parentNode.querySelector('.error-message');
            if (errorMsg) {
                errorMsg.remove();
            }
        }
    });
    
    return isValid;
}

// Format Currency
function formatCurrency(amount) {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD',
        minimumFractionDigits: 2
    }).format(amount);
}

// Format Date
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
    });
}

// Change Password Dialog
function changePasswordDialog() {
    const dialog = document.createElement('div');
    dialog.className = 'modal-overlay';
    dialog.innerHTML = `
        <div class="modal">
            <div class="modal-header">
                <h3>Change Password</h3>
                <button class="modal-close">&times;</button>
            </div>
            <div class="modal-body">
                <div class="form-group">
                    <label>Current Password</label>
                    <input type="password" id="currentPassword" placeholder="Enter current password">
                </div>
                <div class="form-group">
                    <label>New Password</label>
                    <input type="password" id="newPassword" placeholder="Enter new password">
                </div>
                <div class="form-group">
                    <label>Confirm New Password</label>
                    <input type="password" id="confirmPassword" placeholder="Confirm new password">
                </div>
                <div class="password-requirements">
                    <p>Password must contain:</p>
                    <ul>
                        <li>At least 8 characters</li>
                        <li>One uppercase letter</li>
                        <li>One lowercase letter</li>
                        <li>One number</li>
                    </ul>
                </div>
            </div>
            <div class="modal-footer">
                <button class="btn-secondary" onclick="this.closest('.modal-overlay').remove()">Cancel</button>
                <button class="btn-primary" onclick="submitPasswordChange()">Change Password</button>
            </div>
        </div>
    `;
    
    document.body.appendChild(dialog);
    
    // Close on X click
    dialog.querySelector('.modal-close').addEventListener('click', () => dialog.remove());
    
    // Close on outside click
    dialog.addEventListener('click', (e) => {
        if (e.target === dialog) dialog.remove();
    });
}

async function submitPasswordChange() {
    const currentPassword = document.getElementById('currentPassword').value;
    const newPassword = document.getElementById('newPassword').value;
    const confirmPassword = document.getElementById('confirmPassword').value;
    
    // Validation
    if (!currentPassword || !newPassword || !confirmPassword) {
        showNotification('Please fill all fields', 'error');
        return;
    }
    
    if (newPassword !== confirmPassword) {
        showNotification('New passwords do not match', 'error');
        return;
    }
    
    if (newPassword.length < 8) {
        showNotification('Password must be at least 8 characters', 'error');
        return;
    }
    
    const success = await changePassword(currentPassword, newPassword);
    if (success) {
        document.querySelector('.modal-overlay').remove();
        showNotification('Password changed successfully!', 'success');
    }
}

// Export functions for use in other files
window.showNotification = showNotification;
window.showSection = showSection;
window.formatCurrency = formatCurrency;
window.formatDate = formatDate;
window.currentUser = () => currentUser;
window.logout = logout;
window.login = login;
window.changePassword = changePassword;
window.showLoginModal = showLoginModal;
window.submitLoginForm = submitLoginForm;