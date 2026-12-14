# AlgoCraft - JudgeCraft 2026

## تقسيمة الملفات والأدوار:
- `app.py`: السيرفر الرئيسي والربط النهائي + طبقة الأمان DevSec (محمد - Team Lead).
- `judge_engine.py`: قاعدة البيانات ومحرك تصحيح الأكواد (كيرو).
- `ai_mentor.py` & `pdf_generator.py`: تحليل الأخطاء بالـ AI ومولد كتاب المسابقات (عمرو).
- `templates/` & `static/`: واجهات المستخدم (عمرو).
- `problems_data/` & QA: تجهيز بنك المسائل واختبار الجودة (ح).
### Environment & Testing
- Copy `.env.example` to `.env` to configure `JUDGE_URL`, `JUDGE_API_KEY`, and adaptive rating thresholds.
- Problem bank data is stored in `problems_data/curated_problems.json` and seeded via `python seed_problems.py`.
- Run backend tests with `python -m unittest discover -s tests -v`.
