import sqlite3

DB_PATH = "algocraft.db"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            current_rating INTEGER DEFAULT 800,
            locked_topic TEXT DEFAULT NULL,
            remedial_solved INTEGER DEFAULT 0
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS problems (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            topic TEXT NOT NULL,
            rating INTEGER NOT NULL,
            description TEXT NOT NULL,
            input_desc TEXT NOT NULL,
            output_desc TEXT NOT NULL,
            sample_input TEXT NOT NULL,
            sample_output TEXT NOT NULL,
            test_cases TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_problems_rating
        ON problems (rating)
    """)

    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_problems_topic
        ON problems (topic)
    """)

    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_problems_rating_topic
        ON problems (rating, topic)
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            problem_id INTEGER NOT NULL,
            code TEXT NOT NULL,
            language TEXT NOT NULL,
            verdict TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students (id),
            FOREIGN KEY (problem_id) REFERENCES problems (id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            problem_title TEXT NOT NULL,
            topic TEXT NOT NULL,
            trick_note TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students (id)
        )
    """)

    conn.commit()
    conn.close()


def get_next_problem(student_identifier):
    conn = get_db()
    cur = conn.cursor()

    if isinstance(student_identifier, int):
        cur.execute("SELECT * FROM students WHERE id = ?", (student_identifier,))
    else:
        cur.execute(
            "SELECT * FROM students WHERE email = ?",
            (str(student_identifier).strip().lower(),)
        )

    student = cur.fetchone()
    if not student:
        conn.close()
        return None

    cur.execute(
        "SELECT DISTINCT problem_id FROM submissions WHERE student_id = ? AND verdict = 'Accepted'",
        (student["id"],)
    )
    solved_ids = [row["problem_id"] for row in cur.fetchall()]

    query = "SELECT * FROM problems WHERE 1=1"
    params = []

    if student["locked_topic"]:
        query += " AND topic = ?"
        params.append(student["locked_topic"])
    else:
        query += " AND rating = ?"
        params.append(student["current_rating"])

    if solved_ids:
        placeholders = ",".join("?" * len(solved_ids))
        query += f" AND id NOT IN ({placeholders})"
        params.extend(solved_ids)

    query += " ORDER BY RANDOM() LIMIT 1"
    cur.execute(query, params)
    prob = cur.fetchone()

    if not prob and student["locked_topic"]:
        cur.execute(
            "SELECT * FROM problems WHERE topic = ? ORDER BY RANDOM() LIMIT 1",
            (student["locked_topic"],)
        )
        prob = cur.fetchone()

    if not prob:
        cur.execute(
            "SELECT * FROM problems WHERE rating = ? ORDER BY RANDOM() LIMIT 1",
            (student["current_rating"],)
        )
        prob = cur.fetchone()

    conn.close()

    if not prob:
        return None

    prob_dict = dict(prob)
    prob_dict.pop("test_cases", None)

    return {
        "student": dict(student),
        "problem": prob_dict
    }


def get_student_stats(student_id):
    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT * FROM students WHERE id = ?", (student_id,))
    student = cur.fetchone()
    if not student:
        conn.close()
        return None

    cur.execute("""
        SELECT s.problem_id, s.verdict, p.topic
        FROM submissions s
        JOIN problems p ON s.problem_id = p.id
        WHERE s.student_id = ?
    """, (student_id,))
    rows = cur.fetchall()
    conn.close()

    total_attempts = len(rows)
    accepted_attempts = sum(1 for r in rows if r["verdict"] == "Accepted")
    solved_count = len({r["problem_id"] for r in rows if r["verdict"] == "Accepted"})
    success_rate = round((accepted_attempts / total_attempts) * 100, 1) if total_attempts > 0 else 0.0

    wrong_topics = {}
    for r in rows:
        if r["verdict"] != "Accepted":
            wrong_topics[r["topic"]] = wrong_topics.get(r["topic"], 0) + 1

    weakest_topic = max(wrong_topics, key=wrong_topics.get) if wrong_topics else None

    return {
        "student": dict(student),
        "total_attempts": total_attempts,
        "total_submissions": total_attempts,
        "solved_count": solved_count,
        "success_rate": success_rate,
        "weakest_topic": weakest_topic
    }


def reset_student_progress(student_id=1):
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        UPDATE students
        SET current_rating = 800, locked_topic = NULL, remedial_solved = 0
        WHERE id = ?
    """, (student_id,))
    cur.execute("DELETE FROM submissions WHERE student_id = ?", (student_id,))

    conn.commit()
    conn.close()
    return {"status": "reset", "student_id": student_id, "current_rating": 800}


if __name__ == "__main__":
    init_db()
    print("DB ready.")
