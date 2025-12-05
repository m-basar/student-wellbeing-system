# 🎓 Student Wellbeing Monitoring System

*A Flask-based system for tracking student wellbeing, attendance, and coursework progress.*

---

## 📌 Overview

The **Student Wellbeing System** is a full-stack Flask application designed to help universities:

* Track student attendance
* Record coursework submissions
* Collect weekly wellbeing surveys
* Generate analytics dashboards
* Identify students who may require support

This system supports **role-based access** (Admin, Course Leader, Wellbeing Officer, Student) and includes **secure survey token generation** with expiry rules.

---

## 🚀 Features

### 👤 Student Management

* Add, edit, delete students
* Assign students to courses
* Track year of study and email address

### 📘 Course Management

* Add, edit, delete courses
* Admin & Course Leader only

### 🧠 Wellbeing Surveys

* Weekly anonymous survey
* Stress levels, sleep hours, mood
* Auto-expiring survey links
* Secure token system
* Customised survey UI

### 📊 Analytics Dashboard

* Stress trends
* Attendance heatmaps
* Submission statistics
* High-risk student detection

### 📋 Individual Report

Each student receives a detailed report showing:

* Attendance rate
* Submission rate
* Stress trend
* Survey history

---

## 📁 Project Structure

```
project/
│── src/
│   ├── app.py
│   ├── database.py
│   ├── models.py
│   ├── survey.py
│   ├── auth.py
│   ├── analytics.py
│   ├── templates/
│   │   ├── layout.html
│   │   ├── index.html
│   │   ├── students.html
│   │   ├── wellbeing.html
│   │   ├── attendance.html
│   │   ├── submissions.html
│   │   ├── analytics.html
│   │   ├── survey_form.html
│   │   ├── survey_success.html
│   │   └── survey_expired.html
│   └── static/
│
│── tests/
│   ├── test_analytics.py
│   ├── test_models.py
│
│── requirements.txt
│── README.md
```

---

## 🛠 Installation

### Step 1 — Clone the Repository


### Step 2 — Create a Virtual Environment

#### Windows:

```bash
python -m venv venv
venv\Scripts\activate
```

#### Mac/Linux:

```bash
python3 -m venv venv
source venv/bin/activate
```

---

### Step 3 — Install Dependencies

```bash
pip install -r requirements.txt
```

---

### Step 4 — Initialise the Database

```bash
python -m src.database
```

This creates **wellbeing.db** automatically.

---

### Step 5 — Run the Application

```bash
python src/app.py
```

Open in browser:

👉 **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## 🔐 Demo Login Accounts

| Role              | Username | Password   |
| ----------------- | -------- | ---------- |
| Admin             | admin    | admin123   |
| Course Leader     | leader   | leader123  |
| Wellbeing Officer | officer  | officer123 |

---

## 🧪 Running Tests

The project includes **pytest unit tests**.

Run all tests:

```bash
pytest -v
```

---

## 👥 Instructions for Group Members (COLAB Setup)

If you are working on this project as a team:

### 1. Pull latest updates every time

```bash
git pull origin main
```

### 2. Activate virtual environment

(Windows)

```bash
venv\Scripts\activate
```

(Mac/Linux)

```bash
source venv/bin/activate
```

### 3. Install any new packages

```bash
pip install -r requirements.txt
```

### 4. Run the system

```bash
python src/app.py
```

---



## 🔒 Security Notes

* Survey links **expire automatically after 7 days**
* Tokens can be used **only once**
* Wellbeing officers see **anonymous aggregated data only**
* Admins manage user roles and permissions

---

## 📄 Licence

This project is for **educational purposes** as part of the *Programming for AI module*.

---

## 👨‍💻 Author


Programming for AI — Group Assessment

---


