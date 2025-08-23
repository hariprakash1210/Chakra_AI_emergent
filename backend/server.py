from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, date, time
import bcrypt
import jwt
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError
from emergentintegrations.payments.stripe.checkout import StripeCheckout, CheckoutSessionResponse, CheckoutStatusResponse, CheckoutSessionRequest

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT and Security
JWT_SECRET = os.environ.get('JWT_SECRET', 'your-secret-key-change-in-production')
JWT_ALGORITHM = 'HS256'
security = HTTPBearer()

# Stripe setup
stripe_api_key = os.environ.get('STRIPE_API_KEY')

# Subscription packages
SUBSCRIPTION_PACKAGES = {
    "free": {"name": "Free", "price": 0.0, "features": ["5 reminders/month", "Basic dashboard"]},
    "pro": {"name": "Pro", "price": 9.99, "features": ["Unlimited reminders", "Advanced analytics", "Priority support"]}
}

# Create the main app
app = FastAPI(title="Chakra AI", description="Task and Reminder Management API")

# Create API router
api_router = APIRouter(prefix="/api")

# Helper functions
def prepare_for_mongo(data):
    """Convert date/time objects to ISO strings for MongoDB storage"""
    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, datetime):
                data[key] = value.isoformat()
            elif isinstance(value, date):
                data[key] = value.isoformat()
            elif isinstance(value, time):
                data[key] = value.strftime('%H:%M:%S')
    return data

def parse_from_mongo(item):
    """Parse ISO strings back to date/time objects from MongoDB"""
    if isinstance(item, dict):
        # Remove MongoDB _id field
        if '_id' in item:
            del item['_id']
            
        for key, value in item.items():
            if key.endswith('_at') and isinstance(value, str):
                try:
                    item[key] = datetime.fromisoformat(value)
                except:
                    pass
    return item

def hash_password(password: str) -> str:
    """Hash password using bcrypt"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    """Verify password against hash"""
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_jwt_token(user_id: str, email: str) -> str:
    """Create JWT token"""
    payload = {
        'user_id': user_id,
        'email': email,
        'exp': datetime.now(timezone.utc).timestamp() + 86400 * 7  # 7 days
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Get current authenticated user"""
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user = await db.users.find_one({"id": payload['user_id']})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        
        # Remove MongoDB _id field and ensure password_hash is present
        if '_id' in user:
            del user['_id']
        if 'password_hash' not in user:
            user['password_hash'] = ''  # Add empty password_hash for model validation
            
        return User(**user)
    except ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

# Pydantic Models
class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    phone: str
    name: str
    password_hash: str = Field(exclude=True)
    plan: str = Field(default="free")
    timezone: str = Field(default="UTC")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserCreate(BaseModel):
    email: EmailStr
    phone: str
    name: str
    password: str
    timezone: str = Field(default="UTC")

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    phone: str
    name: str
    plan: str
    timezone: str
    created_at: datetime

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

class Task(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    title: str
    description: Optional[str] = None
    due_date: Optional[datetime] = None
    status: str = Field(default="pending")  # pending, completed, cancelled
    completed_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    due_date: Optional[datetime] = None

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    due_date: Optional[datetime] = None
    status: Optional[str] = None

class Reminder(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    title: str
    description: Optional[str] = None
    remind_at: datetime
    status: str = Field(default="pending")  # pending, sent, cancelled
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ReminderCreate(BaseModel):
    title: str
    description: Optional[str] = None
    remind_at: datetime

class PaymentTransaction(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    user_id: Optional[str] = None
    amount: float
    currency: str
    status: str = "pending"  # pending, completed, failed, expired
    payment_status: str = "unpaid"  # unpaid, paid, failed
    metadata: Optional[Dict[str, Any]] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class CheckoutRequest(BaseModel):
    package_id: str
    origin_url: str

class Testimonial(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_name: str
    content: str
    rating: int = Field(ge=1, le=5)
    featured: bool = Field(default=False)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Advertisement(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    content: str
    image_url: Optional[str] = None
    link_url: Optional[str] = None
    active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class DashboardStats(BaseModel):
    total_reminders: int
    total_tasks: int
    completed_tasks_7_days: int
    completed_tasks_30_days: int
    pending_tasks: int
    upcoming_reminders: List[Reminder]

# Authentication endpoints
@api_router.post("/auth/signup", response_model=TokenResponse)
async def signup(user_data: UserCreate):
    # Check if user already exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="User already exists")
    
    # Create new user
    password_hash = hash_password(user_data.password)
    user = User(
        email=user_data.email,
        phone=user_data.phone,
        name=user_data.name,
        password_hash=password_hash,
        timezone=user_data.timezone
    )
    
    user_dict = prepare_for_mongo(user.dict(exclude_unset=True))
    # Manually add password_hash since it's excluded from dict()
    user_dict['password_hash'] = password_hash
    await db.users.insert_one(user_dict)
    
    # Create JWT token
    token = create_jwt_token(user.id, user.email)
    
    return TokenResponse(
        access_token=token,
        user=UserResponse(**user.dict())
    )

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(login_data: UserLogin):
    user = await db.users.find_one({"email": login_data.email})
    print(f"DEBUG: Login attempt for {login_data.email}")
    print(f"DEBUG: User found: {user is not None}")
    if user:
        print(f"DEBUG: User has password_hash: {'password_hash' in user}")
        if 'password_hash' in user:
            print(f"DEBUG: Password verification: {verify_password(login_data.password, user['password_hash'])}")
    
    if not user or 'password_hash' not in user or not verify_password(login_data.password, user['password_hash']):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Remove MongoDB _id field for model creation
    if '_id' in user:
        del user['_id']
        
    user_obj = User(**user)
    token = create_jwt_token(user_obj.id, user_obj.email)
    
    return TokenResponse(
        access_token=token,
        user=UserResponse(**user_obj.dict())
    )

# Dashboard endpoints
@api_router.get("/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats(current_user: User = Depends(get_current_user)):
    # Get current time for calculations
    now = datetime.now(timezone.utc)
    seven_days_ago = now.replace(hour=0, minute=0, second=0, microsecond=0) - timezone.utc.utcoffset(None) if now.tzinfo else now.replace(hour=0, minute=0, second=0, microsecond=0)
    thirty_days_ago = now.replace(hour=0, minute=0, second=0, microsecond=0) - timezone.utc.utcoffset(None) * 30 if now.tzinfo else now.replace(hour=0, minute=0, second=0, microsecond=0)
    
    # Get statistics
    total_reminders = await db.reminders.count_documents({"user_id": current_user.id})
    total_tasks = await db.tasks.count_documents({"user_id": current_user.id})
    pending_tasks = await db.tasks.count_documents({"user_id": current_user.id, "status": "pending"})
    
    # Get completed tasks in last 7 and 30 days
    completed_tasks_7_days = await db.tasks.count_documents({
        "user_id": current_user.id,
        "status": "completed",
        "completed_at": {"$gte": seven_days_ago.isoformat()}
    })
    
    completed_tasks_30_days = await db.tasks.count_documents({
        "user_id": current_user.id,
        "status": "completed",
        "completed_at": {"$gte": thirty_days_ago.isoformat()}
    })
    
    # Get upcoming reminders (next 7 days)
    upcoming_reminders_data = await db.reminders.find({
        "user_id": current_user.id,
        "status": "pending",
        "remind_at": {"$gte": now.isoformat(), "$lte": (now + timezone.utc.utcoffset(None) * 7).isoformat()}
    }).limit(5).to_list(5)
    
    upcoming_reminders = [Reminder(**reminder) for reminder in upcoming_reminders_data]
    
    return DashboardStats(
        total_reminders=total_reminders,
        total_tasks=total_tasks,
        completed_tasks_7_days=completed_tasks_7_days,
        completed_tasks_30_days=completed_tasks_30_days,
        pending_tasks=pending_tasks,
        upcoming_reminders=upcoming_reminders
    )

# Task endpoints
@api_router.post("/tasks", response_model=Task)
async def create_task(task_data: TaskCreate, current_user: User = Depends(get_current_user)):
    task = Task(user_id=current_user.id, **task_data.dict())
    task_dict = prepare_for_mongo(task.dict())
    await db.tasks.insert_one(task_dict)
    return task

@api_router.get("/tasks", response_model=List[Task])
async def get_tasks(status: Optional[str] = None, current_user: User = Depends(get_current_user)):
    filter_dict = {"user_id": current_user.id}
    if status:
        filter_dict["status"] = status
    
    tasks_data = await db.tasks.find(filter_dict).sort("created_at", -1).to_list(100)
    return [Task(**parse_from_mongo(task)) for task in tasks_data]

@api_router.put("/tasks/{task_id}", response_model=Task)
async def update_task(task_id: str, task_update: TaskUpdate, current_user: User = Depends(get_current_user)):
    update_data = {k: v for k, v in task_update.dict().items() if v is not None}
    
    if task_update.status == "completed" and "completed_at" not in update_data:
        update_data["completed_at"] = datetime.now(timezone.utc).isoformat()
    
    update_data = prepare_for_mongo(update_data)
    
    result = await db.tasks.update_one(
        {"id": task_id, "user_id": current_user.id},
        {"$set": update_data}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Task not found")
    
    updated_task = await db.tasks.find_one({"id": task_id})
    return Task(**parse_from_mongo(updated_task))

@api_router.delete("/tasks/{task_id}")
async def delete_task(task_id: str, current_user: User = Depends(get_current_user)):
    result = await db.tasks.delete_one({"id": task_id, "user_id": current_user.id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"message": "Task deleted successfully"}

# Reminder endpoints
@api_router.post("/reminders", response_model=Reminder)
async def create_reminder(reminder_data: ReminderCreate, current_user: User = Depends(get_current_user)):
    reminder = Reminder(user_id=current_user.id, **reminder_data.dict())
    reminder_dict = prepare_for_mongo(reminder.dict())
    await db.reminders.insert_one(reminder_dict)
    return reminder

@api_router.get("/reminders", response_model=List[Reminder])
async def get_reminders(status: Optional[str] = None, current_user: User = Depends(get_current_user)):
    filter_dict = {"user_id": current_user.id}
    if status:
        filter_dict["status"] = status
    
    reminders_data = await db.reminders.find(filter_dict).sort("remind_at", 1).to_list(100)
    return [Reminder(**parse_from_mongo(reminder)) for reminder in reminders_data]

# Payment endpoints
@api_router.post("/payments/checkout")
async def create_checkout_session(checkout_data: CheckoutRequest, current_user: User = Depends(get_current_user)):
    if checkout_data.package_id not in SUBSCRIPTION_PACKAGES:
        raise HTTPException(status_code=400, detail="Invalid package")
    
    package = SUBSCRIPTION_PACKAGES[checkout_data.package_id]
    amount = package["price"]
    
    if amount == 0:
        raise HTTPException(status_code=400, detail="Cannot checkout free plan")
    
    # Initialize Stripe checkout
    stripe_checkout = StripeCheckout(api_key=stripe_api_key, webhook_url=f"{checkout_data.origin_url}/api/webhook/stripe")
    
    # Create success and cancel URLs
    success_url = f"{checkout_data.origin_url}?session_id={{CHECKOUT_SESSION_ID}}"
    cancel_url = checkout_data.origin_url
    
    # Create checkout session request
    checkout_session_request = CheckoutSessionRequest(
        amount=amount,
        currency="usd",
        success_url=success_url,
        cancel_url=cancel_url,
        metadata={
            "user_id": current_user.id,
            "package_id": checkout_data.package_id,
            "source": "chakra_ai_web"
        }
    )
    
    # Create checkout session
    session = await stripe_checkout.create_checkout_session(checkout_session_request)
    
    # Create payment transaction record
    payment_transaction = PaymentTransaction(
        session_id=session.session_id,
        user_id=current_user.id,
        amount=amount,
        currency="usd",
        metadata=checkout_session_request.metadata
    )
    
    transaction_dict = prepare_for_mongo(payment_transaction.dict())
    await db.payment_transactions.insert_one(transaction_dict)
    
    return {"url": session.url, "session_id": session.session_id}

@api_router.get("/payments/status/{session_id}")
async def get_payment_status(session_id: str, current_user: User = Depends(get_current_user)):
    # Get payment transaction
    transaction = await db.payment_transactions.find_one({"session_id": session_id, "user_id": current_user.id})
    if not transaction:
        raise HTTPException(status_code=404, detail="Payment transaction not found")
    
    # Check with Stripe
    stripe_checkout = StripeCheckout(api_key=stripe_api_key, webhook_url="")
    checkout_status = await stripe_checkout.get_checkout_status(session_id)
    
    # Update transaction status
    update_data = {
        "status": checkout_status.status,
        "payment_status": checkout_status.payment_status
    }
    
    await db.payment_transactions.update_one(
        {"session_id": session_id},
        {"$set": update_data}
    )
    
    # If payment is successful and not already processed, update user plan
    if checkout_status.payment_status == "paid" and transaction["payment_status"] != "paid":
        package_id = transaction["metadata"]["package_id"]
        await db.users.update_one(
            {"id": current_user.id},
            {"$set": {"plan": package_id}}
        )
    
    return {
        "status": checkout_status.status,
        "payment_status": checkout_status.payment_status,
        "amount_total": checkout_status.amount_total,
        "currency": checkout_status.currency
    }

@api_router.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    body = await request.body()
    signature = request.headers.get("Stripe-Signature")
    
    stripe_checkout = StripeCheckout(api_key=stripe_api_key, webhook_url="")
    webhook_response = await stripe_checkout.handle_webhook(body, signature)
    
    # Process webhook event
    if webhook_response.event_type == "checkout.session.completed":
        await db.payment_transactions.update_one(
            {"session_id": webhook_response.session_id},
            {"$set": {
                "status": "completed",
                "payment_status": webhook_response.payment_status
            }}
        )
        
        # Update user plan if payment successful
        if webhook_response.payment_status == "paid":
            transaction = await db.payment_transactions.find_one({"session_id": webhook_response.session_id})
            if transaction and transaction.get("metadata", {}).get("package_id"):
                package_id = transaction["metadata"]["package_id"]
                user_id = transaction["metadata"]["user_id"]
                await db.users.update_one(
                    {"id": user_id},
                    {"$set": {"plan": package_id}}
                )
    
    return {"status": "success"}

# Community endpoints
@api_router.get("/testimonials", response_model=List[Testimonial])
async def get_testimonials():
    testimonials_data = await db.testimonials.find({"featured": True}).sort("created_at", -1).to_list(10)
    return [Testimonial(**testimonial) for testimonial in testimonials_data]

# Advertisement endpoints
@api_router.get("/advertisements", response_model=List[Advertisement])
async def get_advertisements():
    ads_data = await db.advertisements.find({"active": True}).sort("created_at", -1).to_list(5)
    return [Advertisement(**ad) for ad in ads_data]

# User profile endpoints
@api_router.get("/profile", response_model=UserResponse)
async def get_profile(current_user: User = Depends(get_current_user)):
    return UserResponse(**current_user.dict())

@api_router.put("/profile", response_model=UserResponse)
async def update_profile(name: Optional[str] = None, phone: Optional[str] = None, timezone: Optional[str] = None, current_user: User = Depends(get_current_user)):
    update_data = {}
    if name:
        update_data["name"] = name
    if phone:
        update_data["phone"] = phone
    if timezone:
        update_data["timezone"] = timezone
    
    if update_data:
        await db.users.update_one(
            {"id": current_user.id},
            {"$set": update_data}
        )
    
    updated_user = await db.users.find_one({"id": current_user.id})
    if '_id' in updated_user:
        del updated_user['_id']
    return UserResponse(**updated_user)

# Subscription endpoints
@api_router.get("/subscription/packages")
async def get_subscription_packages():
    return SUBSCRIPTION_PACKAGES

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("startup")
async def startup_event():
    # Create sample testimonials
    testimonials_count = await db.testimonials.count_documents({})
    if testimonials_count == 0:
        sample_testimonials = [
            {
                "id": str(uuid.uuid4()),
                "user_name": "Sarah Johnson",
                "content": "Chakra AI has completely transformed how I manage my daily tasks. The mindful approach to productivity is exactly what I needed!",
                "rating": 5,
                "featured": True,
                "created_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "id": str(uuid.uuid4()),
                "user_name": "Michael Chen",
                "content": "Never missed an important deadline since using Chakra AI. The reminder system is intuitive and reliable.",
                "rating": 5,
                "featured": True,
                "created_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "id": str(uuid.uuid4()),
                "user_name": "Emma Thompson",
                "content": "The analytics feature helps me understand my productivity patterns. It's like having a personal productivity coach!",
                "rating": 4,
                "featured": True,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
        ]
        await db.testimonials.insert_many(sample_testimonials)
    
    # Create sample advertisements
    ads_count = await db.advertisements.count_documents({})
    if ads_count == 0:
        sample_ads = [
            {
                "id": str(uuid.uuid4()),
                "title": "New Feature: Smart Scheduling",
                "content": "AI-powered scheduling that learns your patterns and suggests optimal times for tasks.",
                "image_url": "https://images.unsplash.com/photo-1611224923853-80b023f02d71?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NTY2NjZ8MHwxfHNlYXJjaHwxfHx0YXNrJTIwbWFuYWdlbWVudHxlbnwwfHx8fDE3NTU5MzEyNDZ8MA&ixlib=rb-4.1.0&q=85",
                "link_url": "#",
                "active": True,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
        ]
        await db.advertisements.insert_many(sample_ads)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()