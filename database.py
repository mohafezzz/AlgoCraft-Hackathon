import sqlite3
from datetime import datetime

class DatabaseManager:
    def __init__(self, db_path="algocraft.db"):
        self.db_path = db_path
        self.init_db()

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        conn = self.get_connection()
        cursor = conn.cursor()

        # جدول المستخدمين
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT,
                level TEXT DEFAULT 'Level 1 - IT',
                xp INTEGER DEFAULT 100,
                streak INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # جدول المسائل المولدة
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS problems (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                topic TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                description TEXT NOT NULL,
                starter_code TEXT,
                test_cases TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # جدول التسليمات
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                problem_id INTEGER NOT NULL,
                code TEXT NOT NULL,
                language TEXT NOT NULL,
                status TEXT NOT NULL,
                submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (problem_id) REFERENCES problems (id)
            )
        """)

        # جدول تحليل الأداء لكل Topic
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS performance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                topic TEXT NOT NULL,
                attempts INTEGER DEFAULT 0,
                solved INTEGER DEFAULT 0,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, topic),
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)

        # جدول الملاحظات الذكية (Notebook)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                topic TEXT DEFAULT 'General',
                content TEXT NOT NULL,
                code_snippet TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)

        conn.commit()
        conn.close()

    # ================= USERS =================
    def create_user(self, username, password_hash, full_name="", level="Level 1 - IT"):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (username, password_hash, full_name, level) VALUES (?, ?, ?, ?)",
            (username, password_hash, full_name, level)
        )
        user_id = cursor.lastrowid
        # إضافة بيانات مبدئية للرادار عشان الرسم البياني يظهر بشكل جذاب من أول لحظة
        default_topics = ["Arrays", "Strings", "Math", "Sorting", "DP", "Graphs"]
        for t in default_topics:
            cursor.execute(
                "INSERT OR IGNORE INTO performance (user_id, topic, attempts, solved) VALUES (?, ?, 1, 0)",
                (user_id, t)
            )
        conn.commit()
        conn.close()
        return user_id

    def get_user_by_username(self, username):
        conn = self.get_connection()
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()
        return dict(user) if user else None

    def get_user_by_id(self, user_id):
        conn = self.get_connection()
        user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        conn.close()
        return dict(user) if user else None

    def add_xp(self, user_id, points):
        conn = self.get_connection()
        conn.execute("UPDATE users SET xp = xp + ? WHERE id = ?", (points, user_id))
        conn.commit()
        conn.close()

    # ================= PROBLEMS & SUBMISSIONS =================
    def save_problem(self, title, topic, difficulty, description, starter_code, test_cases):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO problems (title, topic, difficulty, description, starter_code, test_cases)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (title, topic, difficulty, description, starter_code, test_cases)
        )
        prob_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return prob_id

    def get_problem(self, problem_id):
        conn = self.get_connection()
        prob = conn.execute("SELECT * FROM problems WHERE id = ?", (problem_id,)).fetchone()
        conn.close()
        return dict(prob) if prob else None

    def save_submission(self, user_id, problem_id, code, language, status):
        conn = self.get_connection()
        conn.execute(
            "INSERT INTO submissions (user_id, problem_id, code, language, status) VALUES (?, ?, ?, ?, ?)",
            (user_id, problem_id, code, language, status)
        )
        conn.commit()
        conn.close()

    # ================= PERFORMANCE & STATS =================
    def log_performance(self, user_id, topic, is_solved=False):
        conn = self.get_connection()
        solved_inc = 1 if is_solved else 0
        conn.execute("""
            INSERT INTO performance (user_id, topic, attempts, solved, last_updated)
            VALUES (?, ?, 1, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id, topic) DO UPDATE SET
                attempts = attempts + 1,
                solved = solved + ?,
                last_updated = CURRENT_TIMESTAMP
        """, (user_id, topic, solved_inc, solved_inc))
        conn.commit()
        conn.close()

    def get_user_stats(self, user_id):
        conn = self.get_connection()
        perf_rows = conn.execute("SELECT * FROM performance WHERE user_id = ?", (user_id,)).fetchall()
        sub_count = conn.execute("SELECT COUNT(*) as c FROM submissions WHERE user_id = ?", (user_id,)).fetchone()["c"]
        acc_count = conn.execute(
            "SELECT COUNT(*) as c FROM submissions WHERE user_id = ? AND status = 'ACCEPTED'", (user_id,)
        ).fetchone()["c"]
        recent_subs = conn.execute("""
            SELECT s.*, p.title, p.topic, p.difficulty
            FROM submissions s
            JOIN problems p ON s.problem_id = p.id
            WHERE s.user_id = ?
            ORDER BY s.submitted_at DESC LIMIT 5
        """, (user_id,)).fetchall()
        conn.close()

        topics = []
        scores = []
        weakest_topic = "Arrays"
        lowest_ratio = 2.0

        for r in perf_rows:
            t = r["topic"]
            att = max(r["attempts"], 1)
            sol = r["solved"]
            ratio = sol / att
            percentage = min(int(ratio * 100), 100)
            topics.append(t)
            scores.append(percentage)
            if ratio < lowest_ratio:
                lowest_ratio = ratio
                weakest_topic = t

        accuracy = round((acc_count / sub_count) * 100, 1) if sub_count > 0 else 0

        return {
            "total_submissions": sub_count,
            "accepted_count": acc_count,
            "accuracy": accuracy,
            "topics": topics,
            "scores": scores,
            "weakest_topic": weakest_topic,
            "recent_submissions": [dict(r) for r in recent_subs]
        }

    # ================= NOTES =================
    def add_note(self, user_id, title, content, topic="General", code_snippet=""):
        conn = self.get_connection()
        conn.execute(
            "INSERT INTO notes (user_id, title, topic, content, code_snippet) VALUES (?, ?, ?, ?, ?)",
            (user_id, title, topic, content, code_snippet)
        )
        conn.commit()
        conn.close()

    def get_user_notes(self, user_id):
        conn = self.get_connection()
        rows = conn.execute(
            "SELECT * FROM notes WHERE user_id = ? ORDER BY created_at DESC", (user_id,)
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def delete_note(self, note_id, user_id):
        conn = self.get_connection()
        conn.execute("DELETE FROM notes WHERE id = ? AND user_id = ?", (note_id, user_id))
        conn.commit()
        conn.close()
