// Dashboard JavaScript

async function loadDashboardStats() {
    try {
        const response = await fetch('http://localhost:5000/dashboard/stats');
        const stats = await response.json();
        
        const statsContainer = document.getElementById('statsContainer');
        if (statsContainer) {
            statsContainer.innerHTML = `
                <div class="stat-card">
                    <div class="stat-icon employees">👥</div>
                    <div class="stat-info">
                        <h3>Total Employees</h3>
                        <p class="stat-number">${stats.total_employees}</p>
                        <div class="stat-change positive">
                            <i class="fas fa-arrow-up"></i> 5% from last month
                        </div>
                    </div>
                </div>
                <div class="stat-card">
                    <div class="stat-icon active">✅</div>
                    <div class="stat-info">
                        <h3>Active Employees</h3>
                        <p class="stat-number">${stats.active_employees}</p>
                        <div class="stat-change positive">
                            <i class="fas fa-arrow-up"></i> 2% from last month
                        </div>
                    </div>
                </div>
                <div class="stat-card">
                    <div class="stat-icon payroll">💰</div>
                    <div class="stat-info">
                        <h3>Monthly Payroll</h3>
                        <p class="stat-number">$${stats.monthly_payroll.toLocaleString()}</p>
                        <div class="stat-change positive">
                            <i class="fas fa-arrow-up"></i> 8% from last month
                        </div>
                    </div>
                </div>
                <div class="stat-card">
                    <div class="stat-icon attendance">📊</div>
                    <div class="stat-info">
                        <h3>Attendance Rate</h3>
                        <p class="stat-number">${stats.attendance_rate}%</p>
                        <div class="stat-change negative">
                            <i class="fas fa-arrow-down"></i> 1% from last month
                        </div>
                    </div>
                </div>
            `;
        }
    } catch (error) {
        console.error('Error loading dashboard stats:', error);
        showNotification('Failed to load dashboard statistics', 'error');
    }
}

function loadRecentActivity() {
    const activities = [
        {
            type: 'payroll',
            message: 'December 2023 payroll processed successfully',
            time: '2 hours ago'
        },
        {
            type: 'employee',
            message: 'New employee "John Smith" registered',
            time: '1 day ago'
        },
        {
            type: 'system',
            message: 'System backup completed successfully',
            time: '2 days ago'
        },
        {
            type: 'payroll',
            message: 'November 2023 reports generated',
            time: '3 days ago'
        }
    ];
    
    const activityList = document.getElementById('activityList');
    if (activityList) {
        activityList.innerHTML = activities.map(activity => `
            <div class="activity-item">
                <span class="activity-badge ${activity.type}">${activity.type}</span>
                <p>${activity.message}</p>
                <span class="activity-time">${activity.time}</span>
            </div>
        `).join('');
    }
}

// Initialize charts for reports
function loadReports() {
    // Payroll Trend Chart
    const payrollCtx = document.getElementById('payrollChart');
    if (payrollCtx) {
        new Chart(payrollCtx.getContext('2d'), {
            type: 'line',
            data: {
                labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
                datasets: [{
                    label: 'Monthly Payroll',
                    data: [1200000, 1250000, 1220000, 1300000, 1280000, 1350000],
                    borderColor: '#667eea',
                    backgroundColor: 'rgba(102, 126, 234, 0.1)',
                    fill: true,
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        display: false
                    }
                }
            }
        });
    }
    
    // Department Distribution Chart
    const deptCtx = document.getElementById('departmentChart');
    if (deptCtx) {
        new Chart(deptCtx.getContext('2d'), {
            type: 'doughnut',
            data: {
                labels: ['Production', 'Administration', 'Management', 'Support'],
                datasets: [{
                    data: [45, 25, 15, 15],
                    backgroundColor: [
                        '#667eea',
                        '#764ba2',
                        '#2ecc71',
                        '#f39c12'
                    ]
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: 'bottom'
                    }
                }
            }
        });
    }
    
    // Attendance Chart
    const attendanceCtx = document.getElementById('attendanceChart');
    if (attendanceCtx) {
        new Chart(attendanceCtx.getContext('2d'), {
            type: 'bar',
            data: {
                labels: ['Week 1', 'Week 2', 'Week 3', 'Week 4'],
                datasets: [{
                    label: 'Attendance Rate',
                    data: [92, 95, 94, 96],
                    backgroundColor: '#2ecc71',
                    borderRadius: 6
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        display: false
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 100
                    }
                }
            }
        });
    }
}

// Export functions
window.loadDashboardStats = loadDashboardStats;
window.loadReports = loadReports;