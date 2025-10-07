from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
from datetime import datetime, timedelta
from passlib.context import CryptContext
import jwt
import os
import logging
from pathlib import Path
from bson import ObjectId

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Security
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
SECRET_KEY = os.environ.get("JWT_SECRET", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
security = HTTPBearer()

app = FastAPI()
api_router = APIRouter(prefix="/api")

# ==================== MODELS ====================

class UserRegister(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    name: str

class EventCreate(BaseModel):
    title: str
    description: str
    category: str  # Academic, Cultural, Technical, Professional, Sports, Other
    date: str  # ISO format
    time: str
    location: str
    image: Optional[str] = None  # base64 encoded
    registration_limit: Optional[int] = None

class EventUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    date: Optional[str] = None
    time: Optional[str] = None
    location: Optional[str] = None
    image: Optional[str] = None
    registration_limit: Optional[int] = None

class EventResponse(BaseModel):
    id: str
    title: str
    description: str
    category: str
    date: str
    time: str
    location: str
    image: Optional[str] = None
    organizer_id: str
    organizer_name: str
    registration_limit: Optional[int] = None
    registered_count: int
    created_at: str
    is_registered: bool = False

class RegistrationResponse(BaseModel):
    id: str
    event_id: str
    user_id: str
    registered_at: str

# ==================== AUTH HELPERS ====================

def hash_password(password: str) -> str:
    # Truncate password to 72 bytes for bcrypt compatibility
    password_bytes = password.encode('utf-8')[:72]
    return pwd_context.hash(password_bytes.decode('utf-8'))

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=30)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        user = await db.users.find_one({"_id": ObjectId(user_id)})
        if user is None:
            raise HTTPException(status_code=401, detail="User not found")
        
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

# ==================== AUTH ROUTES ====================

@api_router.post("/auth/register")
async def register(user_data: UserRegister):
    # Check if user exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user_doc = {
        "email": user_data.email,
        "password_hash": hash_password(user_data.password),
        "name": user_data.name,
        "created_at": datetime.utcnow().isoformat()
    }
    
    result = await db.users.insert_one(user_doc)
    user_id = str(result.inserted_id)
    
    # Create token
    token = create_access_token({"sub": user_id})
    
    return {
        "token": token,
        "user": {
            "id": user_id,
            "email": user_data.email,
            "name": user_data.name
        }
    }

@api_router.post("/auth/login")
async def login(credentials: UserLogin):
    # Find user
    user = await db.users.find_one({"email": credentials.email})
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Verify password
    if not verify_password(credentials.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Create token
    user_id = str(user["_id"])
    token = create_access_token({"sub": user_id})
    
    return {
        "token": token,
        "user": {
            "id": user_id,
            "email": user["email"],
            "name": user["name"]
        }
    }

@api_router.get("/auth/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    return {
        "id": str(current_user["_id"]),
        "email": current_user["email"],
        "name": current_user["name"]
    }

# ==================== EVENT ROUTES ====================

@api_router.get("/events")
async def get_events(category: Optional[str] = None, search: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    query = {}
    
    if category and category != "All":
        query["category"] = category
    
    if search:
        query["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}},
            {"location": {"$regex": search, "$options": "i"}}
        ]
    
    events = await db.events.find(query).sort("date", 1).to_list(100)
    user_id = str(current_user["_id"])
    
    # Get user registrations
    registrations = await db.registrations.find({"user_id": user_id}).to_list(1000)
    registered_event_ids = {r["event_id"] for r in registrations}
    
    result = []
    for event in events:
        event_id = str(event["_id"])
        
        # Get registration count
        reg_count = await db.registrations.count_documents({"event_id": event_id})
        
        # Get organizer name
        organizer = await db.users.find_one({"_id": ObjectId(event["organizer_id"])})
        organizer_name = organizer["name"] if organizer else "Unknown"
        
        result.append({
            "id": event_id,
            "title": event["title"],
            "description": event["description"],
            "category": event["category"],
            "date": event["date"],
            "time": event["time"],
            "location": event["location"],
            "image": event.get("image"),
            "organizer_id": event["organizer_id"],
            "organizer_name": organizer_name,
            "registration_limit": event.get("registration_limit"),
            "registered_count": reg_count,
            "created_at": event["created_at"],
            "is_registered": event_id in registered_event_ids
        })
    
    return result

@api_router.get("/events/{event_id}")
async def get_event(event_id: str, current_user: dict = Depends(get_current_user)):
    try:
        event = await db.events.find_one({"_id": ObjectId(event_id)})
    except:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Get registration count
    reg_count = await db.registrations.count_documents({"event_id": event_id})
    
    # Check if user is registered
    user_id = str(current_user["_id"])
    is_registered = await db.registrations.find_one({"event_id": event_id, "user_id": user_id}) is not None
    
    # Get organizer name
    organizer = await db.users.find_one({"_id": ObjectId(event["organizer_id"])})
    organizer_name = organizer["name"] if organizer else "Unknown"
    
    return {
        "id": str(event["_id"]),
        "title": event["title"],
        "description": event["description"],
        "category": event["category"],
        "date": event["date"],
        "time": event["time"],
        "location": event["location"],
        "image": event.get("image"),
        "organizer_id": event["organizer_id"],
        "organizer_name": organizer_name,
        "registration_limit": event.get("registration_limit"),
        "registered_count": reg_count,
        "created_at": event["created_at"],
        "is_registered": is_registered
    }

@api_router.post("/events")
async def create_event(event_data: EventCreate, current_user: dict = Depends(get_current_user)):
    event_doc = {
        "title": event_data.title,
        "description": event_data.description,
        "category": event_data.category,
        "date": event_data.date,
        "time": event_data.time,
        "location": event_data.location,
        "image": event_data.image,
        "organizer_id": str(current_user["_id"]),
        "registration_limit": event_data.registration_limit,
        "created_at": datetime.utcnow().isoformat()
    }
    
    result = await db.events.insert_one(event_doc)
    event_id = str(result.inserted_id)
    
    return {
        "id": event_id,
        "title": event_data.title,
        "message": "Event created successfully"
    }

@api_router.put("/events/{event_id}")
async def update_event(event_id: str, event_data: EventUpdate, current_user: dict = Depends(get_current_user)):
    try:
        event = await db.events.find_one({"_id": ObjectId(event_id)})
    except:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Check if user is the organizer
    if event["organizer_id"] != str(current_user["_id"]):
        raise HTTPException(status_code=403, detail="Not authorized to update this event")
    
    # Build update document
    update_doc = {}
    if event_data.title is not None:
        update_doc["title"] = event_data.title
    if event_data.description is not None:
        update_doc["description"] = event_data.description
    if event_data.category is not None:
        update_doc["category"] = event_data.category
    if event_data.date is not None:
        update_doc["date"] = event_data.date
    if event_data.time is not None:
        update_doc["time"] = event_data.time
    if event_data.location is not None:
        update_doc["location"] = event_data.location
    if event_data.image is not None:
        update_doc["image"] = event_data.image
    if event_data.registration_limit is not None:
        update_doc["registration_limit"] = event_data.registration_limit
    
    if update_doc:
        await db.events.update_one({"_id": ObjectId(event_id)}, {"$set": update_doc})
    
    return {"message": "Event updated successfully"}

@api_router.delete("/events/{event_id}")
async def delete_event(event_id: str, current_user: dict = Depends(get_current_user)):
    try:
        event = await db.events.find_one({"_id": ObjectId(event_id)})
    except:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Check if user is the organizer
    if event["organizer_id"] != str(current_user["_id"]):
        raise HTTPException(status_code=403, detail="Not authorized to delete this event")
    
    # Delete event and all registrations
    await db.events.delete_one({"_id": ObjectId(event_id)})
    await db.registrations.delete_many({"event_id": event_id})
    
    return {"message": "Event deleted successfully"}

# ==================== REGISTRATION ROUTES ====================

@api_router.post("/events/{event_id}/register")
async def register_for_event(event_id: str, current_user: dict = Depends(get_current_user)):
    # Check if event exists
    try:
        event = await db.events.find_one({"_id": ObjectId(event_id)})
    except:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    user_id = str(current_user["_id"])
    
    # Check if already registered
    existing = await db.registrations.find_one({"event_id": event_id, "user_id": user_id})
    if existing:
        raise HTTPException(status_code=400, detail="Already registered for this event")
    
    # Check registration limit
    if event.get("registration_limit"):
        reg_count = await db.registrations.count_documents({"event_id": event_id})
        if reg_count >= event["registration_limit"]:
            raise HTTPException(status_code=400, detail="Event is full")
    
    # Create registration
    reg_doc = {
        "event_id": event_id,
        "user_id": user_id,
        "registered_at": datetime.utcnow().isoformat(),
        "reminder_sent": False
    }
    
    result = await db.registrations.insert_one(reg_doc)
    
    return {
        "id": str(result.inserted_id),
        "event_id": event_id,
        "message": "Successfully registered for event"
    }

@api_router.delete("/events/{event_id}/register")
async def unregister_from_event(event_id: str, current_user: dict = Depends(get_current_user)):
    user_id = str(current_user["_id"])
    
    result = await db.registrations.delete_one({"event_id": event_id, "user_id": user_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Registration not found")
    
    return {"message": "Successfully unregistered from event"}

@api_router.get("/my-events")
async def get_my_events(current_user: dict = Depends(get_current_user)):
    user_id = str(current_user["_id"])
    
    # Get user registrations
    registrations = await db.registrations.find({"user_id": user_id}).to_list(1000)
    event_ids = [ObjectId(r["event_id"]) for r in registrations]
    
    if not event_ids:
        return {"upcoming": [], "past": []}
    
    # Get events
    events = await db.events.find({"_id": {"$in": event_ids}}).to_list(1000)
    
    current_date = datetime.utcnow().isoformat()[:10]
    upcoming = []
    past = []
    
    for event in events:
        event_id = str(event["_id"])
        
        # Get organizer name
        organizer = await db.users.find_one({"_id": ObjectId(event["organizer_id"])})
        organizer_name = organizer["name"] if organizer else "Unknown"
        
        # Get registration count
        reg_count = await db.registrations.count_documents({"event_id": event_id})
        
        event_data = {
            "id": event_id,
            "title": event["title"],
            "description": event["description"],
            "category": event["category"],
            "date": event["date"],
            "time": event["time"],
            "location": event["location"],
            "image": event.get("image"),
            "organizer_id": event["organizer_id"],
            "organizer_name": organizer_name,
            "registration_limit": event.get("registration_limit"),
            "registered_count": reg_count,
            "created_at": event["created_at"],
            "is_registered": True
        }
        
        if event["date"] >= current_date:
            upcoming.append(event_data)
        else:
            past.append(event_data)
    
    return {
        "upcoming": sorted(upcoming, key=lambda x: x["date"]),
        "past": sorted(past, key=lambda x: x["date"], reverse=True)
    }

@api_router.get("/my-organized-events")
async def get_my_organized_events(current_user: dict = Depends(get_current_user)):
    user_id = str(current_user["_id"])
    
    events = await db.events.find({"organizer_id": user_id}).sort("date", -1).to_list(100)
    
    result = []
    for event in events:
        event_id = str(event["_id"])
        
        # Get registration count
        reg_count = await db.registrations.count_documents({"event_id": event_id})
        
        result.append({
            "id": event_id,
            "title": event["title"],
            "description": event["description"],
            "category": event["category"],
            "date": event["date"],
            "time": event["time"],
            "location": event["location"],
            "image": event.get("image"),
            "organizer_id": event["organizer_id"],
            "organizer_name": current_user["name"],
            "registration_limit": event.get("registration_limit"),
            "registered_count": reg_count,
            "created_at": event["created_at"],
            "is_registered": False
        })
    
    return result

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
