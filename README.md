# Django + Tkinter Integrated Management System

## Project Overview

This project is an integrated Full-Stack Management System developed using Python, Django, and Tkinter.

It combines a Django Web Application and a Tkinter Administrative Dashboard to provide web-based and desktop-based system management.

The Django application handles the backend logic, database operations, web interface, and API endpoints, while the Tkinter dashboard provides a desktop interface that communicates with Django through HTTP requests.

## Technologies Used

- **Python** – Main programming language
- **Django** – Web framework and backend
- **Tkinter** – Desktop graphical user interface
- **SQLite** – Database
- **Django ORM** – Database operations
- **Requests** – HTTP communication between Tkinter and Django
- **Pillow** – Image processing
- **HTML and CSS** – Web interface design

## Project Structure

```text
Python Finals Django_Tkinter/
│
├── core/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── inventory/
│   ├── migrations/
│   ├── templates/
│   ├── static/
│   │   └── css/
│   ├── templatetags/
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   ├── forms.py
│   └── admin.py
│
├── dashboard_admin.py
├── manage.py
├── requirements.txt
├── README.md
└── .gitignore
```

## Main Components

### 1. Django Web Application

The Django application handles the backend functionality, web pages, routing, forms, and database operations.

### 2. Tkinter Administrative Dashboard

The Tkinter dashboard provides a desktop-based administrative interface.

### 3. Database

The system uses SQLite and Django ORM to manage database records.

### 4. API Integration

The Tkinter dashboard communicates with the Django application through HTTP requests using the Requests library.

## Installation and Setup

### Prerequisites

- Python
- pip (Python package installer)
- Visual Studio Code (recommended)

### Step 1: Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

Open the downloaded project folder in Visual Studio Code.

### Step 2: Create a Virtual Environment

```bash
python -m venv .venv
```

### Step 3: Activate the Virtual Environment

For Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Apply Database Migrations

```bash
python manage.py migrate
```

### Step 6: Run the Django Web Application

```bash
python manage.py runserver
```

The development server normally runs at:

http://127.0.0.1:8000/

### Step 7: Run the Tkinter Dashboard

Open another VS Code terminal, activate the same virtual environment, and run:

```bash
python dashboard_admin.py
```

Make sure the Django server is running before opening the Tkinter dashboard so that its API requests can connect.

## Dependencies

The project uses the following Python packages:

- Django 6.1.3
- Pillow 13.0.0
- Requests 2.34.2

See `requirements.txt` for the specified package versions.

## Academic Project

Developed as part of Python Programming 2 with Laboratory (PC15).

**Institution:** National Teachers College

**Academic Year:** 2026–2027

**Project Milestone:** Week 18 – Milestone 3: Full-Stack System Presentation and Technical Code Defense
