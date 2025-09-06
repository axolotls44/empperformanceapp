#!/usr/bin/env python3
"""
Demo data setup script for Task Management System
Creates demo users, projects, and tasks for testing
"""

import asyncio
import sys
import os
from datetime import datetime, timedelta
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).parent / 'backend'
sys.path.append(str(backend_dir))

from motor.motor_asyncio import AsyncIOMotorClient
from passlib.context import CryptContext
from dotenv import load_dotenv

# Load environment variables
load_dotenv(backend_dir / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
db_name = os.environ['DB_NAME']

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

async def setup_demo_data():
    """Set up demo users, projects, and tasks"""
    client = AsyncIOMotorClient(mongo_url)
    db = client[db_name]
    
    try:
        print("🔄 Setting up demo data...")
        
        # Clear existing data
        await db.users.delete_many({})
        await db.projects.delete_many({})
        await db.tasks.delete_many({})
        print("✅ Cleared existing data")
        
        # Create demo users
        users = [
            {
                "id": "admin-001",
                "username": "admin",
                "email": "admin@taskflowpro.com",
                "password": hash_password("admin123"),
                "role": "admin",
                "full_name": "System Administrator",
                "phone_number": "+1-555-0001",
                "is_active": True,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            },
            {
                "id": "manager-001",
                "username": "manager",
                "email": "manager@taskflowpro.com", 
                "password": hash_password("manager123"),
                "role": "project_manager",
                "full_name": "John Smith",
                "phone_number": "+1-555-0101",
                "is_active": True,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            },
            {
                "id": "manager-002",
                "username": "sarah",
                "email": "sarah@taskflowpro.com",
                "password": hash_password("sarah123"),
                "role": "project_manager", 
                "full_name": "Sarah Johnson",
                "phone_number": "+1-555-0102",
                "is_active": True,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            },
            {
                "id": "member-001",
                "username": "member",
                "email": "member@taskflowpro.com",
                "password": hash_password("member123"),
                "role": "team_member",
                "full_name": "Alice Brown",
                "phone_number": "+1-555-0201",
                "is_active": True,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            },
            {
                "id": "member-002",
                "username": "bob",
                "email": "bob@taskflowpro.com",
                "password": hash_password("bob123"),
                "role": "team_member",
                "full_name": "Bob Wilson",
                "phone_number": "+1-555-0202",
                "is_active": True,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            },
            {
                "id": "member-003",
                "username": "carol",
                "email": "carol@taskflowpro.com",
                "password": hash_password("carol123"),
                "role": "team_member",
                "full_name": "Carol Davis",
                "phone_number": "+1-555-0203",
                "is_active": True,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            },
            {
                "id": "member-004",
                "username": "sudhakar",
                "email": "sudhakar.jadhav2012@gmail.com",
                "password": hash_password("sudhakar123"),
                "role": "team_member",
                "full_name": "Sudhakar Jadhav",
                "phone_number": "+91-9527074444",
                "is_active": True,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }
        ]
        
        await db.users.insert_many(users)
        print(f"✅ Created {len(users)} demo users")
        
        # Create demo projects
        projects = [
            {
                "id": "project-001",
                "name": "E-commerce Website Redesign",
                "description": "Complete redesign of the company's e-commerce platform with modern UI/UX",
                "deadline": datetime.utcnow() + timedelta(days=45),
                "manager_id": "manager-001",
                "team_members": ["member-001", "member-002", "member-004"],
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            },
            {
                "id": "project-002", 
                "name": "Mobile App Development",
                "description": "Develop a cross-platform mobile application for iOS and Android",
                "deadline": datetime.utcnow() + timedelta(days=60),
                "manager_id": "manager-002",
                "team_members": ["member-002", "member-003", "member-004"],
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            },
            {
                "id": "project-003",
                "name": "Data Analytics Dashboard",
                "description": "Build a comprehensive analytics dashboard for business intelligence",
                "deadline": datetime.utcnow() + timedelta(days=30),
                "manager_id": "manager-001",
                "team_members": ["member-001", "member-003"],
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }
        ]
        
        await db.projects.insert_many(projects)
        print(f"✅ Created {len(projects)} demo projects")
        
        # Create demo tasks
        tasks = [
            # E-commerce Website Redesign tasks
            {
                "id": "task-001",
                "title": "User Research and Analysis",
                "description": "Conduct user interviews and analyze current website usage patterns",
                "project_id": "project-001",
                "assigned_to": "member-001",
                "assigned_by": "manager-001",
                "status": "completed",
                "priority": "high",
                "due_date": datetime.utcnow() + timedelta(days=7),
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            },
            {
                "id": "task-002",
                "title": "Design Wireframes and Mockups",
                "description": "Create detailed wireframes and high-fidelity mockups for all pages",
                "project_id": "project-001",
                "assigned_to": "member-002",
                "assigned_by": "manager-001",
                "status": "in_progress",
                "priority": "high",
                "due_date": datetime.utcnow() + timedelta(days=14),
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            },
            {
                "id": "task-003",
                "title": "Frontend Implementation",
                "description": "Implement the new design using React and modern CSS frameworks",
                "project_id": "project-001",
                "assigned_to": "member-001",
                "assigned_by": "manager-001",
                "status": "to_do",
                "priority": "medium",
                "due_date": datetime.utcnow() + timedelta(days=21),
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            },
            
            # Mobile App Development tasks
            {
                "id": "task-004",
                "title": "Technical Architecture Design",
                "description": "Design the technical architecture and choose appropriate frameworks",
                "project_id": "project-002",
                "assigned_to": "member-002",
                "assigned_by": "manager-002",
                "status": "completed",
                "priority": "urgent",
                "due_date": datetime.utcnow() + timedelta(days=5),
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            },
            {
                "id": "task-005",
                "title": "User Authentication Module",
                "description": "Implement secure user authentication with social login options",
                "project_id": "project-002",
                "assigned_to": "member-003",
                "assigned_by": "manager-002",
                "status": "in_progress",
                "priority": "high",
                "due_date": datetime.utcnow() + timedelta(days=10),
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            },
            {
                "id": "task-006",
                "title": "API Integration",
                "description": "Integrate with backend APIs and handle data synchronization",
                "project_id": "project-002",
                "assigned_to": "member-002",
                "assigned_by": "manager-002",
                "status": "blocked",
                "priority": "medium",
                "due_date": datetime.utcnow() + timedelta(days=15),
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            },
            
            # Data Analytics Dashboard tasks
            {
                "id": "task-007",
                "title": "Data Source Analysis",
                "description": "Analyze available data sources and define data models",
                "project_id": "project-003",
                "assigned_to": "member-001",
                "assigned_by": "manager-001",
                "status": "completed",
                "priority": "high",
                "due_date": datetime.utcnow() - timedelta(days=2),  # Overdue
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            },
            {
                "id": "task-008",
                "title": "Dashboard UI Components",
                "description": "Build reusable UI components for charts and data visualization",
                "project_id": "project-003",
                "assigned_to": "member-003",
                "assigned_by": "manager-001",
                "status": "to_do",
                "priority": "medium",
                "due_date": datetime.utcnow() + timedelta(days=8),
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            },
            {
                "id": "task-009",
                "title": "Real-time Data Processing",
                "description": "Implement real-time data processing and streaming capabilities",
                "project_id": "project-003",
                "assigned_to": "member-001",
                "assigned_by": "manager-001",
                "status": "to_do",
                "priority": "low",
                "due_date": datetime.utcnow() + timedelta(days=20),
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            },
            
            # Additional tasks for Sudhakar (for notification testing)
            {
                "id": "task-010",
                "title": "Email Service Integration Testing",
                "description": "Test Brevo, Mailchimp, and OpenAI email integration for notifications",
                "project_id": "project-001",
                "assigned_to": "member-004",  # Sudhakar
                "assigned_by": "manager-001",
                "status": "in_progress",
                "priority": "high",
                "due_date": datetime.utcnow() + timedelta(days=3),
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            },
            {
                "id": "task-011",
                "title": "WhatsApp Notification Setup",
                "description": "Configure and test WhatsApp notification system for task reminders",
                "project_id": "project-002",
                "assigned_to": "member-004",  # Sudhakar
                "assigned_by": "manager-002",
                "status": "to_do",
                "priority": "urgent",
                "due_date": datetime.utcnow() + timedelta(days=1),
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            },
            {
                "id": "task-012",
                "title": "Profile Management Enhancement",
                "description": "Test and validate profile update functionality with phone numbers",
                "project_id": "project-003",
                "assigned_to": "member-004",  # Sudhakar
                "assigned_by": "manager-001",
                "status": "to_do",
                "priority": "medium",
                "due_date": datetime.utcnow() + timedelta(days=5),
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }
        ]
        
        await db.tasks.insert_many(tasks)
        print(f"✅ Created {len(tasks)} demo tasks")
        
        print("\n🎉 Demo data setup completed successfully!")
        print("\n📋 Demo Login Credentials:")
        print("Admin: admin / admin123")
        print("Project Manager: manager / manager123")
        print("Project Manager: sarah / sarah123")
        print("Team Member: member / member123")
        print("Team Member: bob / bob123")
        print("Team Member: carol / carol123")
        print("Team Member: sudhakar / sudhakar123 (for notification testing)")
        print("\n📧 Email Test Data:")
        print("- admin@taskflowpro.com")
        print("- manager@taskflowpro.com")
        print("- sudhakar.jadhav2012@gmail.com (real email for testing)")
        print("\n📱 Phone Numbers for WhatsApp Testing:")
        print("- Admin: +1-555-0001")
        print("- Manager: +1-555-0101")
        print("- Sudhakar: +91-9527074444 (real number)")
        
        # Create summary statistics
        total_users = len(users)
        total_projects = len(projects)
        total_tasks = len(tasks)
        
        print(f"\n📊 Data Summary:")
        print(f"- {total_users} users created")
        print(f"- {total_projects} projects created")
        print(f"- {total_tasks} tasks created")
        print(f"- All users have phone numbers for notification testing")
        print(f"- Sudhakar has real email/phone for actual notification delivery")
        
    except Exception as e:
        print(f"❌ Error setting up demo data: {e}")
        return False
    finally:
        client.close()
    
    return True

if __name__ == "__main__":
    asyncio.run(setup_demo_data())