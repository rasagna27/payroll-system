// Payroll Calculator JavaScript - Updated for new API

document.addEventListener('DOMContentLoaded', function() {
    const uploadForm = document.getElementById('uploadForm');
    const processBtn = document.getElementById('processBtn');
    const downloadBtn = document.getElementById('downloadBtn');
    
    if (uploadForm) {
        uploadForm.addEventListener('submit', handleFileUpload);
    }
    
    if (downloadBtn) {
        downloadBtn.addEventListener('click', downloadExcelReport);
    }
});

// Form validation helper
function validateForm(formId) {
    const form = document.getElementById(formId);
    if (!form) return true;
    
    const requiredInputs = form.querySelectorAll('[required]');
    let isValid = true;
    
    requiredInputs.forEach(input => {
        if (!input.value.trim()) {
            input.style.borderColor = '#ef4444';
            isValid = false;
        } else {
            input.style.borderColor = '#e1e5e9';
        }
    });
    
    return isValid;
}

// Notification helper
function showNotification(message, type = 'info') {
    // Remove existing notification
    const existingNotification = document.querySelector('.custom-notification');
    if (existingNotification) {
        existingNotification.remove();
    }
    
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `custom-notification ${type}`;
    notification.innerHTML = `
        <div class="notification-content">
            <i class="fas ${type === 'success' ? 'fa-check-circle' : type === 'error' ? 'fa-exclamation-circle' : 'fa-info-circle'}"></i>
            <span>${message}</span>
        </div>
        <button class="notification-close">
            <i class="fas fa-times"></i>
        </button>
    `;
    
    // Add styles
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: ${type === 'success' ? '#10b981' : type === 'error' ? '#ef4444' : '#3b82f6'};
        color: white;
        padding: 15px 20px;
        border-radius: 8px;
        box-shadow: 0 5px 15px rgba(0,0,0,0.2);
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 15px;
        min-width: 300px;
        max-width: 400px;
        z-index: 9999;
        animation: slideIn 0.3s ease;
    `;
    
    const content = notification.querySelector('.notification-content');
    content.style.cssText = `
        display: flex;
        align-items: center;
        gap: 10px;
        flex: 1;
    `;
    
    const closeBtn = notification.querySelector('.notification-close');
    closeBtn.style.cssText = `
        background: none;
        border: none;
        color: white;
        cursor: pointer;
        padding: 5px;
        font-size: 14px;
    `;
    
    closeBtn.addEventListener('click', () => notification.remove());
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        if (notification.parentNode) {
            notification.style.animation = 'slideOut 0.3s ease';
            setTimeout(() => notification.remove(), 300);
        }
    }, 5000);
    
    // Add animations
    const style = document.createElement('style');
    style.textContent = `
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
    
    document.body.appendChild(notification);
}

async function handleFileUpload(e) {
    e.preventDefault();
    
    // Validate form
    if (!validateForm('uploadForm')) {
        showNotification('Please fill all required fields', 'error');
        return;
    }
    
    // Get form data
    const attendanceFile = document.getElementById('attendanceFile').files[0];
    const ratesFile = document.getElementById('ratesFile').files[0];
    const year = document.getElementById('year').value;
    const month = document.getElementById('month').value;
    
    if (!attendanceFile || !ratesFile) {
        showNotification('Please select both files', 'error');
        return;
    }
    
    // Validate year and month
    if (!year || year < 2020 || year > 2030) {
        showNotification('Please enter a valid year (2020-2030)', 'error');
        return;
    }
    
    if (!month || month < 1 || month > 12) {
        showNotification('Please select a valid month', 'error');
        return;
    }
    
    // Create form data
    const formData = new FormData();
    formData.append('attendance', attendanceFile);
    formData.append('rates', ratesFile);
    formData.append('year', year);
    formData.append('month', month);
    
    // Show loading state
    const originalText = processBtn.innerHTML;
    processBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...';
    processBtn.disabled = true;
    
    try {
        // Use the new API endpoint
        const response = await fetch('http://localhost:5000/api/process-payroll', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.success) {
            showNotification('Payroll processed successfully!', 'success');
            
            // Transform result data to match frontend structure
            const transformedData = transformResultData(result);
            displayResults(transformedData);
            
            // Store results for download
            localStorage.setItem('lastPayrollResults', JSON.stringify(result));
        } else {
            showNotification(result.error || 'Failed to process payroll', 'error');
        }
    } catch (error) {
        console.error('Error:', error);
        showNotification('Network error. Please try again.', 'error');
    } finally {
        // Reset button
        processBtn.innerHTML = originalText;
        processBtn.disabled = false;
    }
}

// Transform API result to match frontend structure
function transformResultData(result) {
    // Check if we have employees data in the new format
    if (result.employees && result.employees.length > 0) {
        return {
            success: true,
            summary: {
                total_employees: result.summary?.total_employees || result.total_employees || 0,
                period: result.summary?.period || `${result.summary?.month_name || ''} ${result.summary?.year || ''}`,
                total_payroll: result.summary?.total_payroll || result.total_payroll || 0
            },
            data: result.employees.map(emp => ({
                id: emp.emp_no || emp.id || '',
                name: emp.name || '',
                rate: emp.hourly_rate || emp.rate || 0,
                days: 30, // Default days, adjust as needed
                regular_hours: emp.regular_hours || 0,
                overtime_hours: emp.ot_hours || emp.overtime_hours || 0,
                regular_pay: emp.regular_pay || 0,
                overtime_pay: emp.ot_pay || emp.overtime_pay || 0,
                total_pay: emp.total_pay || 0,
                department: emp.department || emp.dept || ''
            }))
        };
    }
    
    // If data is already in old format
    return result;
}

function displayResults(result) {
    const resultsCard = document.getElementById('resultsCard');
    const resultsBody = document.getElementById('resultsBody');
    const summaryCards = document.querySelector('.summary-cards');
    
    if (!resultsCard || !resultsBody || !summaryCards) {
        console.error('Required DOM elements not found');
        return;
    }
    
    // Show results card
    resultsCard.style.display = 'block';
    
    // Update summary cards
    summaryCards.innerHTML = `
        <div class="summary-card">
            <h4>Total Employees</h4>
            <p>${result.summary?.total_employees || 0}</p>
        </div>
        <div class="summary-card">
            <h4>Period</h4>
            <p>${result.summary?.period || 'N/A'}</p>
        </div>
        <div class="summary-card">
            <h4>Total Payroll</h4>
            <p>$${(result.summary?.total_payroll || 0).toLocaleString()}</p>
        </div>
    `;
    
    // Clear existing results
    resultsBody.innerHTML = '';
    
    // Update results table
    if (result.data && result.data.length > 0) {
        resultsBody.innerHTML = result.data.map(employee => `
            <tr>
                <td>${employee.id || 'N/A'}</td>
                <td>${employee.name || 'N/A'}</td>
                <td>$${parseFloat(employee.rate || 0).toFixed(2)}</td>
                <td>${employee.days || 0}</td>
                <td>${parseFloat(employee.regular_hours || 0).toFixed(2)}</td>
                <td>${parseFloat(employee.overtime_hours || 0).toFixed(2)}</td>
                <td>$${parseFloat(employee.regular_pay || 0).toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}</td>
                <td>$${parseFloat(employee.overtime_pay || 0).toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}</td>
                <td><strong>$${parseFloat(employee.total_pay || 0).toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}</strong></td>
            </tr>
        `).join('');
    } else {
        resultsBody.innerHTML = `
            <tr>
                <td colspan="9" style="text-align: center; color: #666; padding: 40px;">
                    <i class="fas fa-exclamation-circle" style="font-size: 48px; color: #95a5a6; margin-bottom: 15px;"></i>
                    <p>No payroll data available</p>
                </td>
            </tr>
        `;
    }
    
    // Scroll to results
    resultsCard.scrollIntoView({ behavior: 'smooth' });
}

async function downloadExcelReport() {
    try {
        // Get the last processed results
        const lastResults = localStorage.getItem('lastPayrollResults');
        
        if (!lastResults) {
            showNotification('No payroll data to download. Please process payroll first.', 'error');
            return;
        }
        
        const results = JSON.parse(lastResults);
        
        // Call the new API endpoint to generate report
        const response = await fetch('http://localhost:5000/api/generate-report', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                results: results,
                format: 'excel'
            })
        });
        
        if (response.ok) {
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            
            // Get filename from response headers or create default
            const contentDisposition = response.headers.get('content-disposition');
            let filename = `payroll_report_${new Date().toISOString().split('T')[0]}.xlsx`;
            
            if (contentDisposition) {
                const match = contentDisposition.match(/filename="(.+)"/);
                if (match) {
                    filename = match[1];
                }
            }
            
            a.download = filename;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);
            
            showNotification('Report downloaded successfully!', 'success');
        } else {
            const error = await response.json();
            showNotification(error.error || 'Failed to download report', 'error');
        }
    } catch (error) {
        console.error('Error downloading report:', error);
        showNotification('Network error. Please try again.', 'error');
    }
}

// Alternative: Direct download from processed data
async function downloadExcelReportDirect() {
    try {
        const response = await fetch('http://localhost:5000/api/download-latest-report', {
            method: 'GET'
        });
        
        if (response.ok) {
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `payroll_report_${new Date().toISOString().split('T')[0]}.xlsx`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);
            
            showNotification('Report downloaded successfully!', 'success');
        } else {
            showNotification('No report available. Please process payroll first.', 'error');
        }
    } catch (error) {
        console.error('Error downloading report:', error);
        showNotification('Network error. Please try again.', 'error');
    }
}

// Employee management
async function loadEmployees() {
    // Mock data for employees
    const employees = [
        { id: 'EMP001', name: 'John Smith', department: 'Production', position: 'Operator', rate: 25, status: 'active' },
        { id: 'EMP002', name: 'Sarah Johnson', department: 'Administration', position: 'Manager', rate: 40, status: 'active' },
        { id: 'EMP003', name: 'Mike Williams', department: 'Management', position: 'Supervisor', rate: 35, status: 'active' },
        { id: 'EMP004', name: 'Emily Brown', department: 'Production', position: 'Technician', rate: 28, status: 'inactive' },
        { id: 'EMP005', name: 'David Miller', department: 'Support', position: 'IT Support', rate: 32, status: 'active' }
    ];
    
    const employeesTable = document.getElementById('employeesTable');
    if (employeesTable) {
        employeesTable.innerHTML = employees.map(emp => `
            <tr>
                <td>${emp.id}</td>
                <td>${emp.name}</td>
                <td>${emp.department}</td>
                <td>${emp.position}</td>
                <td>$${emp.rate}/hr</td>
                <td><span class="status-badge ${emp.status}">${emp.status}</span></td>
                <td>
                    <div class="action-buttons">
                        <button class="action-btn" onclick="editEmployee('${emp.id}')">
                            <i class="fas fa-edit"></i>
                        </button>
                        <button class="action-btn" onclick="deleteEmployee('${emp.id}')">
                            <i class="fas fa-trash"></i>
                        </button>
                    </div>
                </td>
            </tr>
        `).join('');
    }
}

function editEmployee(id) {
    showNotification(`Edit employee ${id} - Feature coming soon!`, 'info');
}

function deleteEmployee(id) {
    if (confirm(`Are you sure you want to delete employee ${id}?`)) {
        showNotification(`Employee ${id} deleted`, 'success');
        // In real implementation, you would call an API here
        // fetch(`/api/employees/${id}`, { method: 'DELETE' })
    }
}

// Report generation
function generateReport() {
    showNotification('Generating PDF report - Feature coming soon!', 'info');
    // Add PDF generation logic here
}

function exportExcel() {
    showNotification('Exporting to Excel - Feature coming soon!', 'info');
    // Add Excel export logic here
}

// Helper function to check backend connectivity
async function checkBackendStatus() {
    try {
        const response = await fetch('http://localhost:5000/api/test', {
            method: 'GET',
            headers: {
                'Accept': 'application/json'
            }
        });
        
        if (response.ok) {
            const data = await response.json();
            console.log('Backend status:', data);
            return true;
        }
        return false;
    } catch (error) {
        console.log('Backend not available:', error.message);
        return false;
    }
}

// Auto-check backend on page load
document.addEventListener('DOMContentLoaded', async function() {
    const isBackendUp = await checkBackendStatus();
    
    if (!isBackendUp) {
        showNotification('Backend server is not running. Some features may not work.', 'error');
        
        // Disable process button or show warning
        const processBtn = document.getElementById('processBtn');
        if (processBtn) {
            processBtn.title = 'Backend server is not available';
            processBtn.style.opacity = '0.7';
        }
    }
});

// Export functions
window.loadEmployees = loadEmployees;
window.editEmployee = editEmployee;
window.deleteEmployee = deleteEmployee;
window.generateReport = generateReport;
window.exportExcel = exportExcel;
window.handleFileUpload = handleFileUpload;
window.downloadExcelReport = downloadExcelReport;
window.downloadExcelReportDirect = downloadExcelReportDirect;