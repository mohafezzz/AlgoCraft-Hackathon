import os
import tempfile
import unittest
import database as db


class TestAdaptiveEngine(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        self.orig_db = db.DB_PATH
        db.DB_PATH = self.tmp.name
        db.init_db()

        conn = db.get_db()
        cur = conn.cursor()
        for idx in range(1, 5):
            cur.execute("""
                INSERT INTO problems (
                    title, topic, rating, description, input_desc, output_desc,
                    sample_input, sample_output, test_cases
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                f"DP Task {idx}", "Dynamic Programming", 800,
                "Solve DP task.", "Input", "Output",
                "1", "1", '[{"in":"1","out":"1","is_sample":true}]'
            ))
        conn.commit()
        conn.close()

        self.user = db.register_user("adapt@example.com", "Adapt", "Pass1234")

    def tearDown(self):
        db.DB_PATH = self.orig_db
        if os.path.exists(self.tmp.name):
            os.remove(self.tmp.name)

    def test_lock_remedial_unlock_and_rating_cap(self):
        sid = self.user["id"]

        res_err = db.update_after_submission(sid, 1, "Judge Error")
        self.assertIsNone(res_err["student"]["locked_topic"])

        for _ in range(3):
            res = db.update_after_submission(sid, 1, "Wrong Answer")

        self.assertTrue(res["locked_now"])
        self.assertEqual(res["student"]["locked_topic"], "Dynamic Programming")

        for pid in (1, 2):
            mid = db.update_after_submission(sid, pid, "Accepted")
            self.assertFalse(mid["unlocked_now"])
            self.assertEqual(mid["student"]["remedial_solved"], pid)

        done = db.update_after_submission(sid, 3, "Accepted")
        self.assertTrue(done["unlocked_now"])
        self.assertIsNone(done["student"]["locked_topic"])
        self.assertEqual(done["student"]["current_rating"], 900)

        for _ in range(15):
            capped = db.update_after_submission(sid, 4, "Accepted")
        self.assertEqual(capped["student"]["current_rating"], 1600)


if __name__ == "__main__":
    unittest.main()
