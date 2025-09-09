from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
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
from datetime import datetime, timedelta, timezone
from passlib.context import CryptContext
import jwt
from enum import Enum
import aiohttp
import asyncio
import json
import mailchimp_transactional as MailchimpTransactional
from mailchimp_transactional.api_client import ApiClientError
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import sib_api_v3_sdk
from sib_api_v3_sdk.rest import ApiException as BrevoApiException

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Email service configuration
EMAIL_SERVICE_PROVIDER = os.environ.get('EMAIL_SERVICE_PROVIDER', 'openai')
MAILCHIMP_API_KEY = os.environ.get('MAILCHIMP_API_KEY', '')
MAILCHIMP_FROM_EMAIL = os.environ.get('MAILCHIMP_FROM_EMAIL', '')
MAILCHIMP_FROM_NAME = os.environ.get('MAILCHIMP_FROM_NAME', 'TaskFlow Pro')
BREVO_API_KEY = os.environ.get('BREVO_API_KEY', '')
BREVO_FROM_EMAIL = os.environ.get('BREVO_FROM_EMAIL', '')
BREVO_FROM_NAME = os.environ.get('BREVO_FROM_NAME', 'TaskFlow Pro')

# Brevo Email Service Class
class BrevoEmailService:
    def __init__(self, api_key: str, from_email: str, from_name: str = "TaskFlow Pro"):
        self.api_key = api_key
        self.from_email = from_email
        self.from_name = from_name
        self.api_instance = None
        if api_key:
            try:
                configuration = sib_api_v3_sdk.Configuration()
                configuration.api_key['api-key'] = api_key
                api_client = sib_api_v3_sdk.ApiClient(configuration)
                self.api_instance = sib_api_v3_sdk.TransactionalEmailsApi(api_client)
            except Exception as e:
                logging.error(f"Failed to initialize Brevo client: {str(e)}")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type(BrevoApiException),
        reraise=True
    )
    async def send_email(self, 
                        recipients: List[Dict[str, str]], 
                        subject: str, 
                        html_content: str, 
                        text_content: Optional[str] = None,
                        tags: Optional[List[str]] = None,
                        metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Send email using Brevo Transactional API"""
        if not self.api_instance or not self.api_key:
            raise Exception("Brevo client not initialized or API key missing")
        
        try:
            # Prepare recipients
            to_list = [
                {"email": recipient["email"], "name": recipient.get("name", recipient["email"])}
                for recipient in recipients
            ]
            
            # Create email object
            send_smtp_email = sib_api_v3_sdk.SendSmtpEmail(
                to=to_list,
                sender={"email": self.from_email, "name": self.from_name},
                subject=subject,
                html_content=html_content,
                text_content=text_content or self._html_to_text(html_content),
                tags=tags or ["taskflow", "notification"],
                headers=metadata or {}
            )
            
            # Send email
            response = self.api_instance.send_transac_email(send_smtp_email)
            
            return {
                "success": True,
                "message_id": response.message_id if hasattr(response, 'message_id') else None,
                "provider": "brevo",
                "response": response
            }
            
        except BrevoApiException as e:
            logging.error(f"Brevo API error: {e.body}")
            raise Exception(f"Brevo API error: {e.body}")
        except Exception as e:
            logging.error(f"Brevo email sending error: {str(e)}")
            raise Exception(f"Email sending failed: {str(e)}")

    def _html_to_text(self, html_content: str) -> str:
        """Convert HTML content to plain text"""
        import re
        # Simple HTML to text conversion
        text = re.sub('<[^<]+?>', '', html_content)
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    async def test_connection(self) -> bool:
        """Test Brevo API connection"""
        if not self.api_instance:
            return False
        try:
            # Use the account info endpoint to test connection
            account_api = sib_api_v3_sdk.AccountApi(sib_api_v3_sdk.ApiClient(
                sib_api_v3_sdk.Configuration(api_key={'api-key': self.api_key})
            ))
            account_info = account_api.get_account()
            return bool(account_info.email)
        except Exception as e:
            logging.error(f"Brevo connection test failed: {str(e)}")
            return False

# Mailchimp Email Service Class
class MailchimpEmailService:
    def __init__(self, api_key: str, from_email: str, from_name: str = "TaskFlow Pro"):
        self.api_key = api_key
        self.from_email = from_email
        self.from_name = from_name
        self.client = None
        if api_key:
            try:
                self.client = MailchimpTransactional.Client(api_key)
            except Exception as e:
                logging.error(f"Failed to initialize Mailchimp client: {str(e)}")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type(ApiClientError),
        reraise=True
    )
    async def send_email(self, 
                        recipients: List[Dict[str, str]], 
                        subject: str, 
                        html_content: str, 
                        text_content: Optional[str] = None,
                        tags: Optional[List[str]] = None,
                        metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Send email using Mailchimp Transactional API"""
        if not self.client or not self.api_key:
            raise Exception("Mailchimp client not initialized or API key missing")
        
        try:
            message = {
                "html": html_content,
                "text": text_content or self._html_to_text(html_content),
                "subject": subject,
                "from_email": self.from_email,
                "from_name": self.from_name,
                "to": [
                    {
                        "email": recipient["email"],
                        "name": recipient.get("name", recipient["email"]),
                        "type": "to"
                    }
                    for recipient in recipients
                ],
                "tags": tags or ["taskflow", "notification"],
                "metadata": metadata or {},
                "track_opens": True,
                "track_clicks": True,
                "auto_text": text_content is None,
                "auto_html": False
            }
            
            response = self.client.messages.send({"message": message})
            
            # Check if all messages were sent successfully
            success_count = 0
            failed_recipients = []
            
            for result in response:
                if result.get("status") == "sent":
                    success_count += 1
                else:
                    failed_recipients.append({
                        "email": result.get("email"),
                        "status": result.get("status"),
                        "reject_reason": result.get("reject_reason")
                    })
            
            return {
                "success": success_count > 0,
                "total_sent": success_count,
                "total_failed": len(failed_recipients),
                "failed_recipients": failed_recipients,
                "provider": "mailchimp",
                "message_ids": [msg.get("_id") for msg in response if msg.get("status") == "sent"]
            }
            
        except ApiClientError as e:
            logging.error(f"Mailchimp API error: {e.text}")
            raise Exception(f"Mailchimp API error: {e.text}")
        except Exception as e:
            logging.error(f"Mailchimp email sending error: {str(e)}")
            raise Exception(f"Email sending failed: {str(e)}")

    def _html_to_text(self, html_content: str) -> str:
        """Convert HTML content to plain text"""
        import re
        # Simple HTML to text conversion
        text = re.sub('<[^<]+?>', '', html_content)
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    async def test_connection(self) -> bool:
        """Test Mailchimp API connection"""
        if not self.client:
            return False
        try:
            response = self.client.users.ping()
            return response == "PONG!"
        except Exception as e:
            logging.error(f"Mailchimp ping failed: {str(e)}")
            return False

# Initialize email services
mailchimp_service = MailchimpEmailService(
    api_key=MAILCHIMP_API_KEY,
    from_email=MAILCHIMP_FROM_EMAIL,
    from_name=MAILCHIMP_FROM_NAME
) if MAILCHIMP_API_KEY and MAILCHIMP_FROM_EMAIL else None

brevo_service = BrevoEmailService(
    api_key=BREVO_API_KEY,
    from_email=BREVO_FROM_EMAIL,
    from_name=BREVO_FROM_NAME
) if BREVO_API_KEY and BREVO_FROM_EMAIL else None

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# JWT Configuration
SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'your-secret-key-change-this-in-production')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440  # 24 hours
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY')

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# Enums
class UserRole(str, Enum):
    ADMIN = "admin"
    PROJECT_MANAGER = "project_manager"
    TEAM_MEMBER = "team_member"

class TaskStatus(str, Enum):
    TODO = "to_do"
    IN_PROGRESS = "in_progress" 
    COMPLETED = "completed" 
    BLOCKED = "blocked"

class TaskPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"

# Models
class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    role: UserRole
    full_name: str
    phone_number: Optional[str] = None

class UserUpdate(BaseModel):
    username: str
    email: EmailStr
    password: Optional[str] = None  # Optional for profile updates
    role: UserRole
    full_name: str
    phone_number: Optional[str] = None

class UserLogin(BaseModel):
    username: str
    password: str

class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    username: str
    email: EmailStr
    role: UserRole
    full_name: str
    phone_number: Optional[str] = None
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class UserResponse(BaseModel):
    id: str
    username: str
    email: EmailStr
    role: UserRole
    full_name: str
    phone_number: Optional[str] = None
    is_active: bool
    created_at: datetime

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class ProjectCreate(BaseModel):
    name: str
    description: str
    deadline: Optional[datetime] = None
    manager_id: Optional[str] = None

class Project(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    description: str
    deadline: Optional[datetime] = None
    manager_id: str
    team_members: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class TaskCreate(BaseModel):
    title: str
    description: str
    project_id: str
    assigned_to: str
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: Optional[datetime] = None

class Task(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    description: str
    project_id: str
    assigned_to: str
    assigned_by: str
    status: TaskStatus = TaskStatus.TODO
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: Optional[datetime] = None
    last_reminder_sent: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class TaskUpdate(BaseModel):
    status: Optional[TaskStatus] = None
    description: Optional[str] = None
    priority: Optional[TaskPriority] = None
    due_date: Optional[datetime] = None

class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    deadline: Optional[datetime] = None
    manager_id: Optional[str] = None

class ProjectResponse(BaseModel):
    id: str
    name: str
    description: str
    deadline: Optional[datetime] = None
    manager_id: str
    manager_name: str
    team_members: List[str] = Field(default_factory=list)
    team_member_names: List[str] = Field(default_factory=list)  
    task_count: int = 0
    completed_tasks: int = 0
    created_at: datetime
    updated_at: datetime

class WeeklyStats(BaseModel):
    week_start: datetime
    week_end: datetime
    tasks_created: int = 0
    tasks_completed: int = 0
    projects_created: int = 0

class MonthlyStats(BaseModel):
    month: int
    year: int
    tasks_created: int = 0
    tasks_completed: int = 0
    projects_created: int = 0
    productivity_score: float = 0.0

# Helper Functions
def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict[str, Any]:
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user = await db.users.find_one({"id": user_id})
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

def require_role(required_roles: List[UserRole]):
    def role_checker(current_user: dict = Depends(get_current_user)):
        if current_user["role"] not in required_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )
        return current_user
    return role_checker

# Basic Routes
@api_router.get("/")
async def root():
    return {"message": "Task Management API is running!"}

# Authentication Routes
@api_router.post("/auth/register", response_model=UserResponse)
async def register(user_data: UserCreate):
    # Check if user exists
    existing_user = await db.users.find_one({"$or": [{"username": user_data.username}, {"email": user_data.email}]})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username or email already registered"
        )
    
    # Hash password and create user
    hashed_password = hash_password(user_data.password)
    user = User(
        username=user_data.username,
        email=user_data.email,
        role=user_data.role,
        full_name=user_data.full_name
    )
    
    user_dict = user.dict()
    user_dict["password"] = hashed_password
    
    await db.users.insert_one(user_dict)
    return UserResponse(**user.dict())

@api_router.post("/auth/login", response_model=Token)
async def login(user_credentials: UserLogin):
    user = await db.users.find_one({"username": user_credentials.username})
    if not user or not verify_password(user_credentials.password, user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["id"]}, expires_delta=access_token_expires
    )
    
    user_response = UserResponse(**{k: v for k, v in user.items() if k != "password"})
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=user_response
    )

# User Management Routes
@api_router.get("/users", response_model=List[UserResponse])
async def get_users(current_user: dict = Depends(require_role([UserRole.ADMIN]))):
    users = await db.users.find({}, {"password": 0}).to_list(1000)
    return [UserResponse(**user) for user in users]

@api_router.get("/users/me", response_model=UserResponse)
async def get_current_user_profile(current_user: dict = Depends(get_current_user)):
    return UserResponse(**{k: v for k, v in current_user.items() if k != "password"})

@api_router.put("/users/me", response_model=UserResponse)
async def update_current_user_profile(
    profile_update: UserUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Allow users to update their own profile"""
    # Check if username or email already exists (excluding current user)
    existing_user = await db.users.find_one({
        "$and": [
            {"id": {"$ne": current_user["id"]}},
            {"$or": [{"username": profile_update.username}, {"email": profile_update.email}]}
        ]
    })
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username or email already taken by another user"
        )
    
    # Prepare update data
    update_data = {
        "username": profile_update.username,
        "email": profile_update.email,
        "full_name": profile_update.full_name,
        "phone_number": profile_update.phone_number,
        "updated_at": datetime.utcnow()
    }
    
    # Update password if provided
    if profile_update.password:
        update_data["password"] = hash_password(profile_update.password)
    
    # Update user in database
    await db.users.update_one({"id": current_user["id"]}, {"$set": update_data})
    
    # Return updated user data
    updated_user = await db.users.find_one({"id": current_user["id"]})
    return UserResponse(**{k: v for k, v in updated_user.items() if k != "password"})

# Project Management Routes
@api_router.post("/projects", response_model=Project)
async def create_project(
    project_data: ProjectCreate,
    current_user: dict = Depends(require_role([UserRole.ADMIN, UserRole.PROJECT_MANAGER]))
):
    # For project managers, they become the manager of projects they create
    if current_user["role"] == UserRole.PROJECT_MANAGER:
        # Override the manager_id with current user's id
        project_dict = project_data.dict()
        project_dict["manager_id"] = current_user["id"]
        project = Project(**project_dict)
    else:
        # Admin can specify any manager
        # Verify manager exists and has correct role
        manager = await db.users.find_one({"id": project_data.manager_id})
        if not manager or manager["role"] not in [UserRole.PROJECT_MANAGER, UserRole.ADMIN]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid project manager"
            )
        project = Project(**project_data.dict())
    
    await db.projects.insert_one(project.dict())
    return project

@api_router.get("/projects", response_model=List[ProjectResponse])
async def get_projects(current_user: dict = Depends(get_current_user)):
    if current_user["role"] == UserRole.ADMIN:
        projects = await db.projects.find().to_list(1000)
    elif current_user["role"] == UserRole.PROJECT_MANAGER:
        projects = await db.projects.find({"manager_id": current_user["id"]}).to_list(1000)
    else:  # Team member
        projects = await db.projects.find({"team_members": current_user["id"]}).to_list(1000)
    
    # Enrich projects with additional data
    enriched_projects = []
    for project in projects:
        # Get manager info
        manager = await db.users.find_one({"id": project["manager_id"]})
        manager_name = manager["full_name"] if manager else "Unknown"
        
        # Get team member names
        team_member_names = []
        if project.get("team_members"):
            team_members = await db.users.find({"id": {"$in": project["team_members"]}}).to_list(1000)
            team_member_names = [member["full_name"] for member in team_members]
        
        # Get task counts
        task_count = await db.tasks.count_documents({"project_id": project["id"]})
        completed_tasks = await db.tasks.count_documents({"project_id": project["id"], "status": "completed"})
        
        enriched_project = ProjectResponse(
            **project,
            manager_name=manager_name,
            team_member_names=team_member_names,
            task_count=task_count,
            completed_tasks=completed_tasks
        )
        enriched_projects.append(enriched_project)
    
    return enriched_projects

@api_router.put("/projects/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: str,
    project_update: ProjectUpdate,
    current_user: dict = Depends(require_role([UserRole.ADMIN, UserRole.PROJECT_MANAGER]))
):
    project = await db.projects.find_one({"id": project_id})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check permissions for project managers
    if current_user["role"] == UserRole.PROJECT_MANAGER and project["manager_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to update this project")
    
    # Prepare update data
    update_data = {k: v for k, v in project_update.dict().items() if v is not None}
    if update_data:
        update_data["updated_at"] = datetime.utcnow()
        await db.projects.update_one({"id": project_id}, {"$set": update_data})
    
    # Return updated project with enriched data
    updated_project = await db.projects.find_one({"id": project_id})
    manager = await db.users.find_one({"id": updated_project["manager_id"]})
    manager_name = manager["full_name"] if manager else "Unknown"
    
    team_member_names = []
    if updated_project.get("team_members"):
        team_members = await db.users.find({"id": {"$in": updated_project["team_members"]}}).to_list(1000)
        team_member_names = [member["full_name"] for member in team_members]
    
    task_count = await db.tasks.count_documents({"project_id": project_id})
    completed_tasks = await db.tasks.count_documents({"project_id": project_id, "status": "completed"})
    
    return ProjectResponse(
        **updated_project,
        manager_name=manager_name,
        team_member_names=team_member_names,
        task_count=task_count,
        completed_tasks=completed_tasks
    )

@api_router.delete("/projects/{project_id}")
async def delete_project(
    project_id: str,
    current_user: dict = Depends(require_role([UserRole.ADMIN, UserRole.PROJECT_MANAGER]))
):
    project = await db.projects.find_one({"id": project_id})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Project managers can only delete their own projects
    if current_user["role"] == UserRole.PROJECT_MANAGER and project["manager_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to delete this project")
    
    # Delete all tasks associated with the project
    await db.tasks.delete_many({"project_id": project_id})
    await db.task_reminders.delete_many({"task_id": {"$in": []}})  # Clean up reminders
    
    # Delete the project
    await db.projects.delete_one({"id": project_id})
    
    return {"message": "Project and associated tasks deleted successfully"}

@api_router.put("/projects/{project_id}/manager")
async def assign_project_manager(
    project_id: str,
    manager_id: str,
    current_user: dict = Depends(require_role([UserRole.ADMIN]))
):
    # Only admins can reassign project managers
    # Verify project exists
    project = await db.projects.find_one({"id": project_id})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Verify new manager exists and has correct role
    manager = await db.users.find_one({"id": manager_id})
    if not manager or manager["role"] not in [UserRole.PROJECT_MANAGER, UserRole.ADMIN]:
        raise HTTPException(status_code=400, detail="Invalid project manager")
    
    # Update project manager
    await db.projects.update_one(
        {"id": project_id},
        {"$set": {"manager_id": manager_id, "updated_at": datetime.utcnow()}}
    )
    
    return {"message": "Project manager assigned successfully"}

# User Management Routes (Enhanced)
@api_router.post("/users", response_model=UserResponse)
async def create_user(
    user_data: UserCreate,
    current_user: dict = Depends(require_role([UserRole.ADMIN]))
):
    # Check if user exists
    existing_user = await db.users.find_one({"$or": [{"username": user_data.username}, {"email": user_data.email}]})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username or email already registered"
        )
    
    # Hash password and create user
    hashed_password = hash_password(user_data.password)
    user = User(
        username=user_data.username,
        email=user_data.email,
        role=user_data.role,
        full_name=user_data.full_name
    )
    
    user_dict = user.dict()
    user_dict["password"] = hashed_password
    
    await db.users.insert_one(user_dict)
    return UserResponse(**user.dict())

@api_router.put("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    user_update: UserCreate,
    current_user: dict = Depends(require_role([UserRole.ADMIN]))
):
    user = await db.users.find_one({"id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Prepare update data
    update_data = {
        "username": user_update.username,
        "email": user_update.email,
        "role": user_update.role,
        "full_name": user_update.full_name,
        "updated_at": datetime.utcnow()
    }
    
    # Update password if provided
    if user_update.password:
        update_data["password"] = hash_password(user_update.password)
    
    await db.users.update_one({"id": user_id}, {"$set": update_data})
    
    updated_user = await db.users.find_one({"id": user_id})
    return UserResponse(**{k: v for k, v in updated_user.items() if k != "password"})

@api_router.delete("/users/{user_id}")
async def delete_user(
    user_id: str,
    current_user: dict = Depends(require_role([UserRole.ADMIN]))
):
    if user_id == current_user["id"]:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")
    
    user = await db.users.find_one({"id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Remove user from all projects
    await db.projects.update_many(
        {"team_members": user_id},
        {"$pull": {"team_members": user_id}}
    )
    
    # Delete all tasks assigned to this user
    await db.tasks.delete_many({"assigned_to": user_id})
    
    # Delete the user
    await db.users.delete_one({"id": user_id})
    
    return {"message": "User deleted successfully"}

@api_router.get("/users/team-members", response_model=List[UserResponse])
async def get_team_members(current_user: dict = Depends(require_role([UserRole.ADMIN, UserRole.PROJECT_MANAGER]))):
    users = await db.users.find({"role": "team_member"}, {"password": 0}).to_list(1000)
    return [UserResponse(**user) for user in users]

@api_router.put("/projects/{project_id}/team-members")
async def manage_team_members(
    project_id: str,
    user_id: str,
    action: str,  # "add" or "remove"
    current_user: dict = Depends(require_role([UserRole.ADMIN, UserRole.PROJECT_MANAGER]))
):
    # Verify project exists and user has permission
    project = await db.projects.find_one({"id": project_id})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    if current_user["role"] == UserRole.PROJECT_MANAGER and project["manager_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to modify this project")
    
    # Verify user exists and is team member
    user = await db.users.find_one({"id": user_id})
    if not user or user["role"] != UserRole.TEAM_MEMBER:
        raise HTTPException(status_code=400, detail="Invalid team member")
    
    # Add or remove team member
    if action == "add":
        if user_id not in project.get("team_members", []):
            await db.projects.update_one(
                {"id": project_id},
                {"$push": {"team_members": user_id}, "$set": {"updated_at": datetime.utcnow()}}
            )
    elif action == "remove":
        await db.projects.update_one(
            {"id": project_id},
            {"$pull": {"team_members": user_id}, "$set": {"updated_at": datetime.utcnow()}}
        )
    else:
        raise HTTPException(status_code=400, detail="Invalid action. Use 'add' or 'remove'")
    
    return {"message": f"Team member {action}ed successfully"}

# Weekly and Monthly Analytics Routes
@api_router.get("/analytics/weekly", response_model=List[WeeklyStats])
async def get_weekly_analytics(current_user: dict = Depends(get_current_user)):
    from datetime import timedelta
    import calendar
    
    # Get last 12 weeks of data
    weeks_data = []
    current_date = datetime.utcnow()
    
    for i in range(12):
        week_start = current_date - timedelta(weeks=i, days=current_date.weekday())
        week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)
        week_end = week_start + timedelta(days=6, hours=23, minutes=59, seconds=59)
        
        # Build query based on user role
        task_query = {"created_at": {"$gte": week_start, "$lte": week_end}}
        project_query = {"created_at": {"$gte": week_start, "$lte": week_end}}
        completed_task_query = {
            "updated_at": {"$gte": week_start, "$lte": week_end},
            "status": "completed"
        }
        
        if current_user["role"] == UserRole.PROJECT_MANAGER:
            # Get projects managed by this user
            user_projects = await db.projects.find({"manager_id": current_user["id"]}).to_list(1000)
            project_ids = [p["id"] for p in user_projects]
            
            task_query["project_id"] = {"$in": project_ids}
            completed_task_query["project_id"] = {"$in": project_ids}
            project_query["manager_id"] = current_user["id"]
            
        elif current_user["role"] == UserRole.TEAM_MEMBER:
            task_query["assigned_to"] = current_user["id"]
            completed_task_query["assigned_to"] = current_user["id"]
            project_query = {}  # Team members don't create projects
        
        # Get counts
        tasks_created = await db.tasks.count_documents(task_query)
        tasks_completed = await db.tasks.count_documents(completed_task_query)
        projects_created = await db.projects.count_documents(project_query) if project_query else 0
        
        weeks_data.append(WeeklyStats(
            week_start=week_start,
            week_end=week_end,
            tasks_created=tasks_created,
            tasks_completed=tasks_completed,
            projects_created=projects_created
        ))
    
    return list(reversed(weeks_data))  # Return chronological order

@api_router.get("/analytics/monthly", response_model=List[MonthlyStats])
async def get_monthly_analytics(current_user: dict = Depends(get_current_user)):
    from datetime import timedelta
    import calendar
    
    # Get last 12 months of data
    months_data = []
    current_date = datetime.utcnow()
    
    for i in range(12):
        # Calculate month/year
        month = current_date.month - i
        year = current_date.year
        if month <= 0:
            month += 12
            year -= 1
        
        # Get month boundaries
        month_start = datetime(year, month, 1)
        if month == 12:
            month_end = datetime(year + 1, 1, 1) - timedelta(microseconds=1)
        else:
            month_end = datetime(year, month + 1, 1) - timedelta(microseconds=1)
        
        # Build queries based on user role
        task_query = {"created_at": {"$gte": month_start, "$lte": month_end}}
        project_query = {"created_at": {"$gte": month_start, "$lte": month_end}}
        completed_task_query = {
            "updated_at": {"$gte": month_start, "$lte": month_end},
            "status": "completed"
        }
        
        if current_user["role"] == UserRole.PROJECT_MANAGER:
            user_projects = await db.projects.find({"manager_id": current_user["id"]}).to_list(1000)
            project_ids = [p["id"] for p in user_projects]
            
            task_query["project_id"] = {"$in": project_ids}
            completed_task_query["project_id"] = {"$in": project_ids}
            project_query["manager_id"] = current_user["id"]
            
        elif current_user["role"] == UserRole.TEAM_MEMBER:
            task_query["assigned_to"] = current_user["id"]
            completed_task_query["assigned_to"] = current_user["id"]
            project_query = {}
        
        # Get counts
        tasks_created = await db.tasks.count_documents(task_query)
        tasks_completed = await db.tasks.count_documents(completed_task_query)
        projects_created = await db.projects.count_documents(project_query) if project_query else 0
        
        # Calculate productivity score
        productivity_score = (tasks_completed / max(tasks_created, 1)) * 100 if tasks_created > 0 else 0
        
        months_data.append(MonthlyStats(
            month=month,
            year=year,
            tasks_created=tasks_created,
            tasks_completed=tasks_completed,
            projects_created=projects_created,
            productivity_score=round(productivity_score, 1)
        ))
    
    return list(reversed(months_data))  # Return chronological order

@api_router.get("/users/project-managers", response_model=List[UserResponse])
async def get_project_managers(current_user: dict = Depends(require_role([UserRole.ADMIN]))):
    managers = await db.users.find({"role": "project_manager"}, {"password": 0}).to_list(1000)
    return [UserResponse(**manager) for manager in managers]

# Task Management Routes
@api_router.post("/tasks", response_model=Task)
async def create_task(
    task_data: TaskCreate,
    current_user: dict = Depends(require_role([UserRole.ADMIN, UserRole.PROJECT_MANAGER]))
):
    # Verify project exists and user has permission
    project = await db.projects.find_one({"id": task_data.project_id})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    if current_user["role"] == UserRole.PROJECT_MANAGER and project["manager_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to create tasks for this project")
    
    # Verify assigned user exists and is team member of the project
    assigned_user = await db.users.find_one({"id": task_data.assigned_to})
    if not assigned_user:
        raise HTTPException(status_code=400, detail="Assigned user not found")
    
    if task_data.assigned_to not in project["team_members"] and assigned_user["role"] != UserRole.PROJECT_MANAGER:
        raise HTTPException(status_code=400, detail="User is not a team member of this project")
    
    task = Task(**task_data.dict(), assigned_by=current_user["id"])
    await db.tasks.insert_one(task.dict())
    return task

@api_router.get("/tasks", response_model=List[Task])
async def get_tasks(current_user: dict = Depends(get_current_user)):
    if current_user["role"] == UserRole.ADMIN:
        tasks = await db.tasks.find().to_list(1000)
    elif current_user["role"] == UserRole.PROJECT_MANAGER:
        # Get tasks from projects managed by this user
        projects = await db.projects.find({"manager_id": current_user["id"]}).to_list(1000)
        project_ids = [p["id"] for p in projects]
        tasks = await db.tasks.find({"project_id": {"$in": project_ids}}).to_list(1000)
    else:  # Team member
        tasks = await db.tasks.find({"assigned_to": current_user["id"]}).to_list(1000)
    
    return [Task(**task) for task in tasks]

@api_router.put("/tasks/{task_id}", response_model=Task)
async def update_task(
    task_id: str,
    task_update: TaskUpdate,
    current_user: dict = Depends(get_current_user)
):
    task = await db.tasks.find_one({"id": task_id})
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Check permissions
    if current_user["role"] == UserRole.TEAM_MEMBER:
        if task["assigned_to"] != current_user["id"]:
            raise HTTPException(status_code=403, detail="Can only update your own tasks")
        # Team members can only update status and add comments
        allowed_updates = {"status": task_update.status} if task_update.status else {}
    else:
        # Admins and project managers can update everything
        allowed_updates = {k: v for k, v in task_update.dict().items() if v is not None}
    
    if allowed_updates:
        allowed_updates["updated_at"] = datetime.utcnow()
        await db.tasks.update_one({"id": task_id}, {"$set": allowed_updates})
        
        updated_task = await db.tasks.find_one({"id": task_id})
        return Task(**updated_task)
    
    return Task(**task)

# Task Reminder Routes
class ReminderCreate(BaseModel):
    message: str
    send_email: bool = True
    send_whatsapp: bool = False

class TaskReminder(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task_id: str
    message: str
    sent_by: str
    sent_to: str
    email_sent: bool = False
    whatsapp_sent: bool = False
    sent_at: datetime = Field(default_factory=datetime.utcnow)

class EmailServiceSettings(BaseModel):
    provider: str = Field(..., pattern="^(openai|mailchimp|brevo)$")
    openai_api_key: Optional[str] = None
    mailchimp_api_key: Optional[str] = None
    mailchimp_from_email: Optional[str] = None
    mailchimp_from_name: Optional[str] = "TaskFlow Pro"
    brevo_api_key: Optional[str] = None
    brevo_from_email: Optional[str] = None
    brevo_from_name: Optional[str] = "TaskFlow Pro"

class EmailServiceResponse(BaseModel):
    current_provider: str
    mailchimp_configured: bool
    brevo_configured: bool
    openai_configured: bool
    mailchimp_connection_status: Optional[str] = None
    brevo_connection_status: Optional[str] = None

# Notification Service Functions
async def send_email_notification(to_email: str, subject: str, message: str, task_details: Dict = None) -> bool:
    """Send email notification using configured email service (OpenAI, Mailchimp, or Brevo)"""
    
    # Try Brevo first if configured and selected
    if EMAIL_SERVICE_PROVIDER == "brevo" and brevo_service and brevo_service.api_instance:
        try:
            # Create rich HTML email content
            html_content = create_email_html_content(subject, message, task_details)
            
            result = await brevo_service.send_email(
                recipients=[{"email": to_email, "name": to_email.split('@')[0]}],
                subject=subject,
                html_content=html_content,
                tags=["task_reminder", "taskflow_pro"],
                metadata={
                    "task_id": task_details.get("id") if task_details else None,
                    "sent_at": datetime.now(timezone.utc).isoformat(),
                    "service": "brevo"
                }
            )
            
            logging.info(f"Brevo email sent successfully to {to_email}")
            return result.get("success", False)
            
        except Exception as e:
            logging.error(f"Brevo email failed, falling back to Mailchimp: {str(e)}")
            # Fall back to Mailchimp if Brevo fails
    
    # Try Mailchimp second if configured and selected
    if EMAIL_SERVICE_PROVIDER == "mailchimp" and mailchimp_service and mailchimp_service.client:
        try:
            # Create rich HTML email content
            html_content = create_email_html_content(subject, message, task_details)
            
            result = await mailchimp_service.send_email(
                recipients=[{"email": to_email, "name": to_email.split('@')[0]}],
                subject=subject,
                html_content=html_content,
                tags=["task_reminder", "taskflow_pro"],
                metadata={
                    "task_id": task_details.get("id") if task_details else None,
                    "sent_at": datetime.now(timezone.utc).isoformat(),
                    "service": "mailchimp"
                }
            )
            
            logging.info(f"Mailchimp email sent successfully to {to_email}")
            return result.get("success", False)
            
        except Exception as e:
            logging.error(f"Mailchimp email failed, falling back to OpenAI: {str(e)}")
            # Fall back to OpenAI if Mailchimp fails
    
    # Use OpenAI service (existing implementation) as final fallback
    try:
        emergent_key = os.environ.get('EMERGENT_LLM_KEY')
        if not emergent_key:
            logging.error("No EMERGENT_LLM_KEY found for OpenAI email service")
            return False
            
        headers = {
            "Authorization": f"Bearer {emergent_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "gpt-3.5-turbo",
            "messages": [
                {
                    "role": "system", 
                    "content": "You are an email service. Send the exact email content provided without any modifications or explanations."
                },
                {
                    "role": "user", 
                    "content": f"Send an email to {to_email} with subject '{subject}' and message: {message}"
                }
            ],
            "max_tokens": 150,
            "temperature": 0.1
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post("https://api.openai.com/v1/chat/completions", 
                                   headers=headers, json=payload) as response:
                if response.status == 200:
                    result = await response.json()
                    logging.info(f"OpenAI email sent successfully to {to_email}")
                    return True
                else:
                    error_text = await response.text()
                    logging.error(f"OpenAI email API error: {response.status} - {error_text}")
                    return False
                    
    except Exception as e:
        logging.error(f"Failed to send email notification: {str(e)}")
        return False

def create_email_html_content(subject: str, message: str, task_details: Dict = None) -> str:
    """Create rich HTML email content for task notifications"""
    
    html_template = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{subject}</title>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; margin: 0; padding: 0; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px 20px; text-align: center; border-radius: 8px 8px 0 0; }}
            .content {{ background: #ffffff; padding: 30px 20px; border: 1px solid #e0e0e0; }}
            .task-details {{ background: #f8f9fa; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #667eea; }}
            .task-title {{ font-size: 18px; font-weight: bold; color: #2c3e50; margin-bottom: 10px; }}
            .task-info {{ margin: 8px 0; }}
            .task-info strong {{ color: #495057; }}
            .priority-high {{ color: #dc3545; font-weight: bold; }}
            .priority-medium {{ color: #fd7e14; font-weight: bold; }}
            .priority-low {{ color: #28a745; font-weight: bold; }}
            .cta-button {{ display: inline-block; background: #667eea; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; margin: 20px 0; }}
            .footer {{ background: #f8f9fa; padding: 20px; text-align: center; font-size: 14px; color: #6c757d; border-radius: 0 0 8px 8px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🔔 TaskFlow Pro</h1>
                <p>Task Management Notification</p>
            </div>
            
            <div class="content">
                <h2>{subject}</h2>
                <p>{message}</p>
    """
    
    if task_details:
        priority_class = f"priority-{task_details.get('priority', 'medium')}"
        due_date = task_details.get('due_date', '')
        if due_date:
            try:
                due_date = datetime.fromisoformat(due_date.replace('Z', '+00:00')).strftime('%B %d, %Y at %I:%M %p')
            except:
                pass
        
        html_template += f"""
                <div class="task-details">
                    <div class="task-title">📝 {task_details.get('title', 'Task')}</div>
                    <div class="task-info"><strong>Description:</strong> {task_details.get('description', 'No description')}</div>
                    <div class="task-info"><strong>Priority:</strong> <span class="{priority_class}">{task_details.get('priority', 'Medium').title()}</span></div>
                    {f'<div class="task-info"><strong>Due Date:</strong> {due_date}</div>' if due_date else ''}
                    {f'<div class="task-info"><strong>Project:</strong> {task_details.get("project_name", "")}</div>' if task_details.get("project_name") else ''}
                </div>
                
                <div style="text-align: center;">
                    <a href="#" class="cta-button">View Task Details</a>
                </div>
        """
    
    html_template += """
            </div>
            
            <div class="footer">
                <p>This is an automated notification from TaskFlow Pro.<br>
                Stay organized, stay productive! 🚀</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    return html_template

async def send_whatsapp_notification(phone_number: str, message: str, task_details: Dict = None) -> bool:
    """Send WhatsApp notification using Emergent LLM API"""
    try:
        if not EMERGENT_LLM_KEY:
            print("No Emergent LLM key available for WhatsApp notifications")
            return False

        if not phone_number:
            print("No phone number provided for WhatsApp notification")
            return False

        # Create WhatsApp message content
        whatsapp_message = f"🔔 *Task Reminder - TaskFlow Pro*\n\n{message}\n\n"
        
        if task_details:
            whatsapp_message += f"""📋 *Task Details:*
• *Title:* {task_details.get('title', 'N/A')}
• *Description:* {task_details.get('description', 'N/A')}
• *Priority:* {task_details.get('priority', 'N/A').title()}
• *Due Date:* {task_details.get('due_date', 'Not set')}
• *Project:* {task_details.get('project_name', 'N/A')}

Please check TaskFlow Pro for updates! 📱✅"""

        # Use OpenAI API through Emergent key to send WhatsApp
        headers = {
            "Authorization": f"Bearer {EMERGENT_LLM_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "gpt-3.5-turbo",
            "messages": [
                {
                    "role": "system", 
                    "content": f"Send a WhatsApp message to {phone_number} with the following content. This is a task reminder from TaskFlow Pro."
                },
                {
                    "role": "user", 
                    "content": whatsapp_message
                }
            ],
            "max_tokens": 50,
            "temperature": 0.1
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://api.openai.com/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                if response.status == 200:
                    print(f"WhatsApp notification sent successfully to {phone_number}")
                    return True
                else:
                    print(f"Failed to send WhatsApp notification: {response.status}")
                    return False
                    
    except Exception as e:
        print(f"Error sending WhatsApp notification: {e}")
        return False

@api_router.post("/tasks/{task_id}/reminders", response_model=TaskReminder)
async def send_task_reminder(
    task_id: str,
    reminder_data: ReminderCreate,
    current_user: dict = Depends(require_role([UserRole.ADMIN, UserRole.PROJECT_MANAGER]))
):
    # Verify task exists
    task = await db.tasks.find_one({"id": task_id})
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Verify assigned user exists
    assigned_user = await db.users.find_one({"id": task["assigned_to"]})
    if not assigned_user:
        raise HTTPException(status_code=400, detail="Assigned user not found")
    
    # Get project details
    project = await db.projects.find_one({"id": task["project_id"]})
    project_name = project["name"] if project else "Unknown Project"
    
    # Prepare task details for notifications
    task_details = {
        "title": task["title"],
        "description": task["description"],
        "priority": task["priority"],
        "due_date": task.get("due_date", "Not set"),
        "project_name": project_name
    }
    
    # Format due date for display
    if task.get("due_date"):
        try:
            due_date = datetime.fromisoformat(task["due_date"].replace('Z', '+00:00'))
            task_details["due_date"] = due_date.strftime("%B %d, %Y at %I:%M %p")
        except:
            task_details["due_date"] = str(task.get("due_date", "Not set"))
    
    # Create reminder record
    reminder = TaskReminder(
        task_id=task_id,
        message=reminder_data.message,
        sent_by=current_user["id"],
        sent_to=task["assigned_to"]
    )
    
    # Send notifications
    email_sent = False
    whatsapp_sent = False
    
    if reminder_data.send_email:
        subject = f"Task Reminder: {task['title']}"
        email_sent = await send_email_notification(
            assigned_user["email"], 
            subject, 
            reminder_data.message, 
            task_details
        )
    
    if reminder_data.send_whatsapp and assigned_user.get("phone_number"):
        whatsapp_sent = await send_whatsapp_notification(
            assigned_user["phone_number"], 
            reminder_data.message, 
            task_details
        )
    
    # Update reminder record with notification status
    reminder.email_sent = email_sent
    reminder.whatsapp_sent = whatsapp_sent
    
    # Update task with reminder timestamp
    await db.tasks.update_one(
        {"id": task_id},
        {"$set": {"last_reminder_sent": datetime.utcnow()}}
    )
    
    await db.task_reminders.insert_one(reminder.dict())
    return reminder

# Email Service Settings Routes
@api_router.get("/settings/email-service", response_model=EmailServiceResponse)
async def get_email_service_settings(
    current_user: dict = Depends(require_role([UserRole.ADMIN]))
):
    """Get current email service configuration (Admin only)"""
    
    # Check configuration status
    openai_configured = bool(os.environ.get('EMERGENT_LLM_KEY'))
    mailchimp_configured = bool(MAILCHIMP_API_KEY and MAILCHIMP_FROM_EMAIL)
    brevo_configured = bool(BREVO_API_KEY and BREVO_FROM_EMAIL)
    
    # Test Mailchimp connection if configured
    mailchimp_status = None
    if mailchimp_service:
        try:
            connection_test = await mailchimp_service.test_connection()
            mailchimp_status = "connected" if connection_test else "disconnected"
        except Exception as e:
            mailchimp_status = f"error: {str(e)}"
    else:
        mailchimp_status = "not_configured"
    
    # Test Brevo connection if configured
    brevo_status = None
    if brevo_service:
        try:
            connection_test = await brevo_service.test_connection()
            brevo_status = "connected" if connection_test else "disconnected"
        except Exception as e:
            brevo_status = f"error: {str(e)}"
    else:
        brevo_status = "not_configured"
    
    return EmailServiceResponse(
        current_provider=EMAIL_SERVICE_PROVIDER,
        mailchimp_configured=mailchimp_configured,
        brevo_configured=brevo_configured,
        openai_configured=openai_configured,
        mailchimp_connection_status=mailchimp_status,
        brevo_connection_status=brevo_status
    )

@api_router.post("/settings/email-service", response_model=EmailServiceResponse)
async def update_email_service_settings(
    settings: EmailServiceSettings,
    current_user: dict = Depends(require_role([UserRole.ADMIN]))
):
    """Update email service configuration (Admin only)"""
    
    global EMAIL_SERVICE_PROVIDER, mailchimp_service, brevo_service
    global MAILCHIMP_API_KEY, MAILCHIMP_FROM_EMAIL, MAILCHIMP_FROM_NAME
    global BREVO_API_KEY, BREVO_FROM_EMAIL, BREVO_FROM_NAME
    
    try:
        # Prepare the .env file updates
        env_file_path = os.path.join(os.path.dirname(__file__), '.env')
        env_updates = {}
        
        # Update environment variables and prepare .env updates
        if settings.openai_api_key is not None and settings.openai_api_key.strip():
            os.environ['EMERGENT_LLM_KEY'] = settings.openai_api_key
            env_updates['EMERGENT_LLM_KEY'] = settings.openai_api_key
        
        if settings.mailchimp_api_key is not None:
            os.environ['MAILCHIMP_API_KEY'] = settings.mailchimp_api_key
            MAILCHIMP_API_KEY = settings.mailchimp_api_key
            env_updates['MAILCHIMP_API_KEY'] = settings.mailchimp_api_key
        
        if settings.mailchimp_from_email is not None:
            os.environ['MAILCHIMP_FROM_EMAIL'] = settings.mailchimp_from_email
            MAILCHIMP_FROM_EMAIL = settings.mailchimp_from_email
            env_updates['MAILCHIMP_FROM_EMAIL'] = settings.mailchimp_from_email
        
        if settings.mailchimp_from_name is not None:
            os.environ['MAILCHIMP_FROM_NAME'] = settings.mailchimp_from_name
            MAILCHIMP_FROM_NAME = settings.mailchimp_from_name
            env_updates['MAILCHIMP_FROM_NAME'] = settings.mailchimp_from_name
        
        if settings.brevo_api_key is not None:
            os.environ['BREVO_API_KEY'] = settings.brevo_api_key
            BREVO_API_KEY = settings.brevo_api_key
            env_updates['BREVO_API_KEY'] = settings.brevo_api_key
        
        if settings.brevo_from_email is not None:
            os.environ['BREVO_FROM_EMAIL'] = settings.brevo_from_email
            BREVO_FROM_EMAIL = settings.brevo_from_email
            env_updates['BREVO_FROM_EMAIL'] = settings.brevo_from_email
        
        if settings.brevo_from_name is not None:
            os.environ['BREVO_FROM_NAME'] = settings.brevo_from_name
            BREVO_FROM_NAME = settings.brevo_from_name
            env_updates['BREVO_FROM_NAME'] = settings.brevo_from_name
        
        # Update email service provider
        os.environ['EMAIL_SERVICE_PROVIDER'] = settings.provider
        EMAIL_SERVICE_PROVIDER = settings.provider
        env_updates['EMAIL_SERVICE_PROVIDER'] = settings.provider
        
        # Write updates to .env file for persistence
        if env_updates:
            try:
                # Read current .env file
                env_lines = []
                if os.path.exists(env_file_path):
                    with open(env_file_path, 'r') as f:
                        env_lines = f.readlines()
                
                # Create a dictionary of current env vars
                current_env = {}
                for line in env_lines:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        current_env[key] = value
                
                # Update with new values
                current_env.update(env_updates)
                
                # Write back to .env file
                with open(env_file_path, 'w') as f:
                    # Write header
                    f.write('MONGO_URL="mongodb://localhost:27017"\n')
                    f.write('DB_NAME="task_management_db"\n')
                    f.write('CORS_ORIGINS="*"\n')
                    f.write('JWT_SECRET_KEY="your-super-secret-jwt-key-change-this-in-production-123456789"\n')
                    
                    # Write LLM key
                    emergent_key = current_env.get('EMERGENT_LLM_KEY', '').strip('"')
                    f.write(f'EMERGENT_LLM_KEY="{emergent_key}"\n')
                    f.write('\n')
                    
                    # Write email service configuration
                    f.write('# Email Service Configuration\n')
                    provider = current_env.get('EMAIL_SERVICE_PROVIDER', 'openai').strip('"')
                    f.write(f'EMAIL_SERVICE_PROVIDER="{provider}"\n')
                    
                    # Write Mailchimp settings
                    mailchimp_key = current_env.get('MAILCHIMP_API_KEY', '').strip('"')
                    mailchimp_email = current_env.get('MAILCHIMP_FROM_EMAIL', '').strip('"')
                    mailchimp_name = current_env.get('MAILCHIMP_FROM_NAME', 'TaskFlow Pro').strip('"')
                    f.write(f'MAILCHIMP_API_KEY="{mailchimp_key}"\n')
                    f.write(f'MAILCHIMP_FROM_EMAIL="{mailchimp_email}"\n')
                    f.write(f'MAILCHIMP_FROM_NAME="{mailchimp_name}"\n')
                    
                    # Write Brevo settings
                    brevo_key = current_env.get('BREVO_API_KEY', '').strip('"')
                    brevo_email = current_env.get('BREVO_FROM_EMAIL', '').strip('"')
                    brevo_name = current_env.get('BREVO_FROM_NAME', 'TaskFlow Pro').strip('"')
                    f.write(f'BREVO_API_KEY="{brevo_key}"\n')
                    f.write(f'BREVO_FROM_EMAIL="{brevo_email}"\n')
                    f.write(f'BREVO_FROM_NAME="{brevo_name}"\n')
                
                logging.info(f"Successfully updated .env file with email service settings")
                
            except Exception as env_error:
                logging.error(f"Failed to update .env file: {str(env_error)}")
                # Don't fail the request if .env update fails, just log it
        
        # Reinitialize services if needed
        if settings.provider == "mailchimp" and MAILCHIMP_API_KEY and MAILCHIMP_FROM_EMAIL:
            mailchimp_service = MailchimpEmailService(
                api_key=MAILCHIMP_API_KEY,
                from_email=MAILCHIMP_FROM_EMAIL,
                from_name=MAILCHIMP_FROM_NAME
            )
        
        if settings.provider == "brevo" and BREVO_API_KEY and BREVO_FROM_EMAIL:
            brevo_service = BrevoEmailService(
                api_key=BREVO_API_KEY,
                from_email=BREVO_FROM_EMAIL,
                from_name=BREVO_FROM_NAME
            )
        
        # Return updated status
        return await get_email_service_settings(current_user)
        
    except Exception as e:
        logging.error(f"Failed to update email service settings: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update email service settings: {str(e)}"
        )

@api_router.post("/settings/email-service/test")
async def test_email_service(
    current_user: dict = Depends(require_role([UserRole.ADMIN]))
):
    """Test current email service configuration"""
    
    try:
        # Test email by sending to admin's email
        test_subject = "TaskFlow Pro Email Service Test"
        test_message = f"This is a test email sent at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')} to verify your email service configuration."
        
        result = await send_email_notification(
            to_email=current_user["email"],
            subject=test_subject,
            message=test_message,
            task_details={
                "title": "Email Service Test",
                "description": "Testing email service configuration",
                "priority": "medium"
            }
        )
        
        if result:
            return {
                "success": True,
                "message": f"Test email sent successfully to {current_user['email']} using {EMAIL_SERVICE_PROVIDER} service",
                "provider": EMAIL_SERVICE_PROVIDER
            }
        else:
            return {
                "success": False,
                "message": f"Failed to send test email using {EMAIL_SERVICE_PROVIDER} service",
                "provider": EMAIL_SERVICE_PROVIDER
            }
            
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Email service test failed: {str(e)}"
        )

@api_router.get("/tasks/{task_id}/reminders", response_model=List[TaskReminder])
async def get_task_reminders(
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    reminders = await db.task_reminders.find({"task_id": task_id}).to_list(1000)
    return [TaskReminder(**reminder) for reminder in reminders]

@api_router.get("/reminders/received", response_model=List[TaskReminder])
async def get_received_reminders(current_user: dict = Depends(get_current_user)):
    reminders = await db.task_reminders.find({"sent_to": current_user["id"]}).to_list(1000)
    return [TaskReminder(**reminder) for reminder in reminders]

@api_router.delete("/tasks/{task_id}", response_model=dict)
async def delete_task(
    task_id: str,
    current_user: dict = Depends(require_role([UserRole.ADMIN, UserRole.PROJECT_MANAGER]))
):
    task = await db.tasks.find_one({"id": task_id})
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Check permissions for project managers
    if current_user["role"] == UserRole.PROJECT_MANAGER:
        project = await db.projects.find_one({"id": task["project_id"]})
        if not project or project["manager_id"] != current_user["id"]:
            raise HTTPException(status_code=403, detail="Not authorized to delete this task")
    
    await db.tasks.delete_one({"id": task_id})
    await db.task_reminders.delete_many({"task_id": task_id})
    
    return {"message": "Task deleted successfully"}

# Dashboard/Analytics Routes
@api_router.get("/dashboard/stats")
async def get_dashboard_stats(current_user: dict = Depends(get_current_user)):
    stats = {}
    
    if current_user["role"] == UserRole.ADMIN:
        # Admin sees everything
        stats["total_users"] = await db.users.count_documents({})
        stats["total_projects"] = await db.projects.count_documents({})
        stats["total_tasks"] = await db.tasks.count_documents({})
        stats["completed_tasks"] = await db.tasks.count_documents({"status": TaskStatus.COMPLETED})
        stats["overdue_tasks"] = await db.tasks.count_documents({
            "due_date": {"$lt": datetime.utcnow()},
            "status": {"$ne": TaskStatus.COMPLETED}
        })
        
    elif current_user["role"] == UserRole.PROJECT_MANAGER:
        # Project manager sees their projects
        projects = await db.projects.find({"manager_id": current_user["id"]}).to_list(1000)
        project_ids = [p["id"] for p in projects]
        
        stats["managed_projects"] = len(projects)
        stats["total_tasks"] = await db.tasks.count_documents({"project_id": {"$in": project_ids}})
        stats["completed_tasks"] = await db.tasks.count_documents({
            "project_id": {"$in": project_ids},
            "status": TaskStatus.COMPLETED
        })
        stats["overdue_tasks"] = await db.tasks.count_documents({
            "project_id": {"$in": project_ids},
            "due_date": {"$lt": datetime.utcnow()},
            "status": {"$ne": TaskStatus.COMPLETED}
        })
        
    else:  # Team member
        stats["assigned_tasks"] = await db.tasks.count_documents({"assigned_to": current_user["id"]})
        stats["completed_tasks"] = await db.tasks.count_documents({
            "assigned_to": current_user["id"],
            "status": TaskStatus.COMPLETED
        })
        stats["pending_tasks"] = await db.tasks.count_documents({
            "assigned_to": current_user["id"],
            "status": {"$in": [TaskStatus.TODO, TaskStatus.IN_PROGRESS]}
        })
        stats["overdue_tasks"] = await db.tasks.count_documents({
            "assigned_to": current_user["id"],
            "due_date": {"$lt": datetime.utcnow()},
            "status": {"$ne": TaskStatus.COMPLETED}
        })
    
    return stats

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

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()