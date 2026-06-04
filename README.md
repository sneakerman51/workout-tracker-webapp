# Workout Tracker

A full-stack web app for logging and reviewing workout sessions, built with Python, Flask, and SQLite.

## Features

- Log workouts with date, exercise, sets, reps, and weight
- View complete session history in a clean table layout
- Persistent storage via SQLite relational database

## Tech Stack

- **Backend:** Python, Flask
- **Database:** SQLite (with a normalized two-table schema)
- **Frontend:** HTML, CSS, Jinja2 templating

## Project Structure

```
workout-tracker-webapp/
├── app.py            # Flask routes and application entry point
├── database.py       # Database connection and query functions
├── schema.sql        # SQL schema (sessions + exercises tables)
├── static/
│   └── style.css     # Styling
└── templates/
    ├── index.html    # Home page
    ├── log.html      # Workout logging form
    └── past_sessions.html  # Session history view
```

## Database Schema

Two normalized tables with a foreign key relationship:

```sql
sessions (id, session_date)
exercises (exercise_id, session_id, exercise, sets, reps, weight)
```

`exercises.session_id` references `sessions.id`, allowing each session to hold multiple exercises.

## Setup & Running Locally

**Requirements:** Python 3.x, Flask

```bash
# Install Flask
pip install flask

# Clone the repo
git clone https://github.com/sneakerman51/workout-tracker-webapp.git
cd workout-tracker-webapp

# Run the app
python app.py
```

Navigate to `http://localhost:5000` in your browser.

## What I Learned

- Designing a normalized relational database schema with foreign keys
- Building REST-style routes in Flask handling both GET and POST requests
- Using SQL JOIN queries to combine data across tables
- Connecting a Python backend to an HTML frontend via Jinja2 templating
