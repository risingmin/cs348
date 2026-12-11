-- CS348 Project: Course / Assignment Tracker (SQLite)
-- Main table: Assignments. Supporting (lookup) tables: Courses, Categories.

DROP TABLE IF EXISTS Assignments;
DROP TABLE IF EXISTS Categories;
DROP TABLE IF EXISTS Courses;

CREATE TABLE Courses (
    course_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    code       TEXT    NOT NULL UNIQUE,          -- e.g. 'CS348'
    title      TEXT    NOT NULL,
    credits    INTEGER NOT NULL CHECK (credits BETWEEN 0 AND 6)
);

CREATE TABLE Categories (
    category_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL UNIQUE           -- e.g. 'Homework', 'Exam'
);

CREATE TABLE Assignments (
    assignment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id     INTEGER NOT NULL REFERENCES Courses(course_id)       ON DELETE RESTRICT,
    category_id   INTEGER NOT NULL REFERENCES Categories(category_id)  ON DELETE RESTRICT,
    title         TEXT    NOT NULL,
    due_date      TEXT    NOT NULL,               -- ISO 'YYYY-MM-DD' so string order = date order
    est_hours     REAL    NOT NULL CHECK (est_hours >= 0),
    status        TEXT    NOT NULL DEFAULT 'Not Started'
                  CHECK (status IN ('Not Started', 'In Progress', 'Submitted', 'Graded')),
    grade         REAL             CHECK (grade BETWEEN 0 AND 100)     -- NULL until graded
);

-- ---------------------------------------------------------------- indexes ---
-- (Stage 3) Both indexes support filtering/sorting Assignments by due date.

-- Report page (/report) when a course is picked:  WHERE a.course_id = ? AND a.due_date BETWEEN ? AND ?
-- Overview page (/) per-course "next deadline": WHERE x.course_id = c.course_id AND x.due_date >= :today
--   ORDER BY x.due_date LIMIT 1  -> jumps straight to the first matching index entry.
-- Composite: first narrows to one course, then rows are already ordered by due_date.
CREATE INDEX idx_assignments_course_due ON Assignments(course_id, due_date);

-- Overview page (/) overdue + "next 3 days" lists:  WHERE a.due_date < ? / BETWEEN ? AND ?
-- Report page date-range filter with no course picked, and ORDER BY a.due_date on /assignments.
CREATE INDEX idx_assignments_due        ON Assignments(due_date);
