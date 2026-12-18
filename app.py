import os
from datetime import date, datetime
from pathlib import Path

import click
from flask import Flask, flash, redirect, render_template, request, url_for

from models import Task, db


BASE_DIR = Path(__file__).resolve().parent
PRIORITIES = ("Low", "Medium", "High")
STATUSES = ("Pending", "Completed")

app = Flask(__name__)
# Flask signs the session cookie (used by flash messages) with this key.
# Set the SECRET_KEY environment variable in production; the fallback is for local use only.
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-key-before-deploying")
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{BASE_DIR / 'database.db'}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db.init_app(app)

# Keep first run simple: create any missing tables when the app starts.
# The `init-db` command remains available for explicitly initializing the DB.
with app.app_context():
    db.create_all()


def validate_task_form(form):
    """Return validated task fields and a list of readable validation errors."""
    title = form.get("title", "").strip()
    description = form.get("description", "").strip()
    due_date_text = form.get("due_date", "").strip()
    priority = form.get("priority", "")
    status = form.get("status", "Pending")
    errors = []

    if not title:
        errors.append("A task title is required.")
    elif len(title) > 120:
        errors.append("The title must be 120 characters or fewer.")
    if len(description) > 1000:
        errors.append("The description must be 1,000 characters or fewer.")

    try:
        due_date = datetime.strptime(due_date_text, "%Y-%m-%d").date()
    except ValueError:
        due_date = None
        errors.append("Enter a valid due date.")

    if priority not in PRIORITIES:
        errors.append("Choose Low, Medium, or High priority.")
    if status not in STATUSES:
        errors.append("Choose Pending or Completed status.")

    return {
        "title": title,
        "description": description,
        "due_date": due_date,
        "priority": priority,
        "status": status,
    }, errors


def get_filters(source):
    """Read the status and priority filters from `source` (request.args or request.form).

    Anything that is not a real status/priority falls back to "All", so a hand-typed
    URL like /?status=banana cannot break the page.
    """
    status = source.get("status", "All")
    priority = source.get("priority", "All")
    if status not in STATUSES:
        status = "All"
    if priority not in PRIORITIES:
        priority = "All"
    return status, priority


def render_task_form(template, heading, task=None, form_data=None, errors=None):
    """Render the add/edit page.

    Which values fill the form? If the user just submitted it with mistakes, show
    what they typed. Otherwise show the saved task (edit page) or blank defaults (add page).
    """
    if form_data:
        values = form_data
    elif task:
        values = {
            "title": task.title,
            "description": task.description,
            "due_date": task.due_date.isoformat(),
            "priority": task.priority,
            "status": task.status,
        }
    else:
        values = {"title": "", "description": "", "due_date": "", "priority": "Medium", "status": "Pending"}

    return render_template(
        template,
        heading=heading,
        task=task,
        values=values,
        errors=errors or [],
        priorities=list(PRIORITIES),
        statuses=list(STATUSES),
    )


@app.route("/")
def index():
    """Dashboard: summary counts plus the task list, optionally filtered by ?status= and ?priority=."""
    status, priority = get_filters(request.args)

    query = Task.query
    if status != "All":
        query = query.filter_by(status=status)
    if priority != "All":
        query = query.filter_by(priority=priority)
    tasks = query.order_by(Task.due_date.asc(), Task.created_at.desc()).all()

    # The summary cards always describe ALL tasks, even when the list below is filtered.
    today = date.today()
    all_tasks = Task.query.all()
    return render_template(
        "index.html",
        tasks=tasks,
        total_count=len(all_tasks),
        pending_count=sum(task.status == "Pending" for task in all_tasks),
        completed_count=sum(task.status == "Completed" for task in all_tasks),
        overdue_count=sum(task.status == "Pending" and task.due_date < today for task in all_tasks),
        today=today,
        selected_status=status,
        selected_priority=priority,
        priorities=list(PRIORITIES),
    )


@app.route("/filter")
def filter_tasks():
    """Old filter URL, kept so existing links keep working. Filtering now lives on "/"."""
    return redirect(url_for("index", **request.args.to_dict()))


@app.route("/add", methods=["GET", "POST"])
def add_task():
    if request.method == "POST":
        values, errors = validate_task_form(request.form)
        if not errors:
            db.session.add(Task(**values))
            db.session.commit()
            flash("Task added.", "success")
            return redirect(url_for("index"))
        return render_task_form("add_task.html", "Add a task", form_data=request.form, errors=errors)
    return render_task_form("add_task.html", "Add a task")


@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit_task(id):
    task = db.get_or_404(Task, id)
    if request.method == "POST":
        values, errors = validate_task_form(request.form)
        if not errors:
            for field, value in values.items():
                setattr(task, field, value)
            db.session.commit()
            flash("Task updated.", "success")
            return redirect(url_for("index"))
        return render_task_form("edit_task.html", "Edit task", task=task, form_data=request.form, errors=errors)
    return render_task_form("edit_task.html", "Edit task", task=task)


@app.route("/delete/<int:id>", methods=["GET", "POST"])
def delete_task(id):
    task = db.get_or_404(Task, id)
    if request.method == "POST":
        db.session.delete(task)
        db.session.commit()
        flash("Task deleted.", "success")
        return redirect(url_for("index"))
    return render_template("delete_task.html", task=task)


@app.route("/complete/<int:id>", methods=["POST"])
def toggle_complete(id):
    task = db.get_or_404(Task, id)
    task.status = "Pending" if task.status == "Completed" else "Completed"
    db.session.commit()
    flash(f"Task marked {task.status.lower()}.", "success")

    # Go back to the same filtered view the user was looking at. The filters come from
    # hidden form fields and are re-checked by get_filters(), so we never redirect
    # to a URL that a browser header (Referer) supplied.
    status, priority = get_filters(request.form)
    return redirect(url_for(
        "index",
        status=None if status == "All" else status,
        priority=None if priority == "All" else priority,
    ))


@app.errorhandler(404)
def page_not_found(error):
    """Show a page that matches the rest of the site instead of Flask's plain default."""
    return render_template("404.html"), 404


@app.cli.command("init-db")
def init_db_command():
    """Create the database tables."""
    with app.app_context():
        db.create_all()
    click.echo("Database tables are ready.")


@app.cli.command("seed-samples")
def seed_samples_command():
    """Add a few example tasks to an initialized database."""
    with app.app_context():
        db.create_all()
        samples = [
            Task(title="Plan the week", description="Choose the three most important goals.", due_date=date.today(), priority="High"),
            Task(title="Read a chapter", description="Spend 20 minutes reading.", due_date=date.today(), priority="Low"),
            Task(title="Send project update", description="Share progress with the team.", due_date=date.today(), priority="Medium", status="Completed"),
        ]
        db.session.add_all(samples)
        db.session.commit()
    click.echo("Added three sample tasks.")


if __name__ == "__main__":
    app.run(debug=True)
