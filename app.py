"""CS348 Project: Assignment Tracker (Flask + SQLite, raw SQL)

/              overview page (overdue, next 3 days, progress per course)
/assignments   requirement 1: add / edit / delete assignments
/report        requirement 2: filtered report + stats
"""

import os
import sqlite3
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from flask import Flask, abort, flash, g, redirect, render_template, request, url_for

BASE = Path(__file__).parent
DB_PATH = BASE / "tracker.db"
STATUSES = ["Not Started", "In Progress", "Submitted", "Graded"]  # same as the CHECK in schema.sql
STUDENT_NAME = "Sungmin"

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")  # flash() needs this


# --- template helpers (just for display) ---

@app.context_processor
def inject_today():
    return {"today": date.today().isoformat()}


@app.template_filter("nice_date")
def nice_date(iso):
    # '2026-11-14' -> 'Sat, Nov 14'
    try:
        d = date.fromisoformat(iso)
    except (TypeError, ValueError):
        return iso
    return f"{d:%a, %b} {d.day}"


@app.template_filter("days_away")
def days_away(iso):
    # '2026-11-14' -> 'in 4 days', 'tomorrow', '3 days ago', ...
    try:
        n = (date.fromisoformat(iso) - date.today()).days
    except (TypeError, ValueError):
        return ""
    if n == 0:
        return "today"
    if n == 1:
        return "tomorrow"
    if n == -1:
        return "yesterday"
    return f"in {n} days" if n > 0 else f"{-n} days ago"


@app.template_filter("num")
def num(x):
    # 10.0 -> '10', 82.333 -> '82.33', None -> '-'
    if x is None:
        return "-"
    return f"{x:.2f}".rstrip("0").rstrip(".")


# --- database ---

def get_db():
    # one connection per request, saved on flask's g
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH, timeout=5)  # wait up to 5s if another request is writing
        g.db.row_factory = sqlite3.Row              # lets me do row["title"]
        g.db.execute("PRAGMA foreign_keys = ON")    # sqlite doesn't check FKs unless you turn this on
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    # python app.py --init  ->  rebuild tracker.db from the schema + sample data
    con = sqlite3.connect(DB_PATH)
    con.executescript((BASE / "db/schema.sql").read_text())
    con.executescript((BASE / "db/seed.sql").read_text())
    con.commit()
    con.close()


# these two build the dropdowns, so nothing is hard-coded in the HTML
def all_courses():
    return get_db().execute(
        "SELECT course_id, code, title FROM Courses ORDER BY code"
    ).fetchall()


def all_categories():
    return get_db().execute(
        "SELECT category_id, name FROM Categories ORDER BY name"
    ).fetchall()


# assignments joined with their course code and category name (used by most pages)
ASSIGNMENTS_JOINED = """
    FROM Assignments a
    JOIN Courses c      ON c.course_id = a.course_id
    JOIN Categories cat ON cat.category_id = a.category_id
"""
ASSIGNMENT_ROWS = """
    SELECT a.assignment_id, a.title, a.due_date, a.est_hours, a.status, a.grade,
           c.code AS course, cat.name AS category
""" + ASSIGNMENTS_JOINED


# --- overview page ---

@app.route("/")
def home():
    db = get_db()
    today = date.today()
    monday = today - timedelta(days=today.weekday())
    p = {
        "today": today.isoformat(),
        "soon": (today + timedelta(days=2)).isoformat(),  # today + 2 more days = 3 days
        "week0": monday.isoformat(),
        "week3": (monday + timedelta(weeks=3)).isoformat(),
    }

    # overdue: not done yet and the due date already passed
    overdue = db.execute(
        ASSIGNMENT_ROWS + """
        WHERE a.status IN ('Not Started', 'In Progress') AND a.due_date < :today
        ORDER BY a.due_date""", p).fetchall()

    # due in the next 3 days (uses idx_assignments_due)
    upcoming = db.execute(
        ASSIGNMENT_ROWS + """
        WHERE a.due_date BETWEEN :today AND :soon
        ORDER BY a.due_date, c.code""", p).fetchall()

    # only shown if nothing is due in the next 3 days
    next_up = db.execute(
        ASSIGNMENT_ROWS + """
        WHERE a.status IN ('Not Started', 'In Progress') AND a.due_date > :soon
        ORDER BY a.due_date LIMIT 1""", p).fetchone()

    # one row per course: progress + the next thing due.
    # the subquery finds the course's next open assignment (uses idx_assignments_course_due)
    courses = db.execute(
        """
        SELECT c.course_id, c.code, c.title,
               COUNT(a.assignment_id) AS n,
               COALESCE(SUM(a.status IN ('Submitted', 'Graded')), 0) AS done,
               ROUND(AVG(a.grade), 2) AS avg_grade,
               nx.title AS next_title,
               nx.due_date AS next_due
        FROM Courses c
        LEFT JOIN Assignments a ON a.course_id = c.course_id
        LEFT JOIN Assignments nx ON nx.assignment_id = (
            SELECT x.assignment_id FROM Assignments x
            WHERE x.course_id = c.course_id AND x.due_date >= :today
              AND x.status IN ('Not Started', 'In Progress')
            ORDER BY x.due_date LIMIT 1)
        GROUP BY c.course_id
        ORDER BY c.code""", p).fetchall()

    # hours of open work per week (this week + next 2)
    by_week = {r["wk"]: r for r in db.execute(
        """
        SELECT CAST((julianday(due_date) - julianday(:week0)) / 7 AS INTEGER) AS wk,
               SUM(est_hours) AS hours, COUNT(*) AS n
        FROM Assignments
        WHERE status IN ('Not Started', 'In Progress')
          AND due_date >= :today AND due_date < :week3
        GROUP BY wk""", p)}
    weeks = []
    for i, label in enumerate(["This week", "Next week", None]):
        start = monday + timedelta(weeks=i)
        r = by_week.get(i)
        weeks.append({
            "label": label or f"Week of {start:%b} {start.day}",
            "hours": r["hours"] if r else 0,
            "n": r["n"] if r else 0,
        })

    # latest grades (there's no graded-on date, so I sort by due date)
    grades = db.execute(
        ASSIGNMENT_ROWS + """
        WHERE a.grade IS NOT NULL
        ORDER BY a.due_date DESC LIMIT 3""").fetchall()

    hour = datetime.now().hour
    if hour < 12:
        greeting = "Good morning"
    elif hour < 18:
        greeting = "Good afternoon"
    else:
        greeting = "Good evening"

    return render_template(
        "home.html", name=STUDENT_NAME, greeting=greeting,
        long_date=f"{today:%A, %B} {today.day}",
        overdue=overdue, upcoming=upcoming, next_up=next_up, courses=courses,
        weeks=weeks, max_hours=max(w["hours"] for w in weeks), grades=grades,
    )


@app.route("/assignments/<int:aid>/submit", methods=["POST"])
def submit_assignment(aid):
    # the "Mark submitted" button on the overview page
    db = get_db()
    row = db.execute("SELECT title FROM Assignments WHERE assignment_id = ?", (aid,)).fetchone()
    if row is None:
        abort(404)
    db.execute(
        "UPDATE Assignments SET status = 'Submitted' "
        "WHERE assignment_id = ? AND status IN ('Not Started', 'In Progress')",
        (aid,),
    )
    db.commit()
    flash(f'Marked "{row["title"]}" as submitted.', "ok")
    return redirect(url_for("home"))


# --- requirement 1: add / edit / delete ---

@app.route("/assignments")
def assignments():
    rows = get_db().execute(ASSIGNMENT_ROWS + " ORDER BY a.due_date").fetchall()
    return render_template("assignments.html", rows=rows)


def read_form():
    # reads + checks the add/edit form. returns (values, error)
    f = request.form
    try:
        course_id = int(f["course_id"])
        category_id = int(f["category_id"])
        est = float(f["est_hours"])
        grade = float(f["grade"]) if f.get("grade") else None
    except (KeyError, ValueError):
        return None, "Please fill in the required fields with valid numbers."
    title = f.get("title", "").strip()
    due = f.get("due_date", "")
    status = f.get("status")
    if not title or not due:
        return None, "Title and due date are required."
    if status not in STATUSES:
        return None, "Invalid status."
    return (course_id, category_id, title, due, est, status, grade), None


@app.route("/assignments/new", methods=["GET", "POST"])
def create_assignment():
    if request.method == "POST":
        values, err = read_form()
        if err:
            flash(err, "error")
        else:
            db = get_db()
            try:
                db.execute(
                    """
                    INSERT INTO Assignments
                        (course_id, category_id, title, due_date, est_hours, status, grade)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    values,
                )
                db.commit()
                flash(f'Added "{values[2]}".', "ok")
                return redirect(url_for("assignments"))
            except sqlite3.IntegrityError as e:  # a CHECK or FK failed
                flash(f"Database rejected the row: {e}", "error")
    return render_template(
        "form.html", a=request.form, courses=all_courses(),
        categories=all_categories(), statuses=STATUSES, mode="Add",
    )


@app.route("/assignments/<int:aid>/edit", methods=["GET", "POST"])
def edit_assignment(aid):
    db = get_db()
    a = db.execute("SELECT * FROM Assignments WHERE assignment_id = ?", (aid,)).fetchone()
    if a is None:
        abort(404)
    if request.method == "POST":
        values, err = read_form()
        if err:
            flash(err, "error")
            a = request.form
        else:
            # transaction: check the row still exists + update it, as one unit.
            # BEGIN IMMEDIATE grabs the write lock now, so nobody can delete/edit
            # this row in between. (sqlite transactions are serializable)
            db.execute("BEGIN IMMEDIATE")
            try:
                still_there = db.execute(
                    "SELECT 1 FROM Assignments WHERE assignment_id = ?", (aid,)
                ).fetchone()
                if still_there is None:  # someone deleted it while the form was open
                    db.rollback()
                    flash("That assignment was deleted by someone else. Nothing was saved.", "error")
                    return redirect(url_for("assignments"))
                db.execute(
                    """
                    UPDATE Assignments
                    SET course_id = ?, category_id = ?, title = ?, due_date = ?,
                        est_hours = ?, status = ?, grade = ?
                    WHERE assignment_id = ?
                    """,
                    (*values, aid),
                )
                db.commit()
                flash(f'Updated "{values[2]}".', "ok")
                return redirect(url_for("assignments"))
            except sqlite3.IntegrityError as e:  # a CHECK or FK failed -> undo
                db.rollback()
                flash(f"Database rejected the change: {e}", "error")
                a = request.form
    return render_template(
        "form.html", a=a, courses=all_courses(),
        categories=all_categories(), statuses=STATUSES, mode="Edit",
    )


@app.route("/assignments/<int:aid>/delete", methods=["POST"])
def delete_assignment(aid):
    db = get_db()
    db.execute("DELETE FROM Assignments WHERE assignment_id = ?", (aid,))
    db.commit()
    flash("Assignment deleted.", "ok")
    return redirect(url_for("assignments"))


# --- requirement 2: report ---

# each filter on the report: (form field, SQL condition). the SQL here is fixed,
# only the user's value goes in through the ? placeholder
REPORT_FILTERS = [
    ("course_id",   "a.course_id = ?"),
    ("category_id", "a.category_id = ?"),
    ("status",      "a.status = ?"),
    ("date_from",   "a.due_date >= ?"),
    ("date_to",     "a.due_date <= ?"),
    ("grade_min",   "a.grade >= ?"),
    ("grade_max",   "a.grade <= ?"),
]


@app.route("/report")
def report():
    where = []   # conditions for the filters the user filled in
    params = []  # the user's values, in the same order
    for field, condition in REPORT_FILTERS:
        if request.args.get(field):
            where.append(condition)
            params.append(request.args[field])

    where_sql = ("WHERE " + " AND ".join(where)) if where else ""
    base_from = ASSIGNMENTS_JOINED + where_sql
    db = get_db()

    rows = db.execute(
        "SELECT a.title, a.due_date, a.est_hours, a.status, a.grade, "
        "c.code AS course, cat.name AS category "
        + base_from + " ORDER BY a.due_date",
        params,
    ).fetchall()

    stats = db.execute(
        """SELECT COUNT(*) AS n,
                  SUM(a.status IN ('Submitted', 'Graded')) AS done,
                  ROUND(SUM(a.status IN ('Submitted', 'Graded')) * 100.0
                        / NULLIF(COUNT(*), 0), 1) AS done_pct,
                  ROUND(SUM(CASE WHEN a.status IN ('Not Started', 'In Progress')
                                 THEN a.est_hours ELSE 0 END), 1) AS hours_left,
                  ROUND(AVG(a.est_hours), 2) AS avg_est,
                  ROUND(AVG(a.grade), 2) AS avg_grade
        """ + base_from,
        params,
    ).fetchone()

    by_course = db.execute(
        """SELECT c.code AS course, COUNT(*) AS n,
                  ROUND(AVG(a.grade), 2) AS avg_grade,
                  ROUND(SUM(a.est_hours), 1) AS total_est
        """ + base_from + " GROUP BY c.code ORDER BY c.code",
        params,
    ).fetchall()

    return render_template(
        "report.html", rows=rows, stats=stats, by_course=by_course, f=request.args,
        courses=all_courses(), categories=all_categories(), statuses=STATUSES,
    )


if __name__ == "__main__":
    if "--init" in sys.argv or not DB_PATH.exists():
        init_db()
        print(f"Initialized {DB_PATH.name} with sample data.")
    port = next((int(a) for a in sys.argv[1:] if a.isdigit()), 5001)
    app.run(host="127.0.0.1", port=port, debug=True)
