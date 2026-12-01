# Taskora - An AI-Driven Project Management Platform

Taskora is a complete project management platform that helps individuals and teams to organize their projects, manage their tasks, collaborate, and become more productive with the help of AI-driven assistance.

The idea behind Taskora is to go beyond traditional project management software by combining project organization, team collaboration, task planning with intelligence, and productivity insight into one platform.

---

## Description

Taskora aims to provide a single workspace for teams to:

- Organize projects and tasks.
- Collaborate with other members of their teams.
- Manage workspaces and their permissions.
- Track their project progress.
- Prioritize their tasks.
- Generate task plans with AI and get insight about their projects.

---

## Technology Stack

### Frontend
- React.js
- Vite
- Tailwind CSS
- Lucide React
- Recharts
- dnd-kit

### Backend
- Python
- FastAPI
- PyMongo (AsyncMongoClient)

### Database
- MongoDB

### Authentication and Security
- JWT Authentication
- bcrypt Hashing
- Role-Based Access Control (RBAC)

### AI Integration
- Google Gemini API (planned)

### Real-Time Collaboration
- Socket.IO (planned)

---

## Features

### 1. User Authentication
- User registration
- User login
- JWT-based authentication
- Protected API endpoints
- User profile management
- Password change
- Logout and token revocation

### 2. Project Management
- Creation of projects
- Projects retrieval
- Projects updating
- Projects deletion
- Project status management
- Project-specific task management

### 3. Task Management
- Creating, retrieving, updating and deleting tasks
- Task status management
- Priority management
- Due dates
- Project-specific tasks organization

### 4. Workspace and Team Collaboration
- Creation of workspaces
- Updating workspace information
- Workspace ownership
- Team member management
- Member roles (Owner, Admin, Member)
- Permission management according to roles
- Project management within workspaces

### 5. Advanced Task Management
Future features:

- Assigning tasks to specific team members
- Multiple assignees of the task
- Comments for tasks
- History of activity on the task
- Labels and categories for the tasks
- Dependencies between tasks
- Subtasks creation
- Checklists
- Searching and filtering tasks
- Sorting and pagination
- Files attachment
- Reminders for due dates

### 6. AI-powered productivity
Future AI features:

- Tasks generation based on project description
- Tasks prioritization
- Smart tasks planning
- Deadline suggestions
- Project risk detection
- Bottlenecks detection
- Productivity analysis
- Projects summarization by AI

### 7. Analytics & Collaboration
Future features:

- Dashboards with progress of the projects
- Task completion analytics
- Team productivity analytics
- Activity feed
- Notifications
- Real-time task updates

---

## How to Get Started

### Prerequisites

Ensure that you have the following installed on your machine:

- Python 3.10+
- Node.js & npm
- MongoDB Community Server
- Git

---

## Setting Up Backend

### Step 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/Taskora.git
cd Taskora
```

### Step 2. Go to Backend folder

```powershell
cd Backend
```

### Step 3. Create a virtual environment

```powershell
python -m venv .venv
```

### Step 4. Activate the virtual environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 5. Install dependencies

```powershell
pip install -r requirements.txt
```

### Step 6. Set up environment variables

Create a `.env` file in the `Backend` folder.

```env
APP_NAME=Taskora
APP_VERSION=1.0.0
DEBUG=True

MONGODB_URL=mongodb://localhost:27017
DATABASE_NAME=Taskora

SECRET_KEY=your_secure_secret_key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

> Do not commit the `.env` file.

### Step 7. Run the server

```powershell
python -m uvicorn app.main:app --reload
```

Backend will start running at:

http://127.0.0.1:8000

### Step 8. API documentation

FastAPI will generate API documentation for you.

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

---

## Frontend Setup

### 1. Go to the frontend folder

```powershell
cd frontend
```

### 2. Install dependencies

```powershell
npm install
```

### 3. Run the development server

```powershell
npm run dev
```

Frontend can be found at http://localhost:5173

---

## API modules

| Module name | Functionality |
|---|---|
| Authentication | Registration, Login, Profile & Tokens Management |
| Projects | Project CRUD & Project Organization |
| Tasks | Task CRUD, Statuses, Priorities, Deadlines |
| Workspaces | Workspace management and members |
| Team | Members management and role-based permission |
| AI | Intelligent Planning & Task Recommendation (planned) |
| Analytics | Insights on project and productivity (planned) |

---

## DB collections

Taskora is currently using MongoDB collections as a database.

| Collection Name | Functionality |
|---|---|
| `User` | User accounts and authentication |
| `Project` | Projects details and ownership |
| `Task` | Tasks details and projects relationship |
| `Workspace` | Workspaces details and team member |
| `RevokedToken` | Revoked JWT tokens |

---

## Vision

Taskora wants to make project management more intelligent, collaborative and effortless.

In comparison to simple task tracking, Taskora will provide teams with insight on what needs to be done, what priorities to set, what could go wrong and how to advance projects.

---

## License

This project is currently in development stage.
