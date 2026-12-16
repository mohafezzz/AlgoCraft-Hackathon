import os
import sqlite3
import tempfile
import unittest
import database as db


class TestDatabaseAndAccounts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        self.orig_db = db.DB_PATH
        db.DB_PATH = self.tmp.name

    def tearDown(self):
        db.DB_PATH = self.orig_db
        if os.path.exists(self.tmp.name):
            os.remove(self.tmp.name)

    def _seed_sample_problems(self):
        conn = db.get_db()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO problems (
                title, topic, rating, description, input_desc, output_desc,
                sample_input, sample_output, test_cases
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "Sum Two", "Math", 800, "Add two integers.", "Two ints", "One int",
            "1 2", "3",
            '[{"in":"1 2","out":"3","is_sample":true},{"in":"5 7","out":"12","is_sample":false}]'
        ))
        cur.execute("""
            INSERT INTO problems (
                title, topic, rating, description, input_desc, output_desc,
                sample_input, sample_output, test_cases
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "DP Climb", "Dynamic Programming", 900, "Climb stairs.", "One int", "One int",
            "3", "3",
            '[{"in":"3","out":"3","is_sample":true},{"in":"4","out":"5","is_sample":false}]'
        ))
        conn.commit()
        conn.close()

    def test_legacy_schema_migration_preserves_data(self):
        conn = sqlite3.connect(self.tmp.name)
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                current_rating INTEGER DEFAULT 800,
                locked_topic TEXT DEFAULT NULL,
                remedial_solved INTEGER DEFAULT 0
            )
        """)
        cur.execute(
            "INSERT INTO students (email, name, current_rating) VALUES (?, ?, ?)",
            ("legacy@example.com", "Legacy User", 1100)
        )
        conn.commit()
        conn.close()

        db.init_db()

        conn = db.get_db()
        row = conn.execute("SELECT * FROM students WHERE id = 1").fetchone()
        conn.close()

        self.assertIsNotNone(row)
        self.assertEqual(row["email"], "legacy@example.com")
        self.assertEqual(row["current_rating"], 1100)
        self.assertEqual(row["is_guest"], 0)
        self.assertTrue(row["handle"].startswith("user-1"))

    def test_guest_upgrade_login_lockout_and_profile_privacy(self):
        db.init_db()
        self._seed_sample_problems()

        guest_pack = db.create_guest()
        token = guest_pack["token"]
        guest = db.get_student_by_token(token)
        self.assertIsNotNone(guest)
        self.assertIsNone(db.get_student_by_token("wrong-token"))

        db.add_note(guest["id"], "Sum Two", "Math", "Check constraints")
        db.add_bookmark(guest["id"], 1)
        db.record_submission(guest["id"], 1, "print(3)", "python", "Accepted")

        user = db.register_user("kero@example.com", "Kero", "Pass1234", guest_student_id=guest["id"])
        self.assertFalse(user["is_guest"])
        self.assertIsNone(db.get_student_by_token(token))

        for _ in range(db.MAX_FAILED_LOGINS):
            self.assertIsNone(db.authenticate("kero@example.com", "WrongPass"))
        self.assertIsNone(db.authenticate("kero@example.com", "Pass1234"))

        conn = db.get_db()
        conn.execute("UPDATE students SET failed_logins = 0, locked_until = NULL WHERE id = ?", (user["id"],))
        conn.commit()
        conn.close()

        authed = db.authenticate("kero@example.com", "Pass1234")
        self.assertEqual(authed["id"], user["id"])

        db.change_password(user["id"], "Pass1234", "NewPass99")
        self.assertIsNone(db.authenticate("kero@example.com", "Pass1234"))
        self.assertIsNotNone(db.authenticate("kero@example.com", "NewPass99"))

        updated = db.update_profile(user["id"], display_name="Kerolos", handle="kerolos-dev", avatar="coder")
        self.assertEqual(updated["handle"], "kerolos-dev")

        pub = db.get_public_profile("kerolos-dev")
        self.assertIsNotNone(pub)
        self.assertNotIn("email", pub)
        self.assertNotIn("password_hash", pub)
        self.assertNotIn("guest_token", pub)
        self.assertNotIn("notes_count", pub)

        imported = db.import_notes(user["id"], [
            {"problem_title": "Sum Two", "topic": "Math", "trick_note": "Check constraints"},
            {"problem_title": "DP Climb", "topic": "Dynamic Programming", "trick_note": "Base cases first"},
        ])
        self.assertEqual(imported, 1)

        lib = db.get_library(user["id"])
        self.assertEqual(lib["counts"]["solutions"], 1)
        self.assertEqual(lib["counts"]["bookmarks"], 1)
        self.assertEqual(lib["counts"]["notes"], 2)

        self.assertTrue(db.delete_account(user["id"]))
        self.assertIsNone(db.get_profile(user["id"]))


if __name__ == "__main__":
    unittest.main()
