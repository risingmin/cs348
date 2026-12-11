# CS348 Project - Assignment Tracker

This is my CS348 semester project. It's a web app for keeping track of my assignments, what's due, how long things will take, and what grades I got back. Very similiar to a tracker I have on Notion already.

I built it with Python, Flask and SQLite. I didn't use an ORM.

Live app: http://34.30.43.31 (hosted on GCP)

## How to run it locally

```bash
source .venv/bin/activate
pip install -r requirements.txt
python app.py --init    # builds tracker.db, then starts the server
python app.py           # just starts the server, http://127.0.0.1:5001
```

## Database design

There are 3 tables. Assignments is the main one, and Courses and Categories are lookup tables it points to.

- **Courses**(course_id PK, code UNIQUE, title, credits)
- **Categories**(category_id PK, name UNIQUE)
- **Assignments**(assignment_id PK, course_id FK -> Courses, category_id FK -> Categories, title, due_date, est_hours, status, grade)

Some decisions I made:

- Every assignment belongs to one course and one category, so those are just foreign keys on Assignments.
- I used CHECK constraints so the database itself rejects bad data: grade has to be 0-100, est_hours can't be negative, and status can only be Not Started, In Progress, Submitted or Graded.
- The foreign keys are `ON DELETE RESTRICT`, so you can't delete a course that still has assignments. SQLite doesn't enforce foreign keys unless you turn them on, so `get_db()` runs `PRAGMA foreign_keys = ON` on every connection.
- grade can be NULL, since you don't have a grade until it's graded.
- due_date is stored as text in `YYYY-MM-DD` format. That way comparing the strings gives the same result as comparing the dates, which is what makes the date range filter work.

The full SQL is in [db/schema.sql](db/schema.sql), and the sample data is in [db/seed.sql](db/seed.sql).

## Features

**Requirement 1: add / edit / delete** (`/assignments`)
You can add a new assignment, edit one, or delete one. The code is `create_assignment()`, `edit_assignment()` and `delete_assignment()` in [app.py](app.py).

**Requirement 2: report** (`/report`)
You can filter assignments by course, category, status, due date range and grade range. The report shows the matching assignments plus some stats: how many there are, % completed, hours of work left, average estimated hours and average grade. There's also a per-course breakdown using GROUP BY. The code is `report()` in [app.py](app.py).

**Dropdowns come from the database**
The Course and Category dropdowns on the form and the report aren't hard-coded. They're built from `all_courses()` and `all_categories()`, which run `SELECT ... FROM Courses` and `SELECT ... FROM Categories`. If you add a course to the table, it shows up in the dropdown.

I also made an Overview page (`/`) that shows what's overdue, what's due in the next 3 days, and progress per course. That wasn't required, I just wanted it.

## Stage 3

### SQL injection

Every query uses `?` placeholders, and the user's input is passed separately as parameters. That means the input is always treated as a value and never as part of the SQL itself.

The report was the tricky part, because the WHERE clause changes depending on which filters you pick. What I did is build the WHERE clause only out of fixed strings that I wrote (like `"a.course_id = ?"`), and put the actual values in a separate `params` list. So the user can choose which filters apply, but nothing they type ever gets pasted into the SQL string.

### Indexes

Both indexes are in [db/schema.sql](db/schema.sql).

1. `idx_assignments_course_due` on Assignments(course_id, due_date)
   - Report: when you pick a course and a date range (`WHERE a.course_id = ? AND a.due_date >= ? AND a.due_date <= ?`). It goes straight to that course, and the dates inside it are already sorted.
   - Overview page: the "next deadline" for each course (`WHERE x.course_id = c.course_id AND x.due_date >= today ORDER BY x.due_date LIMIT 1`). It can just take the first matching entry in the index.

2. `idx_assignments_due` on Assignments(due_date)
   - Overview page: the overdue list and the "next 3 days" list, which both filter on due_date.
   - Report: the date range filter when no course is picked.
   - Assignments page: `ORDER BY a.due_date`.

I picked these because due date is what pretty much every page filters or sorts by.

### Transactions and isolation level

The transaction is in `edit_assignment()`. When you save an edit, two things happen: it checks the assignment still exists, then it updates it. Those have to happen together. Otherwise someone else could delete the assignment in between, and the update would just quietly do nothing.

So it does:

```
BEGIN IMMEDIATE
SELECT 1 FROM Assignments WHERE assignment_id = ?   -- still there?
UPDATE Assignments SET ... WHERE assignment_id = ?
COMMIT        (or ROLLBACK if the row is gone or a CHECK constraint fails)
```

About the isolation level: SQLite transactions are serializable, meaning writes happen one at a time. `BEGIN IMMEDIATE` grabs the write lock at the start instead of waiting until the UPDATE, so nobody else can change the row between my check and my update. I also set `timeout=5` on the connection, so if two people save at the same time, the second one waits for the first instead of getting an error. Since my app is small, having writes take turns is fine, and serializable is the safest level.

### Cloud deployment (extra credit)

The app and the database both run on Google Cloud Compute Engine:

- one e2-micro VM (Debian 12) in us-central1-a
- the app runs with gunicorn on port 80, as a systemd service, so it restarts by itself
- the SQLite database file lives on the VM at `/opt/tracker/tracker.db`

URL: http://34.30.43.31

## How I used AI

For this project, I started by using ChatGPT to brainstorm ideas. Based on its existing knowledge of how I use Notion to manage my assignments and exams, it suggested creating an assignment tracker. Through several back-and-forth conversations, we further developed the idea and established a basic framework for the project. Since I had never developed a complete front-end project before, I also asked for beginner-friendly tech stack recommendations. I then spent time learning the fundamentals, syntax, and functionality of the recommended technologies, including Flask and CSS. After establishing a foundational understanding, I moved into VS Code and used Claude Code to assist with the implementation, primarily for the main app.py file. Throughout the development process, I carefully reviewed each iteration and modification to ensure that I understood the purpose and functionality of every line of code. As for the database schema, I was able to design and implement it independently, with only minor adjustments suggested by Claude Code.