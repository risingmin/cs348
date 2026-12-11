INSERT INTO Courses (code, title, credits) VALUES
  ('CS348',   'Information Systems',                    3),
  ('CS252',   'Systems Programming',                    4),
  ('CS471',   'Introduction to Artificial Intelligence', 3),
  ('COM217',  'Science Writing and Presentation',       3),
  ('EAPS112', 'Earth Through Time',                     3);

INSERT INTO Categories (name) VALUES
  ('Homework'), ('Project'), ('Exam'), ('Quiz'), ('Lab'), ('Essay');

INSERT INTO Assignments (course_id, category_id, title, due_date, est_hours, status, grade) VALUES
  (1, 1, 'HW1: Relational Model',        '2026-09-10', 3,  'Graded',      92),
  (1, 1, 'HW2: SQL Queries',             '2026-09-24', 4,    'Graded',      88),
  (1, 2, 'Project Stage 1',              '2026-09-02', 2,    'Graded',      100),
  (1, 3, 'Midterm 1',                    '2026-10-08', 8,   'Graded',      81),
  (1, 2, 'Project Stage 2',              '2026-11-11', 10,    'In Progress', NULL),
  (1, 1, 'HW4: Indexing',                '2026-11-19', 4, 'Not Started', NULL),
  (1, 2, 'Project Stage 3',              '2026-12-11', 8, 'Not Started', NULL),
  (2, 5, 'Lab 1: Shell',                 '2026-09-05', 2,  'Graded',      95),
  (2, 2, 'Project 1: Malloc',            '2026-10-02', 15,   'Graded',      78),
  (2, 3, 'Midterm',                      '2026-10-15', 10,    'Graded',      74),
  (2, 2, 'Project 2: HTTP Server',       '2026-11-20', 20,    'In Progress', NULL),
  (3, 1, 'HW1: Search Algorithms',                '2026-09-18', 3,    'Graded',      97),
  (3, 4, 'Quiz 2: Logic',                       '2026-10-01', 1,    'Graded',      85),
  (3, 3, 'Midterm',                       '2026-11-05', 6,    'Submitted',   NULL),
  (3, 2, 'Project: Game-Playing Agent', '2026-11-25', 15, 'Not Started', NULL),
  (5, 5, 'Lab 3: Rock Identification',             '2026-09-22', 3,  'Graded',      90),
  (5, 4, 'Quiz 4: Fossil Record',                      '2026-10-20', 2,    'Graded',      100),
  (5, 3, 'Final Exam',                   '2026-12-14', 12, 'Not Started', NULL),
  (4, 6, 'Science Article Draft',           '2026-09-15', 6,    'Graded',      87),
  (4, 6, 'Lay Summary of a Paper',            '2026-10-27', 8,    'Graded',      83),
  (4, 2, 'Final Research Presentation',            '2026-12-04', 12,    'In Progress', NULL);
