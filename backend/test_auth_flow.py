import httpx
import time

BASE_URL = "http://127.0.0.1:8001"

def run_tests():
    print("Starting backend auth flow verification tests...")
    
    # 1. Test register
    register_payload = {
        "first_name": "Test",
        "last_name": "User",
        "email": "testuser_unique@example.com",
        "password": "testpassword123",
        "role_id": 4
    }
    
    with httpx.Client() as client:
        # Check register
        resp = client.post(f"{BASE_URL}/auth/register", json=register_payload)
        print(f"Register status: {resp.status_code}")
        if resp.status_code in [200, 400]: # 400 is fine if already registered from previous run
            print(f"Register response: {resp.json()}")
        else:
            print(f"Register FAILED: {resp.text}")
            return

        # 2. Test password login
        login_data = {
            "username": "testuser_unique@example.com",
            "password": "testpassword123"
        }
        resp = client.post(f"{BASE_URL}/auth/login", data=login_data)
        print(f"Login status: {resp.status_code}")
        if resp.status_code == 200:
            token = resp.json()["access_token"]
            print(f"Login SUCCESS. Access token issued.")
        else:
            print(f"Login FAILED: {resp.text}")
            return

        # 3. Test send OTP
        otp_email = "testotpuser@example.com"
        resp = client.post(f"{BASE_URL}/auth/send-otp", json={"email": otp_email})
        print(f"Send OTP status: {resp.status_code}")
        if resp.status_code == 200:
            print(f"Send OTP SUCCESS.")
        else:
            print(f"Send OTP FAILED: {resp.text}")
            return

        # Fetch the generated OTP code from the database to verify it
        import sqlalchemy
        engine = sqlalchemy.create_engine('mysql+pymysql://root:Madhan123@localhost:3306/monika_cafe_db')
        conn = engine.connect()
        result = conn.execute(sqlalchemy.text(
            "SELECT otp_code FROM otp_verifications WHERE email = :email ORDER BY created_at DESC LIMIT 1"
        ), {"email": otp_email}).fetchone()
        conn.close()

        if not result:
            print("Failed to retrieve OTP from database.")
            return
        
        otp_code = result[0]
        print(f"Retrieved generated OTP from DB: {otp_code}")

        # 4. Test verify OTP (with auto-registration)
        verify_payload = {
            "email": otp_email,
            "otp_code": otp_code
        }
        resp = client.post(f"{BASE_URL}/auth/verify-otp", json=verify_payload)
        print(f"Verify OTP status: {resp.status_code}")
        if resp.status_code == 200:
            print(f"Verify OTP SUCCESS. User auto-registered and access token issued: {resp.json()}")
        else:
            print(f"Verify OTP FAILED: {resp.text}")
            return

        # 5. Test Google login (using mock token)
        google_payload = {
            "token": "mock_google_token_monikatest"
        }
        resp = client.post(f"{BASE_URL}/auth/google-login", json=google_payload)
        print(f"Google mock login status: {resp.status_code}")
        if resp.status_code == 200:
            print(f"Google mock login SUCCESS: {resp.json()}")
        else:
            print(f"Google mock login FAILED: {resp.text}")
            return

if __name__ == "__main__":
    run_tests()
