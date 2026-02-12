// Login page JavaScript

// Check if user is already logged in
document.addEventListener('DOMContentLoaded', async function() {
    try {
        const response = await fetch('/api/current-user');
        const userData = await response.json();
        
        if (userData.authenticated) {
            // User is already logged in, redirect to dashboard
            window.location.href = 'index.html';
        }
    } catch (error) {
        console.log('Not logged in or server not reachable');
    }
});