import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse

# Importing Database and Models
from backend.database import engine, Base  
from backend import models                 

# Importing Modular Routers
from backend.routers import (
    auth, menu, orders, billing, inventory, 
    employees, customer, reservation, feedback, reports
)

# 1. Create the database tables automatically on startup
Base.metadata.create_all(bind=engine)

# 2. Initialize the FastAPI Core System Application
app = FastAPI(
    title="Monika G Cafe Management System API",
    description="Backend services and data pipelines for Monika G Cafe operations.",
    version="1.0.0"
)

# 3. Add CORS Middleware Strategy Framework
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # local environment testing-ku standard, update to production domains if deployed live
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 4. Include Application Modular Routers 
app.include_router(auth.router)
app.include_router(menu.router)
app.include_router(orders.router)
app.include_router(billing.router)
app.include_router(inventory.router)
app.include_router(employees.router)
app.include_router(customer.router)
app.include_router(reservation.router)
app.include_router(feedback.router)
app.include_router(reports.router)

# 5. Static Files Deployment & Client Routing Configurations 
frontend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "frontend"))

if os.path.exists(frontend_path):
    # Macha, Root URL trigger direct redirection safely before mounting everything
    @app.get("/")
    def read_root():
        return RedirectResponse(url="/login.html")
        
    # Mounting static framework architecture safely as fallback 
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="static")
else:
    # Diagnostic alert if path structure misses matching tracking variables
    @app.get("/")
    def read_root():
        return {
            "status": "online",
            "message": "API routers are fully functional. Static frontend directory not found at target path location."
        }