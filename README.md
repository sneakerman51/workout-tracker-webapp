# Workout Tracker

A full-stack web app for logging and reviewing workout sessions, built with Python, Flask, and SQLite.

## Features

- Log an entire session at once with multiple exercises per session
- View session history grouped by date, with per-exercise delete
- Personal Records (PRs) page — tracks your heaviest lift per exercise, ranked by weight
- Progress charts — line chart of max weight over time for any exercise (Chart.js)
- Persistent storage via SQLite relational database
- Autocomplete suggestions for exercise names when logging

## Tech Stack

- **Backend:** Python, Flask
- **Database:** SQLite (normalized two-table schema)
- **Frontend:** HTML, CSS, Jinja2 templating, Chart.js

## Project Structure

```
workout-tracker-webapp/
├── app.py            # Flask routes and application entry point
├── database.py       # Database connection and query functions
├── schema.sql        # SQL schema (sessions + exercises tables)
├── test_app.py       # Unit and integration tests
├── static/
│   └── style.css     # Styling
└── templates/
    ├── index.html         # Home page
    ├── log.html           # Multi-exercise session logging form
    ├── past_sessions.html # Session history grouped by date
    ├── prs.html           # Personal records page
    └── progress.html      # Per-exercise progress chart
```

## Database Schema

Two normalized tables with a foreign key relationship:

```sql
sessions  (id, session_date)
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

## Running Tests

```bash
python -m unittest test_app -v
```

42 tests covering all database functions and Flask routes.

## Changelog

### v1.0.0
- Multi-exercise session logging (add multiple exercises in one form submission)
- Delete individual exercises from a session
- Personal Records page ranked by heaviest weight
- Progress chart (weight over time) for any exercise
- Exercise name autocomplete on the log form
- Full test suite (42 unit and integration tests)

### v0.1.0
- Initial release: single-exercise logging and session history table

## What I Learned

- Designing a normalized relational database schema with foreign keys
- Building REST-style routes in Flask handling both GET and POST requests
- Using SQL JOIN queries to combine data across tables
- Connecting a Python backend to an HTML frontend via Jinja2 templating
- Writing unit and integration tests with Python's `unittest` module
