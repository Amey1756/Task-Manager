# Taskwell — Task Manager

A small web application for keeping track of tasks. You can add tasks, give them a due date and priority, mark them done, edit them, delete them, and filter the list. It is built with **Flask** (Python), **SQLite**, **HTML** and **CSS** — no JavaScript and no frontend framework.

I built it as a learning project to understand how a real web app fits together: a browser sends a request, Python decides what to do, the database stores the data, and a template turns it into a page.

![Dashboard](docs/screenshots/dashboard.png)

## Features

- **Add, edit and delete tasks** (deleting asks for confirmation first)
- **Title, description, due date, priority (Low / Medium / High) and status (Pending / Completed)** for every task
- **One-click "Mark done / Mark pending"** on each task
- **Dashboard summary cards**: total, pending, completed and overdue tasks
- **Overdue highlighting** for pending tasks whose due date has passed
- **Filter by status and priority** (the filter is kept in the URL, so you can bookmark or refresh it)
- **Server-side form validation** with clear error messages; what you typed is kept when there is a mistake
- **Responsive layout** that works on phones, tablets and desktops
- **Custom 404 page** that matches the rest of the site

## Technologies used

| Technology | What it is used for |
|---|---|
| Python 3 | The programming language of the backend |
| Flask | The web framework: routing, requests, templates, flash messages |
| Flask-SQLAlchemy / SQLAlchemy | Talks to the database using Python classes instead of hand-written SQL |
| SQLite | The database; a single file (`database.db`), no server to install |
| Jinja2 | Template engine that ships with Flask; fills HTML pages with data |
| HTML + CSS | The pages and their styling (plain CSS, no libraries) |

## Project folder structure

```
task_manager/
├── app.py                  # Routes, form validation, database operations, CLI commands
├── models.py               # The Task table (database model)
├── requirements.txt        # Python packages needed
├── README.md               # This file
├── .gitignore              # Files Git should not track (database, caches, virtual env)
├── database.db             # SQLite database (created automatically on first run)
├── static/
│   └── css/
│       └── style.css       # All styling, including the mobile layout
├── templates/
│   ├── base.html           # Shared page frame: header, flash messages, footer
│   ├── index.html          # Dashboard: summary cards, filters, task list
│   ├── add_task.html       # "Add a task" page
│   ├── edit_task.html      # "Edit task" page
│   ├── _task_form.html     # The form fields shared by the add and edit pages
│   ├── delete_task.html    # "Delete this task?" confirmation page
│   └── 404.html            # "Page not found" page
└── docs/
    └── screenshots/        # Images used in this README
```

## Installation and setup

You need **Python 3.9 or newer**. (This project was tested with Python 3.12.)

**1. Open a terminal in the project folder** (the folder that contains `app.py`).

**2. Create a virtual environment.** This keeps this project's packages separate from the rest of your computer.

Windows (PowerShell):

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

When it works, your prompt starts with `(.venv)`.

> **Windows tip:** if PowerShell says *"running scripts is disabled on this system"*, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then try the activate command again. Or use Command Prompt and run `.venv\Scripts\activate.bat`.

**3. Install the packages:**

```bash
python -m pip install -r requirements.txt
```

## How to run the application

```bash
flask --app app run --debug
```

Open **http://127.0.0.1:5000** in your browser. Press `Ctrl+C` in the terminal to stop the server.

`--debug` reloads the server when you change a file and shows detailed error pages. Use it only on your own computer.

**Optional: add example tasks** (handy for trying the filters):

```bash
flask --app app seed-samples
```

If port 5000 is already taken (this happens on macOS), run it on another port: `flask --app app run --debug --port 5001`.

## Pages and routes

| URL | Method | What it does |
|---|---|---|
| `/` | GET | Dashboard. Accepts `?status=Pending` and/or `?priority=High` to filter the list |
| `/add` | GET, POST | Show the add form / validate it and save a new task |
| `/edit/<id>` | GET, POST | Show the form filled with the task / validate it and save the changes |
| `/delete/<id>` | GET, POST | Show the confirmation page / delete the task |
| `/complete/<id>` | POST | Switch a task between Pending and Completed |
| `/filter` | GET | Old filter URL; redirects to `/` and keeps the filters |

Deleting and completing use **POST**, not GET, on purpose: a link can be opened by a browser, a search engine or a prefetcher without you meaning to, so anything that changes data must be a form submission.

## Database information

- **Type:** SQLite. The data lives in one file, `database.db`, next to `app.py`.
- **Created automatically:** the table is created the first time the app starts. You can also create it explicitly with `flask --app app init-db`.
- **One table, `task`:**

| Column | Type | Rules |
|---|---|---|
| `id` | Integer | Primary key (assigned automatically) |
| `title` | String(120) | Required |
| `description` | Text | Required in the table, but may be an empty string |
| `due_date` | Date | Required |
| `priority` | String(10) | `Low`, `Medium` or `High`; defaults to `Medium` |
| `status` | String(10) | `Pending` or `Completed`; defaults to `Pending` |
| `created_at` | DateTime | Set automatically (UTC); used to order tasks due on the same day |

- **How the code uses it:** `models.py` describes this table as a Python class (`Task`). In `app.py`, adding a task means creating a `Task` object, calling `db.session.add(...)` and then `db.session.commit()`. Reading tasks uses `Task.query...`.
- **Ordering:** tasks are shown by due date (soonest first); tasks with the same due date show the newest first.
- **Starting fresh:** stop the app and delete `database.db`. A new empty one is created on the next start.
- **Changing the table:** `create_all()` only creates *missing* tables. It does not alter an existing one. If you add a column to `models.py`, delete `database.db` (losing the data) or use a migration tool such as Flask-Migrate.
- `database.db` is listed in `.gitignore` so personal tasks are not uploaded to GitHub.

## Input validation

Every add/edit submission is checked on the server (`validate_task_form` in `app.py`):

- title: required, at most 120 characters
- description: at most 1,000 characters
- due date: must be a real date in `YYYY-MM-DD` format
- priority and status: must be one of the allowed values

The HTML form also has `required` and `maxlength` attributes for a friendlier experience, but those can be bypassed (anyone can send a request without using the page), so the Python checks are the ones that actually protect the data.

## Screenshots

| Add a task | Delete confirmation |
|---|---|
| ![Add task page](docs/screenshots/add-task.png) | ![Delete confirmation page](docs/screenshots/delete-confirmation.png) |

On a phone:

<img src="docs/screenshots/mobile-dashboard.png" alt="Dashboard on a phone" width="280">

## Known limitations

This is a single-user learning project, so some things are deliberately simple:

- **No login.** Anyone who can open the site sees and changes every task.
- **No CSRF protection.** A malicious website could, in theory, make your browser submit one of this app's forms while you are logged in somewhere it can reach. A library such as Flask-WTF adds this protection.
- **Development server only.** `flask run` is not meant for production; a real deployment would use a server such as Gunicorn or Waitress and set a private `SECRET_KEY` environment variable (the built-in fallback key is for local use only).
- **No automated tests.** The app was checked by hand and with scripted requests, but there is no test suite in the repository yet.

## Future improvements

- Add user accounts and login so each person has their own tasks (Flask-Login)
- Add CSRF protection to the forms (Flask-WTF)
- Add search and sorting options (by priority, by title)
- Add categories or tags and a "due today" view
- Add pagination for long task lists
- Write automated tests with `pytest`
- Use database migrations (Flask-Migrate) so the table can change without losing data
- Deploy it (for example with Gunicorn behind a hosting service) and move to PostgreSQL if several users need it
