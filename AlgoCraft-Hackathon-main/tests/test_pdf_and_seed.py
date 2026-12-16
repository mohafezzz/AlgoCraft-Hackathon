import json
import os
import tempfile
import unittest
import database as db
import fetch_raw_problems as fr
from pdf_generator import build_competition_pdf
import seed_problems as sp


class TestPdfAndProblemBank(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        self.orig_db = db.DB_PATH
        db.DB_PATH = self.tmp.name

    def tearDown(self):
        db.DB_PATH = self.orig_db
        if os.path.exists(self.tmp.name):
            os.remove(self.tmp.name)

    def test_arabic_pdf_from_student_db(self):
        db.init_db()
        user = db.register_user("pdf@example.com", "كيرلس صبحي", "Pass1234")
        db.add_note(
            user["id"],
            "Watermelon",
            "Math",
            "لازم الرقم يكون زوجي وأكبر من اتنين عشان يتقسم نصين زوجيين من غير باقي"
        )

        buf = build_competition_pdf(student_id=user["id"])
        raw = buf.read()
        self.assertTrue(raw.startswith(b"%PDF"))
        self.assertGreater(len(raw), 2000)

    def test_problem_bank_72_cells_and_test_counts(self):
        rows = sp.seed(extra_limit=0, show_report=False)
        report = fr.build_coverage_report(rows)
        self.assertEqual(report["covered_cells"], 72)
        self.assertEqual(len(report["empty_cells"]), 0)

        conn = db.get_db()
        tcs = [json.loads(r[0]) for r in conn.execute("SELECT test_cases FROM problems").fetchall()]
        conn.close()
        self.assertTrue(all(len(tc) >= 5 for tc in tcs))


if __name__ == "__main__":
    unittest.main()
