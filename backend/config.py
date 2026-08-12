import os
from pydantic_settings import BaseSettings

# construct the path to the .env file, which is located in the same directory as this config.py file 
env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")

# define the Settings class that will read environment variables from the .env file
class Settings(BaseSettings):
    DATABASE_URL: str
    JWT_SECRET: str
    JWT_ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int
    
    # ── GOOGLE OAUTH ──
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    
    # ── GITHUB OAUTH ──
    GITHUB_CLIENT_ID: str = ""
    GITHUB_CLIENT_SECRET: str = ""
    
    # ── 🟢 MICROSOFT OAUTH VARIABLES ADDED ──
    MICROSOFT_CLIENT_ID: str = ""
    MICROSOFT_CLIENT_SECRET: str = ""
    MICROSOFT_TENANT_ID: str = "common"
    MICROSOFT_REDIRECT_URI: str = "http://localhost:8000/login.html"
    
    # ── TWILIO CONFIGURATION ──
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_PHONE_NUMBER: str = ""
    
    # ── SMTP EMAIL CONFIGURATION ──
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""

    # define the Config class that will specify the path to the .env file and ignore any extra environment variables
    class Config:
        env_file = env_path
        extra = "ignore"

# create an instance of the Settings class
settings = Settings()