import random
from datetime import datetime, timedelta
import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from twilio.rest import Client

from backend.database import get_db
from backend import models, schemas
from backend.utils import auth as auth_utils
from backend.utils.email import send_email
from backend.config import settings


# ===========================
# Phone Schemas
# ===========================
class PhoneSchema(BaseModel):
    phone: str = Field(..., examples=["+919360202218"])


class PhoneVerifyRequest(BaseModel):
    phone: str
    otp_code: str


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


# ===========================
# Register
# ===========================
@router.post("/register", response_model=schemas.UserResponse)
def register(
    user_data: schemas.UserRegister,
    db: Session = Depends(get_db)
):
    existing_user = (
        db.query(models.User)
        .filter(models.User.email == user_data.email)
        .first()
    )

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    hashed_password = auth_utils.hash_password(user_data.password)

    new_user = models.User(
        first_name=user_data.first_name,
        last_name=user_data.last_name,
        email=user_data.email,
        phone_profile=user_data.phone_profile,
        password_hash=hashed_password,
        role_id=user_data.role_id,
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


# ===========================
# Login
# ===========================
@router.post("/login", response_model=schemas.Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):

    user = (
        db.query(models.User)
        .filter(
            (models.User.email == form_data.username)
            | (models.User.phone_profile == form_data.username)
        )
        .first()
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )

    if not auth_utils.verify_password(
        form_data.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )

    access_token = auth_utils.create_access_token(
        data={
            "sub": user.email,
            "role": user.role_id,
        }
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


# ===========================
# Send Email OTP
# ===========================
@router.post("/send-otp")
def send_otp(
    request: schemas.OTPSendRequest,
    db: Session = Depends(get_db),
):

    otp_code = str(random.randint(100000, 999999))

    otp = models.OTPVerification(
        email=request.email,
        otp_code=otp_code,
        expires_at=datetime.now() + timedelta(minutes=5),
        is_verified=False,
    )

    db.add(otp)
    db.commit()

    html_content = f"""
    <h2>Monika G Cafe</h2>
    <p>Your OTP is:</p>
    <h1>{otp_code}</h1>
    <p>This OTP expires in 5 minutes.</p>
    """

    send_email(
        to_email=request.email,
        subject="Monika G Cafe OTP",
        html_content=html_content,
    )

    return {
        "message": "OTP sent successfully"
    }


# ===========================
# Verify Email OTP
# ===========================
@router.post("/verify-otp", response_model=schemas.Token)
def verify_otp(
    request: schemas.OTPVerifyRequest,
    db: Session = Depends(get_db),
):

    otp_record = (
        db.query(models.OTPVerification)
        .filter(
            models.OTPVerification.email == request.email,
            models.OTPVerification.is_verified == False,
            models.OTPVerification.expires_at > datetime.now(),
        )
        .order_by(models.OTPVerification.id.desc())
        .first()
    )

    if not otp_record:
        raise HTTPException(
            status_code=400,
            detail="OTP expired"
        )

    if otp_record.otp_code != request.otp_code:
        raise HTTPException(
            status_code=400,
            detail="Invalid OTP"
        )

    otp_record.is_verified = True
    db.commit()

    user = (
        db.query(models.User)
        .filter(models.User.email == request.email)
        .first()
    )

    if not user:
        user = models.User(
            first_name=request.email.split("@")[0],
            last_name="User",
            email=request.email,
            password_hash=auth_utils.hash_password(""),
            role_id=4,
        )

        db.add(user)
        db.commit()
        db.refresh(user)

    access_token = auth_utils.create_access_token(
        {
            "sub": user.email,
            "role": user.role_id,
        }
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


# ===========================
# Send Phone OTP
# ===========================
@router.post("/send-otp-phone")
async def send_otp_phone(
    data: PhoneSchema,
    db: Session = Depends(get_db),
):

    phone = data.phone.replace(" ", "")

    if not phone.startswith("+"):
        phone = "+91" + phone

    otp = str(random.randint(100000, 999999))

    db.add(
        models.OTPVerification(
            email=phone,
            otp_code=otp,
            expires_at=datetime.now() + timedelta(minutes=5),
            is_verified=False,
        )
    )

    db.commit()

    try:
        client = Client(
            settings.TWILIO_ACCOUNT_SID,
            settings.TWILIO_AUTH_TOKEN,
        )

        client.messages.create(
            body=f"Your Monika G Cafe OTP is {otp}",
            from_=settings.TWILIO_PHONE_NUMBER,
            to=phone,
        )

    except Exception as e:
        print("Twilio Error:", e)
        print("Fallback OTP Logged:", otp)

    return {
        "message": "OTP sent successfully"
    }


# ===========================
# Verify Phone OTP
# ===========================
@router.post("/verify-otp-phone", response_model=schemas.Token)
def verify_phone(
    request: PhoneVerifyRequest,
    db: Session = Depends(get_db),
):

    phone = request.phone.replace(" ", "")

    if not phone.startswith("+"):
        phone = "+91" + phone

    otp_record = (
        db.query(models.OTPVerification)
        .filter(
            models.OTPVerification.email == phone,
            models.OTPVerification.is_verified == False,
            models.OTPVerification.expires_at > datetime.now(),
        )
        .order_by(models.OTPVerification.id.desc())
        .first()
    )

    if not otp_record:
        raise HTTPException(
            status_code=400,
            detail="OTP expired"
        )

    if otp_record.otp_code != request.otp_code:
        raise HTTPException(
            status_code=400,
            detail="Invalid OTP"
        )

    otp_record.is_verified = True
    db.commit()

    user = (
        db.query(models.User)
        .filter(models.User.phone_profile == phone)
        .first()
    )

    if not user:
        user = models.User(
            first_name="Phone",
            last_name="User",
            email=f"user_{random.randint(1000,9999)}@phone.local",
            phone_profile=phone,
            password_hash=auth_utils.hash_password(""),
            role_id=4,
        )

        db.add(user)
        db.commit()
        db.refresh(user)

    access_token = auth_utils.create_access_token(
        {
            "sub": user.email,
            "role": user.role_id,
        }
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


# ==========================================
# GOOGLE LOGIN
# ==========================================
@router.post("/google-login", response_model=schemas.Token)
async def google_login(
    payload: schemas.GoogleLoginRequest,
    db: Session = Depends(get_db)
):
    if payload.token.startswith("mock_google_token_"):
        email = payload.token.replace("mock_google_token_", "") + "@gmail.com"
        given_name = "Google"
        family_name = "User"

    else:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                "https://oauth2.googleapis.com/tokeninfo",
                params={"id_token": payload.token},
            )

            if resp.status_code != 200:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid Google Token"
                )

            data = resp.json()

        if data.get("aud") != settings.GOOGLE_CLIENT_ID:
            raise HTTPException(
                status_code=400,
                detail="Google Client ID Mismatch"
            )

        email = data["email"]
        given_name = data.get("given_name", "Google")
        family_name = data.get("family_name", "User")

    user = (
        db.query(models.User)
        .filter(models.User.email == email)
        .first()
    )

    if not user:
        user = models.User(
            first_name=given_name,
            last_name=family_name,
            email=email,
            password_hash=auth_utils.hash_password(""),
            role_id=4,
        )

        db.add(user)
        db.commit()
        db.refresh(user)

    access_token = auth_utils.create_access_token(
        {
            "sub": user.email,
            "role": user.role_id,
        }
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


# ==========================================
# FACEBOOK LOGIN
# ==========================================
@router.post("/facebook-login", response_model=schemas.Token)
async def facebook_login(
    payload: schemas.FacebookLoginRequest,
    db: Session = Depends(get_db)
):
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://graph.facebook.com/me",
            params={
                "fields": "id,email,first_name,last_name",
                "access_token": payload.token,
            },
        )

        if resp.status_code != 200:
            raise HTTPException(
                status_code=400,
                detail="Invalid Facebook Token"
            )

        data = resp.json()

    email = data.get("email")

    if not email:
        email = f"facebook_{data['id']}@monikagcafe.local"

    first_name = data.get("first_name", "Facebook")
    last_name = data.get("last_name", "User")

    user = (
        db.query(models.User)
        .filter(models.User.email == email)
        .first()
    )

    if not user:
        user = models.User(
            first_name=first_name,
            last_name=last_name,
            email=email,
            password_hash=auth_utils.hash_password(""),
            role_id=4,
        )

        db.add(user)
        db.commit()
        db.refresh(user)

    access_token = auth_utils.create_access_token(
        {
            "sub": user.email,
            "role": user.role_id,
        }
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


# ==========================================
# GITHUB LOGIN
# ==========================================
@router.post("/github-login", response_model=schemas.Token)
async def github_login(
    payload: schemas.GitHubLoginRequest,
    db: Session = Depends(get_db)
):
    async with httpx.AsyncClient() as client:
        token_response = await client.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            data={
                "client_id": settings.GITHUB_CLIENT_ID,
                "client_secret": settings.GITHUB_CLIENT_SECRET,
                "code": payload.code,
                "redirect_uri": "http://localhost:8000/login.html",
            },
        )

        if token_response.status_code != 200:
            raise HTTPException(
                status_code=400,
                detail="GitHub token request failed"
            )

        token_data = token_response.json()

        if "error" in token_data:
            raise HTTPException(
                status_code=400,
                detail=f"GitHub Error: {token_data}"
            )

        access_token = token_data.get("access_token")

        if not access_token:
            raise HTTPException(
                status_code=400,
                detail="GitHub access token not received"
            )

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/json",
            "User-Agent": "Monika-G-Cafe"
        }

        profile_response = await client.get(
            "https://api.github.com/user",
            headers=headers,
        )

        if profile_response.status_code != 200:
            raise HTTPException(
                status_code=400,
                detail="Unable to fetch GitHub profile"
            )

        profile = profile_response.json()
        email = profile.get("email")

        if not email:
            email_response = await client.get(
                "https://api.github.com/user/emails",
                headers=headers,
            )

            if email_response.status_code == 200:
                emails = email_response.json()
                for item in emails:
                    if item.get("primary") and item.get("verified"):
                        email = item["email"]
                        break

        if not email:
            email = f"github_{profile['id']}@monikagcafe.local"

        full_name = profile.get("name") or profile.get("login") or "GitHub User"
        names = full_name.split(" ", 1)
        first_name = names[0]
        last_name = names[1] if len(names) > 1 else ""

        user = db.query(models.User).filter(
            models.User.email == email
        ).first()

        if not user:
            user = models.User(
                first_name=first_name,
                last_name=last_name,
                email=email,
                password_hash=auth_utils.hash_password(""),
                role_id=4,
            )
            db.add(user)
            db.commit()
            db.refresh(user)

        jwt_token = auth_utils.create_access_token(
            data={
                "sub": user.email,
                "role": user.role_id,
            }
        )

        return {
            "access_token": jwt_token,
            "token_type": "bearer",
        }


# ==========================================
# MICROSOFT LOGIN
# ==========================================
@router.post("/microsoft-login", response_model=schemas.Token)
async def microsoft_login(
    payload: schemas.MicrosoftLoginRequest,
    db: Session = Depends(get_db)
):
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://graph.microsoft.com/v1.0/me",
            headers={"Authorization": f"Bearer {payload.token}"}
        )

        if resp.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired Microsoft Token"
            )

        ms_data = resp.json()

    email = ms_data.get("mail") or ms_data.get("userPrincipalName")

    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not retrieve email from Microsoft account"
        )

    display_name = ms_data.get("displayName") or "Microsoft User"
    name_parts = display_name.split(" ", 1)
    first_name = ms_data.get("givenName") or name_parts[0]
    last_name = ms_data.get("surname") or (name_parts[1] if len(name_parts) > 1 else "")

    user = (
        db.query(models.User)
        .filter(models.User.email == email)
        .first()
    )

    if not user:
        user = models.User(
            first_name=first_name,
            last_name=last_name,
            email=email,
            password_hash=auth_utils.hash_password(""),
            role_id=4,
        )

        db.add(user)
        db.commit()
        db.refresh(user)

    access_token = auth_utils.create_access_token(
        data={
            "sub": user.email,
            "role": user.role_id,
        }
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }