from fastapi import FastAPI, APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from datetime import datetime, timedelta, timezone
from typing import List

from models import (
    User, UserCreate, OTPRequest, OTPVerify, OTPResponse, 
    UserRegistration, AuthResponse, Payment, PaymentCreate
)
from auth_utils import (
    create_access_token, create_refresh_token, verify_token,
    get_current_user, generate_otp
)
from pdf_utils import generate_receipt_pdf

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ==================== AUTHENTICATION ENDPOINTS ====================

@api_router.post("/auth/send-otp", response_model=OTPResponse)
async def send_otp(request: OTPRequest):
    """Send OTP to phone number and check if user exists"""
    try:
        # Check if user exists
        existing_user = await db.users.find_one({"phone": request.phone, "role": request.role}, {"_id": 0})
        
        # Generate OTP
        otp_code = generate_otp()
        
        # Store OTP in database
        otp_data = {
            "phone": request.phone,
            "otp": otp_code,
            "role": request.role,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(),
            "verified": False
        }
        
        # Delete old OTPs for this phone
        await db.otps.delete_many({"phone": request.phone, "role": request.role})
        
        # Insert new OTP
        await db.otps.insert_one(otp_data)
        
        # Mock OTP sending (log to console)
        logger.info(f"📱 OTP for {request.phone}: {otp_code}")
        print(f"\n{'='*50}")
        print(f"📱 OTP SENT TO: {request.phone}")
        print(f"🔐 OTP CODE: {otp_code}")
        print(f"⏰ Valid for 10 minutes")
        print(f"{'='*50}\n")
        
        return OTPResponse(
            message="OTP sent successfully",
            user_exists=existing_user is not None,
            phone=request.phone,
            requires_registration=existing_user is None
        )
    except Exception as e:
        logger.error(f"Error sending OTP: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to send OTP: {str(e)}")


@api_router.post("/auth/verify-otp")
async def verify_otp(request: OTPVerify):
    """Verify OTP and return user info"""
    try:
        # Find OTP
        otp_record = await db.otps.find_one({
            "phone": request.phone,
            "role": request.role,
            "otp": request.otp,
            "verified": False
        }, {"_id": 0})
        
        if not otp_record:
            raise HTTPException(status_code=400, detail="Invalid or expired OTP")
        
        # Check if OTP is expired
        expires_at = datetime.fromisoformat(otp_record['expires_at'])
        if datetime.now(timezone.utc) > expires_at:
            raise HTTPException(status_code=400, detail="OTP has expired")
        
        # Mark OTP as verified
        await db.otps.update_one(
            {"phone": request.phone, "role": request.role, "otp": request.otp},
            {"$set": {"verified": True}}
        )
        
        # Check if user exists
        user = await db.users.find_one({"phone": request.phone, "role": request.role}, {"_id": 0})
        
        if user:
            # Existing user - auto login
            # Update last login
            await db.users.update_one(
                {"phone": request.phone, "role": request.role},
                {"$set": {"last_login": datetime.now(timezone.utc).isoformat()}}
            )
            
            # Convert ISO strings back to datetime
            if isinstance(user['created_at'], str):
                user['created_at'] = datetime.fromisoformat(user['created_at'])
            if user.get('last_login') and isinstance(user['last_login'], str):
                user['last_login'] = datetime.fromisoformat(user['last_login'])
            
            user_obj = User(**user)
            
            # Generate tokens
            access_token = create_access_token(data={"sub": user['phone'], "role": user['role'], "user_id": user['id']})
            refresh_token = create_refresh_token(data={"sub": user['phone'], "role": user['role'], "user_id": user['id']})
            
            return AuthResponse(
                access_token=access_token,
                refresh_token=refresh_token,
                user=user_obj
            )
        else:
            # New user - requires registration
            return {
                "message": "OTP verified. Please complete registration.",
                "requires_registration": True,
                "phone": request.phone
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error verifying OTP: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to verify OTP: {str(e)}")


@api_router.post("/auth/register", response_model=AuthResponse)
async def register_user(registration: UserRegistration):
    """Register a new user after OTP verification"""
    try:
        # Verify that OTP was verified for this phone
        verified_otp = await db.otps.find_one({
            "phone": registration.phone,
            "role": registration.role,
            "verified": True
        }, {"_id": 0})
        
        if not verified_otp:
            raise HTTPException(status_code=400, detail="Please verify OTP first")
        
        # Check if user already exists
        existing_user = await db.users.find_one({"phone": registration.phone, "role": registration.role}, {"_id": 0})
        if existing_user:
            raise HTTPException(status_code=400, detail="User already exists")
        
        # Create new user
        user_obj = User(
            phone=registration.phone,
            name=registration.name,
            role=registration.role,
            last_login=datetime.now(timezone.utc)
        )
        
        # Save to database
        user_dict = user_obj.model_dump()
        user_dict['created_at'] = user_dict['created_at'].isoformat()
        user_dict['last_login'] = user_dict['last_login'].isoformat()
        
        await db.users.insert_one(user_dict)
        
        # Generate tokens
        access_token = create_access_token(data={"sub": user_obj.phone, "role": user_obj.role, "user_id": user_obj.id})
        refresh_token = create_refresh_token(data={"sub": user_obj.phone, "role": user_obj.role, "user_id": user_obj.id})
        
        logger.info(f"New user registered: {user_obj.name} ({user_obj.phone})")
        
        return AuthResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            user=user_obj
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error registering user: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to register user: {str(e)}")


@api_router.post("/auth/refresh")
async def refresh_access_token(refresh_token: str):
    """Refresh access token using refresh token"""
    try:
        payload = verify_token(refresh_token, "refresh")
        
        # Generate new access token
        access_token = create_access_token(data={
            "sub": payload["sub"],
            "role": payload["role"],
            "user_id": payload["user_id"]
        })
        
        return {
            "access_token": access_token,
            "token_type": "bearer"
        }
    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid refresh token")


@api_router.get("/auth/me", response_model=User)
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    """Get current authenticated user information"""
    try:
        user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Convert ISO strings back to datetime
        if isinstance(user['created_at'], str):
            user['created_at'] = datetime.fromisoformat(user['created_at'])
        if user.get('last_login') and isinstance(user['last_login'], str):
            user['last_login'] = datetime.fromisoformat(user['last_login'])
        
        return User(**user)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user info: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get user information")


# ==================== PAYMENT ENDPOINTS ====================

@api_router.post("/payments", response_model=Payment)
async def create_payment(payment: PaymentCreate, current_user: dict = Depends(get_current_user)):
    """Create a new payment (Chairman only)"""
    try:
        # Check if user is chairman
        if current_user.get("role") != "chairman":
            raise HTTPException(status_code=403, detail="Only chairman can create payments")
        
        # Get user details
        user = await db.users.find_one({"id": payment.user_id}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Create payment
        payment_obj = Payment(
            user_id=payment.user_id,
            user_name=user['name'],
            user_phone=user['phone'],
            amount=payment.amount,
            description=payment.description,
            payment_type=payment.payment_type
        )
        
        # Save to database
        payment_dict = payment_obj.model_dump()
        payment_dict['payment_date'] = payment_dict['payment_date'].isoformat()
        
        await db.payments.insert_one(payment_dict)
        
        logger.info(f"Payment created: ₹{payment.amount} for {user['name']}")
        
        return payment_obj
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating payment: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create payment: {str(e)}")


@api_router.get("/payments", response_model=List[Payment])
async def get_payments(current_user: dict = Depends(get_current_user)):
    """Get payments - all for chairman, own for residents"""
    try:
        if current_user.get("role") == "chairman":
            # Chairman sees all payments
            payments = await db.payments.find({}, {"_id": 0}).sort("payment_date", -1).to_list(1000)
        else:
            # Residents see only their own payments
            payments = await db.payments.find({"user_id": current_user["user_id"]}, {"_id": 0}).sort("payment_date", -1).to_list(1000)
        
        # Convert ISO strings back to datetime
        for payment in payments:
            if isinstance(payment['payment_date'], str):
                payment['payment_date'] = datetime.fromisoformat(payment['payment_date'])
        
        return payments
        
    except Exception as e:
        logger.error(f"Error getting payments: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get payments")


@api_router.get("/payments/{payment_id}/receipt")
async def download_receipt(payment_id: str, current_user: dict = Depends(get_current_user)):
    """Download PDF receipt for a payment"""
    try:
        # Get payment
        payment = await db.payments.find_one({"id": payment_id}, {"_id": 0})
        if not payment:
            raise HTTPException(status_code=404, detail="Payment not found")
        
        # Check authorization
        if current_user.get("role") != "chairman" and payment["user_id"] != current_user["user_id"]:
            raise HTTPException(status_code=403, detail="Not authorized to view this receipt")
        
        # Convert ISO string back to datetime
        if isinstance(payment['payment_date'], str):
            payment['payment_date'] = datetime.fromisoformat(payment['payment_date'])
        
        # Generate PDF
        pdf_buffer = generate_receipt_pdf(payment)
        
        # Return as downloadable file
        filename = f"receipt_{payment_id[:8]}.pdf"
        return StreamingResponse(
            pdf_buffer,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating receipt: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to generate receipt")


@api_router.get("/users", response_model=List[User])
async def get_all_users(current_user: dict = Depends(get_current_user)):
    """Get all users (Chairman only)"""
    try:
        # Check if user is chairman
        if current_user.get("role") != "chairman":
            raise HTTPException(status_code=403, detail="Only chairman can view all users")
        
        users = await db.users.find({}, {"_id": 0}).to_list(1000)
        
        # Convert ISO strings back to datetime
        for user in users:
            if isinstance(user['created_at'], str):
                user['created_at'] = datetime.fromisoformat(user['created_at'])
            if user.get('last_login') and isinstance(user['last_login'], str):
                user['last_login'] = datetime.fromisoformat(user['last_login'])
        
        return users
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting users: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get users")


# ==================== GENERAL ENDPOINTS ====================

@api_router.get("/")
async def root():
    return {"message": "Society Management API v1.0"}


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()