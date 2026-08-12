const API_URL = ""; // Relative to origin since frontend is served by FastAPI directly

/**
 * Helper function to retrieve standard authentication headers dynamically.
 */
function getHeaders() {
    const headers = {};
    const token = localStorage.getItem("access_token");
    if (token) {
        headers["Authorization"] = `Bearer ${token}`;
    }
    return headers;
}

/**
 * Universal API Request Wrapper for Monika G Cafe Management System.
 * Handles JSON parsing, URL encoding, and rigid session validation guards.
 */
async function apiRequest(endpoint, method = "GET", body = null) {
    const headers = getHeaders();
    const options = {
        method,
        headers
    };

    // Configure the request payload structural properties dynamically
    if (body) {
        if (body instanceof URLSearchParams || body instanceof FormData) {
            options.body = body;
            // Browser automatically sets correct Content-Type for URLSearchParams/FormData
        } else {
            headers["Content-Type"] = "application/json";
            options.body = JSON.stringify(body);
        }
    }

    try {
        const response = await fetch(`${API_URL}${endpoint}`, options);
        
        // 1. Intercept explicit Authentication Failures
        if (response.status === 401) {
            localStorage.removeItem("access_token");
            
            // Route Guard: Evict user to login page if they aren't already there
            const path = window.location.pathname;
            if (!path.includes("login.html") && !path.includes("register.html")) {
                window.location.href = "login.html";
            }
            return { error: true, unauthenticated: true, detail: "Session expired. Please sign in again." };
        }
        
        // 2. Extract structural JSON data safely without dropping execution flow
        const data = await response.json().catch(() => ({}));
        
        // 3. Handle data validation faults (e.g., 400 Bad Request, 422 Unprocessable Entity)
        if (!response.ok) {
            return { 
                error: true, 
                status: response.status, 
                detail: data.detail || "A database or schema layer error occurred." 
            };
        }
        
        return data;
    } catch (error) {
        console.error("Critical Network Communication Interruption:", error);
        return { 
            error: true, 
            detail: "Unable to communicate with the backend server. Verify it is running." 
        };
    }
}