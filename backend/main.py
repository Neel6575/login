from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime, timedelta
from email.mime.text import MIMEText
import smtplib
import random
import hashlib
import jwt
import uvicorn
import re
import os

# -----------------------------------------------------------------------------
# 🌐 FastAPI App Setup
# -----------------------------------------------------------------------------
app = FastAPI(title="Mobile/Email OTP Auth API")

SECRET_KEY = "a-very-secret-key-that-should-be-changed"
BACKEND_PORT = 8001

# ⚠️ YOUR POSTGRESQL DATABASE URL 
DATABASE_URL = "postgresql://postgres:1234@localhost:5432/mobile_auth" 

# 📧 EMAIL CONFIGURATION 
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USERNAME = "neilluthra862@gmail.com"  # Your sending email
SMTP_PASSWORD = "hiru fdvj nxrh bssg"    # Your Google App Password

# ✅ CORS Configuration: Allows connection from React Frontend
origins = [
    "http://localhost:3000", 
    "http://127.0.0.1:3000",
]
app.add_middleware(
    CORSMiddleware, allow_origins=origins, allow_credentials=True, 
    allow_methods=["*"], allow_headers=["*"],
)

# -----------------------------------------------------------------------------
# 🗄️ Database Setup (SQLAlchemy)
# -----------------------------------------------------------------------------
Base = declarative_base()

class OTP(Base):
    __tablename__ = "otps"
    id = Column(Integer, primary_key=True, index=True)
    mobile = Column(String, index=True) 
    otp = Column(String)
    expires_at = Column(DateTime)
    used = Column(Boolean, default=False) 

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    identifier = Column(String, unique=True, index=True) 
    is_verified = Column(Boolean, default=False)

try:
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    print("✅ Database tables checked/created successfully.")
except Exception as e:
    print(f"FATAL: Database connection/table creation failed. Error: {e}")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# -----------------------------------------------------------------------------
# 🧾 Models & Helpers
# -----------------------------------------------------------------------------
class SendRequest(BaseModel):
    identifier: str 

class SendOTPResponse(BaseModel):
    message: str
    otp_for_demo: str

def is_mobile(identifier: str) -> bool:
    # Allows 10 to 15 digits 
    return bool(re.match(r'^\d{10,15}$', identifier)) 

def is_email_valid(identifier: str) -> bool:
    return bool(re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', identifier))

def generate_otp():
    return str(random.randint(100000, 999999))

def hash_identifier(identifier: str):
    return hashlib.sha256(identifier.encode()).hexdigest()

def log_mobile_otp(mobile: str, otp: str):
    print(f"\n=======================================================")
    print(f"⚠️ MOBILE OTP FOR DEMO (NO SMS SERVICE): {otp}")
    print(f"   (For mobile number: {mobile})")
    print(f"=======================================================\n")
    return True 

def send_email_otp(email: str, otp: str):
    try:
        # CUSTOM MESSAGE TEXT
        email_body = f"Your login verification code is {otp}. It expires in 5 minutes."
        
        msg = MIMEText(email_body)
        msg['Subject'] = "Your One-Time Password (OTP)"
        msg['From'] = SMTP_USERNAME
        msg['To'] = email 
        
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.sendmail(SMTP_USERNAME, email, msg.as_string())
        return True
    except smtplib.SMTPAuthenticationError:
        print(f"❌ ERROR: SMTP Auth Failed. Check App Password.")
        return False
    except Exception as e:
        print(f"❌ ERROR: Failed to send email to {email}. Error: {e}")
        return False


# -----------------------------------------------------------------------------
# 📲 API Endpoints
# -----------------------------------------------------------------------------
@app.post("/send-otp", response_model=SendOTPResponse)
def send_otp(request: SendRequest, db: Session = Depends(get_db)):
    identifier = request.identifier.strip()
    
    is_mobile_req = is_mobile(identifier)
    is_email_req = is_email_valid(identifier)
    
    if not is_mobile_req and not is_email_req:
        raise HTTPException(
            status_code=400, 
            detail="Invalid input. Must be a valid 10-15 digit mobile number (e.g., 8171568296) or a valid email address."
        )

    otp = generate_otp()
    expires_at = datetime.utcnow() + timedelta(minutes=5) 
    
    db.query(OTP).filter(OTP.mobile == identifier).delete()
    
    db_otp = OTP(mobile=identifier, otp=otp, expires_at=expires_at, used=False)
    db.add(db_otp)
    db.commit() 

    demo_otp_message = "OTP processing complete"
    otp_for_demo = "Hidden" 

    if is_mobile_req:
        log_mobile_otp(identifier, otp)
        otp_for_demo = otp 
        demo_otp_message = f"OTP sent! (Demo OTP in terminal)" 
    else: # is_email_req
        sent = send_email_otp(identifier, otp)
        if not sent:
            raise HTTPException(
                status_code=500, 
                detail="Email sending failed. Please check backend SMTP configuration (App Password)."
            )
        otp_for_demo = "Email Sent"
        demo_otp_message = "OTP sent! Check your email inbox." 

    return {"message": demo_otp_message, "otp_for_demo": otp_for_demo}


class VerifyRequest(BaseModel):
    identifier: str 
    otp: str

class VerifyOTPResponse(BaseModel):
    message: str
    token: str
    identifier: str

@app.post("/verify-otp", response_model=VerifyOTPResponse)
def verify_otp(request: VerifyRequest, db: Session = Depends(get_db)):
    identifier = request.identifier.strip()
    otp = request.otp.strip()

    db_otp = db.query(OTP).filter(
        OTP.mobile == identifier, 
        OTP.otp == otp,
        OTP.used == False
    ).first()
    
    if not db_otp:
        raise HTTPException(status_code=400, detail="Invalid OTP or OTP already used")

    if datetime.utcnow() > db_otp.expires_at:
        db_otp.used = True
        db.commit()
        raise HTTPException(status_code=400, detail="OTP expired")

    db_otp.used = True
    
    hashed_identifier = hash_identifier(identifier)
    user = db.query(User).filter(User.identifier == hashed_identifier).first()
    
    if not user:
        user = User(identifier=hashed_identifier, is_verified=True)
        db.add(user)
    elif not user.is_verified:
        user.is_verified = True
    
    db.commit() 

    access_token = jwt.encode(
        {"sub": identifier, "user_id": user.id, "exp": (datetime.utcnow() + timedelta(minutes=30)).timestamp()}, 
        SECRET_KEY, 
        algorithm="HS256"
    )

    return {
        "message": "OTP verified successfully",
        "token": access_token,
        "identifier": identifier,
    }

if __name__ == "__main__":
    # HOSTING CONFIGURATION
    uvicorn.run(app, host="127.0.0.1", port=BACKEND_PORT)
