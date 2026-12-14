import json
import re
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from werkzeug.security import check_password_hash, generate_password_hash

DB_PATH = "algocraft.db"

RATING_STEP = 100
MAX_RATING = 1600
MIN_RATING = 800
CONSECUTIVE_FAILS_TO_LOCK = 3
REMEDIAL_TARGET = 3
MAX_FAILED_LOGINS = 5
LOCKOUT_MINUTES = 10

PRESET_AVATARS = {
    "default", "coder", "ninja", "bot", "rocket", "terminal", "wizard", "fox"
}


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _sanitize_student(row):
    if not row:
        return None
    data = dict(row)
    data.pop("password_hash", None)
    data.pop("guest_token", None)
    return data


def _generate_unique_handle(cur, prefix="guest"):
    clean_prefix = re.sub(r"[^a-z0-9-]", "", prefix.lower()).strip("-") or "user"
    clean_prefix = clean_prefix[:15]
    for _ in range(50):
        suffix = secrets.randbelow(9000) + 1000
        candidate = f"{clean_prefix}-{suffix}"
        cur.execute("SELECT 1 FROM students WHERE handle = ?", (candidate,))
        if not cur.fetchone():
            return candidate
    return f"{clean_prefix}-{secrets.token_hex(4)}"


def generate_starter_code(problem):
    sample_in = (problem.get("sample_input") or "").strip()
    lines = [line for line in sample_in.splitlines() if line.strip()]
    hint = f"# Sample input lines: {len(lines)}" if lines else "# Read input from stdin"

    py_code = (
        "import sys\n\n"
        "def solve():\n"
        f"    {hint}\n"
        "    data = sys.stdin.read().split()\n"
        "    if not data:\n"
        "        return\n\n"
        "if __name__ == '__main__':\n"
        "    solve()\n"
    )
    cpp_code = (
        "#include <bits/stdc++.h>\n"
        "using namespace std;\n\n"
        "int main() {\n"
        "    ios::sync_with_stdio(false);\n"
        "    cin.tie(nullptr);\n"
        "    \n"
        "    return 0;\n"
        "}\n"
    )
    return json.dumps({"python": py_code, "cpp": cpp_code})


def _migrate_students_if_needed(conn):
    cur = conn.cursor()
    cur.execute("PRAGMA table_info(students)")
    cols_info = cur.fetchall()
    if not cols_info:
        return

    existing_cols = {row["name"]: dict(row) for row in cols_info}
    email_not_null = existing_cols.get("email", {}).get("notnull", 0) == 1
    required_cols = {
        "id", "email", "name", "display_name", "handle", "avatar",
        "guest_token", "password_hash", "is_guest", "email_verified",
        "failed_logins", "locked_until", "current_rating", "locked_topic",
        "remedial_solved", "consecutive_fails", "last_fail_topic",
        "created_at", "last_seen"
    }

    if not email_not_null and required_cols.issubset(existing_cols.keys()):
        return

    cur.execute("PRAGMA foreign_keys = OFF")
    cur.execute("SELECT * FROM students")
    old_rows = [dict(r) for r in cur.fetchall()]

    cur.execute("""
        CREATE TABLE students_new (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE,
            name TEXT NOT NULL,
            display_name TEXT,
            handle TEXT UNIQUE,
            avatar TEXT DEFAULT 'default',
            guest_token TEXT UNIQUE,
            password_hash TEXT DEFAULT NULL,
            is_guest INTEGER DEFAULT 1,
            email_verified INTEGER DEFAULT 0,
            failed_logins INTEGER DEFAULT 0,
            locked_until TEXT DEFAULT NULL,
            current_rating INTEGER DEFAULT 800,
            locked_topic TEXT DEFAULT NULL,
            remedial_solved INTEGER DEFAULT 0,
            consecutive_fails INTEGER DEFAULT 0,
            last_fail_topic TEXT DEFAULT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    used_handles = set()
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    for r in old_rows:
        raw_email = r.get("email")
        email = raw_email.strip().lower() if isinstance(raw_email, str) and raw_email.strip() else None
        name = (r.get("name") or "User").strip() or "User"
        display_name = (r.get("display_name") or name).strip()

        handle = r.get("handle")
        if not handle or handle in used_handles:
            handle = f"user-{r['id']}"
            while handle in used_handles:
                handle = f"user-{r['id']}-{secrets.randbelow(900) + 100}"
        used_handles.add(handle)

        is_guest = r.get("is_guest")
        if is_guest is None:
            is_guest = 0 if email else 1

        cur.execute("""
            INSERT INTO students_new (
                id, email, name, display_name, handle, avatar, guest_token,
                password_hash, is_guest, email_verified, failed_logins,
                locked_until, current_rating, locked_topic, remedial_solved,
                consecutive_fails, last_fail_topic, created_at, last_seen
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            r["id"],
            email,
            name,
            display_name,
            handle,
            r.get("avatar") or "default",
            r.get("guest_token"),
            r.get("password_hash"),
            is_guest,
            r.get("email_verified", 0),
            r.get("failed_logins", 0),
            r.get("locked_until"),
            r.get("current_rating", 800),
            r.get("locked_topic"),
            r.get("remedial_solved", 0),
            r.get("consecutive_fails", 0),
            r.get("last_fail_topic"),
            r.get("created_at") or now_str,
            r.get("last_seen") or now_str,
        ))

    cur.execute("DROP TABLE students")
    cur.execute("ALTER TABLE students_new RENAME TO students")
    cur.execute("PRAGMA foreign_keys = ON")


def _migrate_problems_if_needed(conn):
    cur = conn.cursor()
    cur.execute("PRAGMA table_info(problems)")
    cols_info = cur.fetchall()
    if not cols_info:
        return

    existing_cols = {row["name"] for row in cols_info}
    if "time_limit" not in existing_cols:
        cur.execute("ALTER TABLE problems ADD COLUMN time_limit REAL DEFAULT 2.0")
    if "memory_limit" not in existing_cols:
        cur.execute("ALTER TABLE problems ADD COLUMN memory_limit INTEGER DEFAULT 256")
    if "starter_code" not in existing_cols:
        cur.execute("ALTER TABLE problems ADD COLUMN starter_code TEXT DEFAULT ''")


def init_db():
    conn = get_db()
    _migrate_students_if_needed(conn)
    _migrate_problems_if_needed(conn)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE,
            name TEXT NOT NULL,
            display_name TEXT,
            handle TEXT UNIQUE,
            avatar TEXT DEFAULT 'default',
            guest_token TEXT UNIQUE,
            password_hash TEXT DEFAULT NULL,
            is_guest INTEGER DEFAULT 1,
            email_verified INTEGER DEFAULT 0,
            failed_logins INTEGER DEFAULT 0,
            locked_until TEXT DEFAULT NULL,
            current_rating INTEGER DEFAULT 800,
            locked_topic TEXT DEFAULT NULL,
            remedial_solved INTEGER DEFAULT 0,
            consecutive_fails INTEGER DEFAULT 0,
            last_fail_topic TEXT DEFAULT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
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
            test_cases TEXT NOT NULL,
            time_limit REAL DEFAULT 2.0,
            memory_limit INTEGER DEFAULT 256,
            starter_code TEXT DEFAULT ''
        )
    """)

    cur.execute("CREATE INDEX IF NOT EXISTS idx_problems_rating ON problems (rating)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_problems_topic ON problems (topic)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_problems_rating_topic ON problems (rating, topic)")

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

    cur.execute("""
        CREATE TABLE IF NOT EXISTS rating_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            rating INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students (id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS bookmarks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            problem_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (student_id, problem_id),
            FOREIGN KEY (student_id) REFERENCES students (id),
            FOREIGN KEY (problem_id) REFERENCES problems (id)
        )
    """)

    conn.commit()
    conn.close()


# --- Guest & Accounts (ACC-2 to ACC-4) ---

def create_guest():
    conn = get_db()
    cur = conn.cursor()

    token = secrets.token_urlsafe(32)
    handle = _generate_unique_handle(cur, "guest")

    cur.execute("""
        INSERT INTO students (
            email, name, display_name, handle, avatar, guest_token,
            is_guest, current_rating
        ) VALUES (?, ?, ?, ?, ?, ?, 1, ?)
    """, (None, handle, handle, handle, "default", token, MIN_RATING))
    student_id = cur.lastrowid

    cur.execute(
        "INSERT INTO rating_history (student_id, rating) VALUES (?, ?)",
        (student_id, MIN_RATING)
    )

    cur.execute("SELECT * FROM students WHERE id = ?", (student_id,))
    student = _sanitize_student(cur.fetchone())

    conn.commit()
    conn.close()
    return {"student": student, "token": token}


def get_student_by_token(token):
    if not token or not isinstance(token, str):
        return None
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM students WHERE guest_token = ?", (token.strip(),))
    row = cur.fetchone()
    if not row:
        conn.close()
        return None

    cur.execute(
        "UPDATE students SET last_seen = CURRENT_TIMESTAMP WHERE id = ?",
        (row["id"],)
    )
    conn.commit()
    cur.execute("SELECT * FROM students WHERE id = ?", (row["id"],))
    student = _sanitize_student(cur.fetchone())
    conn.close()
    return student


def get_or_create_student(email=None, name=None):
    if not email or not str(email).strip():
        return create_guest()["student"]

    clean_email = str(email).strip().lower()
    clean_name = (str(name).strip() if name else "") or clean_email.split("@")[0]

    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM students WHERE email = ?", (clean_email,))
    existing = cur.fetchone()
    if existing:
        student = _sanitize_student(existing)
        conn.close()
        return student

    handle = _generate_unique_handle(cur, clean_name)
    cur.execute("""
        INSERT INTO students (
            email, name, display_name, handle, avatar, is_guest, current_rating
        ) VALUES (?, ?, ?, ?, 'default', 0, ?)
    """, (clean_email, clean_name, clean_name, handle, MIN_RATING))
    student_id = cur.lastrowid

    cur.execute(
        "INSERT INTO rating_history (student_id, rating) VALUES (?, ?)",
        (student_id, MIN_RATING)
    )

    cur.execute("SELECT * FROM students WHERE id = ?", (student_id,))
    student = _sanitize_student(cur.fetchone())
    conn.commit()
    conn.close()
    return student


def update_profile(student_id, display_name=None, handle=None, avatar=None):
    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT * FROM students WHERE id = ?", (student_id,))
    student = cur.fetchone()
    if not student:
        conn.close()
        raise ValueError("STUDENT_NOT_FOUND")

    updates = []
    params = []

    if display_name is not None:
        clean_dn = str(display_name).strip()
        if not (1 <= len(clean_dn) <= 40):
            conn.close()
            raise ValueError("INVALID_DISPLAY_NAME")
        updates.append("display_name = ?")
        params.append(clean_dn)

    if handle is not None:
        clean_handle = str(handle).strip().lower()
        if not re.match(r"^[a-z0-9-]{3,24}$", clean_handle):
            conn.close()
            raise ValueError("INVALID_HANDLE")
        cur.execute(
            "SELECT 1 FROM students WHERE handle = ? AND id != ?",
            (clean_handle, student_id)
        )
        if cur.fetchone():
            conn.close()
            raise ValueError("HANDLE_EXISTS")
        updates.append("handle = ?")
        params.append(clean_handle)

    if avatar is not None:
        clean_avatar = str(avatar).strip()
        if not clean_avatar or len(clean_avatar) > 16 or "<" in clean_avatar or ">" in clean_avatar:
            conn.close()
            raise ValueError("INVALID_AVATAR")
        if clean_avatar not in PRESET_AVATARS and any(ch.isalnum() for ch in clean_avatar):
            conn.close()
            raise ValueError("INVALID_AVATAR")
        updates.append("avatar = ?")
        params.append(clean_avatar)

    if updates:
        params.append(student_id)
        cur.execute(f"UPDATE students SET {', '.join(updates)} WHERE id = ?", params)
        conn.commit()

    cur.execute("SELECT * FROM students WHERE id = ?", (student_id,))
    updated = _sanitize_student(cur.fetchone())
    conn.close()
    return updated


def _compute_streak(solved_dates):
    if not solved_dates:
        return 0
    dates = sorted({datetime.strptime(d, "%Y-%m-%d").date() for d in solved_dates if d}, reverse=True)
    if not dates:
        return 0
    today = datetime.now(timezone.utc).date()
    if dates[0] < today - timedelta(days=1):
        return 0
    streak = 0
    expected = dates[0]
    for d in dates:
        if d == expected:
            streak += 1
            expected -= timedelta(days=1)
        elif d < expected:
            break
    return streak


def get_profile(student_id):
    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT * FROM students WHERE id = ?", (student_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return None
    student = _sanitize_student(row)

    cur.execute("""
        SELECT s.id, s.problem_id, s.language, s.verdict, s.created_at,
               p.title AS problem_title, p.topic, p.rating
        FROM submissions s
        JOIN problems p ON s.problem_id = p.id
        WHERE s.student_id = ?
        ORDER BY s.id DESC
    """, (student_id,))
    sub_rows = [dict(r) for r in cur.fetchall()]

    total_attempts = len(sub_rows)
    accepted_attempts = sum(1 for r in sub_rows if r["verdict"] == "Accepted")
    solved_ids = {r["problem_id"] for r in sub_rows if r["verdict"] == "Accepted"}
    solved_count = len(solved_ids)
    success_rate = round((accepted_attempts / total_attempts) * 100, 1) if total_attempts > 0 else 0.0

    topic_stats = {}
    wrong_by_topic = {}
    for r in sub_rows:
        t = r["topic"]
        if t not in topic_stats:
            topic_stats[t] = {"solved": 0, "wrong": 0, "attempts": 0}
        topic_stats[t]["attempts"] += 1
        if r["verdict"] == "Accepted":
            topic_stats[t]["solved"] += 1
        else:
            topic_stats[t]["wrong"] += 1
            wrong_by_topic[t] = wrong_by_topic.get(t, 0) + 1

    weakest_topic = max(wrong_by_topic, key=wrong_by_topic.get) if wrong_by_topic else None

    cur.execute("""
        SELECT DISTINCT DATE(created_at) AS solve_day
        FROM submissions
        WHERE student_id = ? AND verdict = 'Accepted'
    """, (student_id,))
    streak = _compute_streak([r["solve_day"] for r in cur.fetchall()])

    cur.execute(
        "SELECT rating, created_at FROM rating_history WHERE student_id = ? ORDER BY id ASC",
        (student_id,)
    )
    history = [dict(r) for r in cur.fetchall()]
    max_rating = max([student["current_rating"]] + [h["rating"] for h in history])

    cur.execute("SELECT COUNT(*) AS cnt FROM notes WHERE student_id = ?", (student_id,))
    notes_count = cur.fetchone()["cnt"]

    cur.execute("SELECT COUNT(*) AS cnt FROM bookmarks WHERE student_id = ?", (student_id,))
    bookmarks_count = cur.fetchone()["cnt"]

    conn.close()

    last_active = sub_rows[0]["created_at"] if sub_rows else student["last_seen"]

    return {
        "id": student["id"],
        "name": student["name"],
        "display_name": student["display_name"] or student["name"],
        "handle": student["handle"],
        "avatar": student["avatar"],
        "email": student["email"],
        "is_guest": bool(student["is_guest"]),
        "created_at": student["created_at"],
        "last_seen": student["last_seen"],
        "last_active": last_active,
        "current_rating": student["current_rating"],
        "max_rating": max_rating,
        "solved_count": solved_count,
        "total_attempts": total_attempts,
        "success_rate": success_rate,
        "streak": streak,
        "topic_stats": topic_stats,
        "wrong_by_topic": wrong_by_topic,
        "weakest_topic": weakest_topic,
        "locked_topic": student["locked_topic"],
        "remedial_solved": student["remedial_solved"],
        "recent_submissions": sub_rows[:10],
        "notes_count": notes_count,
        "bookmarks_count": bookmarks_count,
        "rating_history": history,
    }


def get_public_profile(handle):
    if not handle or not isinstance(handle, str):
        return None
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id FROM students WHERE handle = ?", (handle.strip().lower(),))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None

    profile = get_profile(row["id"])
    if not profile:
        return None

    profile.pop("email", None)
    profile.pop("notes_count", None)
    profile.pop("bookmarks_count", None)
    return profile


# --- Authentication (AUTH-2 to AUTH-4) ---

def register_user(email, name, password, guest_student_id=None):
    if not email or not isinstance(email, str):
        raise ValueError("INVALID_EMAIL")
    clean_email = email.strip().lower()
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", clean_email):
        raise ValueError("INVALID_EMAIL")

    clean_name = (str(name).strip() if name is not None else "")
    if not (1 <= len(clean_name) <= 60):
        raise ValueError("INVALID_NAME")

    if not isinstance(password, str) or len(password) < 8:
        raise ValueError("WEAK_PASSWORD")

    pw_hash = generate_password_hash(password)
    conn = get_db()
    cur = conn.cursor()

    if guest_student_id is not None:
        cur.execute(
            "SELECT 1 FROM students WHERE email = ? AND id != ?",
            (clean_email, guest_student_id)
        )
        if cur.fetchone():
            conn.close()
            raise ValueError("EMAIL_EXISTS")

        cur.execute("SELECT * FROM students WHERE id = ?", (guest_student_id,))
        guest = cur.fetchone()
        if not guest:
            conn.close()
            raise ValueError("GUEST_NOT_FOUND")
        if not guest["is_guest"]:
            conn.close()
            raise ValueError("ALREADY_REGISTERED")

        cur.execute("""
            UPDATE students
            SET email = ?, name = ?, display_name = ?, password_hash = ?,
                is_guest = 0, guest_token = NULL, failed_logins = 0,
                locked_until = NULL, last_seen = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (clean_email, clean_name, clean_name, pw_hash, guest_student_id))
        student_id = guest_student_id
    else:
        cur.execute("SELECT 1 FROM students WHERE email = ?", (clean_email,))
        if cur.fetchone():
            conn.close()
            raise ValueError("EMAIL_EXISTS")

        handle = _generate_unique_handle(cur, clean_name)
        cur.execute("""
            INSERT INTO students (
                email, name, display_name, handle, avatar, password_hash,
                is_guest, current_rating
            ) VALUES (?, ?, ?, ?, 'default', ?, 0, ?)
        """, (clean_email, clean_name, clean_name, handle, pw_hash, MIN_RATING))
        student_id = cur.lastrowid

        cur.execute(
            "INSERT INTO rating_history (student_id, rating) VALUES (?, ?)",
            (student_id, MIN_RATING)
        )

    cur.execute("SELECT * FROM students WHERE id = ?", (student_id,))
    student = _sanitize_student(cur.fetchone())
    conn.commit()
    conn.close()
    return student


def authenticate(email, password):
    if not email or not password or not isinstance(email, str) or not isinstance(password, str):
        return None

    clean_email = email.strip().lower()
    now = datetime.now(timezone.utc)

    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM students WHERE email = ?", (clean_email,))
    student = cur.fetchone()

    if not student or not student["password_hash"]:
        conn.close()
        return None

    if student["locked_until"]:
        locked_dt = datetime.fromisoformat(student["locked_until"])
        if locked_dt.tzinfo is None:
            locked_dt = locked_dt.replace(tzinfo=timezone.utc)
        if now < locked_dt:
            conn.close()
            return None

    if not check_password_hash(student["password_hash"], password):
        fails = (student["failed_logins"] or 0) + 1
        locked_until = (now + timedelta(minutes=LOCKOUT_MINUTES)).isoformat() if fails >= MAX_FAILED_LOGINS else None
        cur.execute(
            "UPDATE students SET failed_logins = ?, locked_until = ? WHERE id = ?",
            (fails, locked_until, student["id"])
        )
        conn.commit()
        conn.close()
        return None

    cur.execute("""
        UPDATE students
        SET failed_logins = 0, locked_until = NULL, last_seen = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (student["id"],))
    conn.commit()
    cur.execute("SELECT * FROM students WHERE id = ?", (student["id"],))
    authed = _sanitize_student(cur.fetchone())
    conn.close()
    return authed


def change_password(student_id, old_password, new_password):
    if not isinstance(new_password, str) or len(new_password) < 8:
        raise ValueError("WEAK_PASSWORD")

    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM students WHERE id = ?", (student_id,))
    student = cur.fetchone()
    if not student or not student["password_hash"]:
        conn.close()
        raise ValueError("INVALID_CREDENTIALS")

    if not check_password_hash(student["password_hash"], old_password or ""):
        conn.close()
        raise ValueError("INVALID_CREDENTIALS")

    cur.execute(
        "UPDATE students SET password_hash = ? WHERE id = ?",
        (generate_password_hash(new_password), student_id)
    )
    conn.commit()
    conn.close()
    return True


def delete_account(student_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM notes WHERE student_id = ?", (student_id,))
    cur.execute("DELETE FROM submissions WHERE student_id = ?", (student_id,))
    cur.execute("DELETE FROM bookmarks WHERE student_id = ?", (student_id,))
    cur.execute("DELETE FROM rating_history WHERE student_id = ?", (student_id,))
    cur.execute("DELETE FROM students WHERE id = ?", (student_id,))
    deleted = cur.rowcount > 0
    conn.commit()
    conn.close()
    return deleted


# --- Problems & Adaptive Engine (DB-1 to DB-3, DB-5) ---

def get_problem_by_id(problem_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM problems WHERE id = ?", (problem_id,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    prob = dict(row)
    if not prob.get("starter_code"):
        prob["starter_code"] = generate_starter_code(prob)
    return prob


def get_test_cases(problem_id):
    prob = get_problem_by_id(problem_id)
    if not prob:
        return []
    raw = prob.get("test_cases")
    if isinstance(raw, list):
        return raw
    if not raw:
        return []
    return json.loads(raw)


def record_submission(student_id, problem_id, code, language, verdict):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO submissions (student_id, problem_id, code, language, verdict)
        VALUES (?, ?, ?, ?, ?)
    """, (student_id, problem_id, code, language, verdict))
    sub_id = cur.lastrowid
    cur.execute(
        "UPDATE students SET last_seen = CURRENT_TIMESTAMP WHERE id = ?",
        (student_id,)
    )
    conn.commit()
    conn.close()
    return sub_id


def update_after_submission(student_id, problem_id, verdict):
    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT * FROM students WHERE id = ?", (student_id,))
    student = cur.fetchone()
    cur.execute("SELECT * FROM problems WHERE id = ?", (problem_id,))
    problem = cur.fetchone()

    if not student or not problem:
        conn.close()
        return None

    old_rating = student["current_rating"]
    current_rating = old_rating
    locked_topic = student["locked_topic"]
    remedial_solved = student["remedial_solved"] or 0
    consecutive_fails = student["consecutive_fails"] or 0
    last_fail_topic = student["last_fail_topic"]
    topic = problem["topic"]

    locked_now = False
    unlocked_now = False

    if verdict == "Accepted":
        consecutive_fails = 0
        last_fail_topic = None

        if locked_topic:
            if topic == locked_topic:
                remedial_solved += 1
                if remedial_solved >= REMEDIAL_TARGET:
                    locked_topic = None
                    remedial_solved = 0
                    unlocked_now = True
                    current_rating = min(MAX_RATING, current_rating + RATING_STEP)
            else:
                current_rating = min(MAX_RATING, current_rating + RATING_STEP)
        else:
            current_rating = min(MAX_RATING, current_rating + RATING_STEP)

        if current_rating != old_rating:
            cur.execute(
                "INSERT INTO rating_history (student_id, rating) VALUES (?, ?)",
                (student_id, current_rating)
            )
    elif verdict != "Judge Error":
        if not locked_topic:
            if last_fail_topic == topic:
                consecutive_fails += 1
            else:
                last_fail_topic = topic
                consecutive_fails = 1

            if consecutive_fails >= CONSECUTIVE_FAILS_TO_LOCK:
                locked_topic = topic
                remedial_solved = 0
                consecutive_fails = 0
                last_fail_topic = None
                locked_now = True

    cur.execute("""
        UPDATE students
        SET current_rating = ?, locked_topic = ?, remedial_solved = ?,
            consecutive_fails = ?, last_fail_topic = ?, last_seen = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (
        current_rating, locked_topic, remedial_solved,
        consecutive_fails, last_fail_topic, student_id
    ))
    conn.commit()

    cur.execute("SELECT * FROM students WHERE id = ?", (student_id,))
    updated = _sanitize_student(cur.fetchone())
    conn.close()

    return {
        "student": updated,
        "rating_changed": current_rating != old_rating,
        "locked_now": locked_now,
        "unlocked_now": unlocked_now,
    }


def get_next_problem(student_identifier):
    conn = get_db()
    cur = conn.cursor()

    if isinstance(student_identifier, int):
        cur.execute("SELECT * FROM students WHERE id = ?", (student_identifier,))
    else:
        ident = str(student_identifier).strip()
        cur.execute(
            "SELECT * FROM students WHERE email = ? OR handle = ? OR guest_token = ?",
            (ident.lower(), ident.lower(), ident)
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
    not_in_sql = f"AND id NOT IN ({','.join('?' * len(solved_ids))})" if solved_ids else ""

    prob = None
    target_rating = student["current_rating"]

    if student["locked_topic"]:
        cur.execute(
            f"SELECT * FROM problems WHERE topic = ? {not_in_sql} ORDER BY ABS(rating - ?) ASC, RANDOM() LIMIT 1",
            [student["locked_topic"], *solved_ids, target_rating]
        )
        prob = cur.fetchone()

        if not prob:
            cur.execute(
                "SELECT * FROM problems WHERE topic = ? ORDER BY ABS(rating - ?) ASC, RANDOM() LIMIT 1",
                (student["locked_topic"], target_rating)
            )
            prob = cur.fetchone()

    if not prob:
        cur.execute(
            f"SELECT * FROM problems WHERE 1=1 {not_in_sql} ORDER BY ABS(rating - ?) ASC, RANDOM() LIMIT 1",
            [*solved_ids, target_rating]
        )
        prob = cur.fetchone()

    if not prob:
        cur.execute(
            "SELECT * FROM problems ORDER BY ABS(rating - ?) ASC, RANDOM() LIMIT 1",
            (target_rating,)
        )
        prob = cur.fetchone()

    conn.close()

    if not prob:
        return None

    prob_dict = dict(prob)
    prob_dict.pop("test_cases", None)
    if not prob_dict.get("starter_code"):
        prob_dict["starter_code"] = generate_starter_code(prob_dict)

    return {
        "student": _sanitize_student(student),
        "problem": prob_dict
    }


def get_student_stats(student_id):
    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT * FROM students WHERE id = ?", (student_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return None
    student = _sanitize_student(row)

    cur.execute("""
        SELECT s.id, s.problem_id, s.language, s.verdict, s.created_at,
               p.title AS problem_title, p.topic, p.rating
        FROM submissions s
        JOIN problems p ON s.problem_id = p.id
        WHERE s.student_id = ?
        ORDER BY s.id DESC
    """, (student_id,))
    rows = [dict(r) for r in cur.fetchall()]

    cur.execute(
        "SELECT rating, created_at FROM rating_history WHERE student_id = ? ORDER BY id ASC",
        (student_id,)
    )
    history = [dict(r) for r in cur.fetchall()]
    conn.close()

    total_attempts = len(rows)
    accepted_attempts = sum(1 for r in rows if r["verdict"] == "Accepted")
    solved_count = len({r["problem_id"] for r in rows if r["verdict"] == "Accepted"})
    success_rate = round((accepted_attempts / total_attempts) * 100, 1) if total_attempts > 0 else 0.0

    wrong_topics = {}
    topic_breakdown = {}
    for r in rows:
        t = r["topic"]
        if t not in topic_breakdown:
            topic_breakdown[t] = {"solved": 0, "wrong": 0, "total": 0}
        topic_breakdown[t]["total"] += 1
        if r["verdict"] == "Accepted":
            topic_breakdown[t]["solved"] += 1
        else:
            topic_breakdown[t]["wrong"] += 1
            wrong_topics[t] = wrong_topics.get(t, 0) + 1

    weakest_topic = max(wrong_topics, key=wrong_topics.get) if wrong_topics else None

    return {
        "student": student,
        "total_attempts": total_attempts,
        "total_submissions": total_attempts,
        "solved_count": solved_count,
        "success_rate": success_rate,
        "weakest_topic": weakest_topic,
        "wrong_by_topic": wrong_topics,
        "topic_breakdown": topic_breakdown,
        "rating_history": history,
        "recent_submissions": rows[:10],
    }


def reset_student_progress(student_id):
    if student_id is None:
        raise ValueError("STUDENT_ID_REQUIRED")

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        UPDATE students
        SET current_rating = ?, locked_topic = NULL, remedial_solved = 0,
            consecutive_fails = 0, last_fail_topic = NULL
        WHERE id = ?
    """, (MIN_RATING, student_id))
    cur.execute("DELETE FROM submissions WHERE student_id = ?", (student_id,))
    cur.execute("DELETE FROM rating_history WHERE student_id = ?", (student_id,))
    cur.execute(
        "INSERT INTO rating_history (student_id, rating) VALUES (?, ?)",
        (student_id, MIN_RATING)
    )

    conn.commit()
    conn.close()
    return {"status": "reset", "student_id": student_id, "current_rating": MIN_RATING}


# --- Notes & Personal Library (DB-4, LIB-1 to LIB-4) ---

def add_note(student_id, problem_title, topic, trick_note):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO notes (student_id, problem_title, topic, trick_note)
        VALUES (?, ?, ?, ?)
    """, (student_id, str(problem_title).strip(), str(topic).strip(), str(trick_note).strip()))
    note_id = cur.lastrowid
    cur.execute("SELECT * FROM notes WHERE id = ?", (note_id,))
    note = dict(cur.fetchone())
    conn.commit()
    conn.close()
    return note


def get_notes(student_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM notes WHERE student_id = ? ORDER BY id DESC",
        (student_id,)
    )
    notes = [dict(r) for r in cur.fetchall()]
    conn.close()
    return notes


def delete_note(note_id, student_id=None):
    conn = get_db()
    cur = conn.cursor()
    if student_id is not None:
        cur.execute("DELETE FROM notes WHERE id = ? AND student_id = ?", (note_id, student_id))
    else:
        cur.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    deleted = cur.rowcount > 0
    conn.commit()
    conn.close()
    return deleted


def import_notes(student_id, notes_list):
    if not notes_list:
        return 0

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "SELECT problem_title, trick_note FROM notes WHERE student_id = ?",
        (student_id,)
    )
    existing = {(r["problem_title"], r["trick_note"]) for r in cur.fetchall()}

    imported = 0
    for item in notes_list:
        if not isinstance(item, dict):
            continue
        title = str(item.get("problem_title") or item.get("title") or "General").strip()
        topic = str(item.get("topic") or "General").strip()
        text = str(item.get("trick_note") or item.get("note") or item.get("content") or "").strip()
        if not text or (title, text) in existing:
            continue
        cur.execute("""
            INSERT INTO notes (student_id, problem_title, topic, trick_note)
            VALUES (?, ?, ?, ?)
        """, (student_id, title, topic, text))
        existing.add((title, text))
        imported += 1

    conn.commit()
    conn.close()
    return imported


def get_my_solutions(student_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT s.id, s.problem_id, s.code, s.language, s.created_at,
               p.title, p.topic, p.rating
        FROM submissions s
        JOIN problems p ON s.problem_id = p.id
        WHERE s.id IN (
            SELECT MAX(id)
            FROM submissions
            WHERE student_id = ? AND verdict = 'Accepted'
            GROUP BY problem_id
        )
        ORDER BY s.id DESC
    """, (student_id,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def get_solution(student_id, problem_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT s.id, s.problem_id, s.code, s.language, s.created_at,
               p.title, p.topic, p.rating
        FROM submissions s
        JOIN problems p ON s.problem_id = p.id
        WHERE s.student_id = ? AND s.problem_id = ? AND s.verdict = 'Accepted'
        ORDER BY s.id DESC
        LIMIT 1
    """, (student_id, problem_id))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def add_bookmark(student_id, problem_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        INSERT OR IGNORE INTO bookmarks (student_id, problem_id)
        VALUES (?, ?)
    """, (student_id, problem_id))
    conn.commit()
    conn.close()
    return True


def remove_bookmark(student_id, problem_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM bookmarks WHERE student_id = ? AND problem_id = ?",
        (student_id, problem_id)
    )
    removed = cur.rowcount > 0
    conn.commit()
    conn.close()
    return removed


def get_bookmarks(student_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT b.id AS bookmark_id, b.problem_id, b.created_at,
               p.title, p.topic, p.rating
        FROM bookmarks b
        JOIN problems p ON b.problem_id = p.id
        WHERE b.student_id = ?
        ORDER BY b.id DESC
    """, (student_id,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def get_library(student_id):
    solutions = get_my_solutions(student_id)
    bookmarks = get_bookmarks(student_id)
    notes = get_notes(student_id)
    return {
        "counts": {
            "solutions": len(solutions),
            "bookmarks": len(bookmarks),
            "notes": len(notes),
        },
        "solutions": solutions,
        "bookmarks": bookmarks,
        "notes": notes,
    }


if __name__ == "__main__":
    init_db()
    print("DB ready.")
