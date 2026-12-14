import json
import re
import time
import requests

DATASET_NAME = "open-r1/codeforces"
HF_API = "https://datasets-server.huggingface.co/rows"

RATINGS = [800, 900, 1000, 1100, 1200, 1300, 1400, 1500, 1600]
TOPICS = [
    "Math",
    "Strings",
    "Greedy",
    "Arrays",
    "Binary Search",
    "Two Pointers",
    "Data Structures",
    "Dynamic Programming",
]

TAGS_MAP = {
    "math": "Math",
    "number theory": "Math",
    "combinatorics": "Math",
    "geometry": "Math",
    "strings": "Strings",
    "greedy": "Greedy",
    "constructive algorithms": "Greedy",
    "implementation": "Arrays",
    "sortings": "Arrays",
    "brute force": "Arrays",
    "binary search": "Binary Search",
    "two pointers": "Two Pointers",
    "data structures": "Data Structures",
    "trees": "Data Structures",
    "hashing": "Data Structures",
    "dsu": "Data Structures",
    "bitmasks": "Data Structures",
    "dp": "Dynamic Programming",
    "graphs": "Dynamic Programming",
    "dfs and similar": "Dynamic Programming",
    "shortest paths": "Dynamic Programming",
}

BAD_WORDS = [
    "interactive",
    "flush the output",
    "fflush(stdout)",
    "stdout.flush()",
    "special judge",
    "any valid",
    "print any",
    "output any",
    "in any order",
    "multiple answers",
    "any solution",
    "<img",
    "![",
    "\\includegraphics",
    "\\begin{figure}",
    ".png",
    ".jpg",
    ".jpeg",
    "espresso.codeforces.com",
    "shown in the figure",
]


def clean_latex(text):
    if not text:
        return ""
    text = str(text)
    text = text.replace("$$$$$$", " ").replace("$$$", " ")
    text = re.sub(r"\$\$(.*?)\$\$", r" \1 ", text, flags=re.DOTALL)
    text = re.sub(r"\$(.*?)\$", r"\1", text)

    text = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"(\1)/(\2)", text)
    text = re.sub(r"\\dfrac\{([^{}]+)\}\{([^{}]+)\}", r"(\1)/(\2)", text)
    text = re.sub(r"\\sqrt\{([^{}]+)\}", r"sqrt(\1)", text)
    text = re.sub(r"\\(?:text|mathrm|mathbf|mathit|operatorname|textbf)\{([^{}]*)\}", r"\1", text)
    text = re.sub(r"\\pmod\{([^{}]*)\}", r" (mod \1)", text)

    symbols = {
        "\\leq": "<=", "\\le": "<=",
        "\\geq": ">=", "\\ge": ">=",
        "\\neq": "!=", "\\ne": "!=",
        "\\times": "*", "\\cdot": "*",
        "\\div": "/", "\\pm": "+-",
        "\\ldots": "...", "\\cdots": "...", "\\dots": "...",
        "\\infty": "inf", "\\rightarrow": "->", "\\to": "->",
        "\\bmod": "mod", "\\mod": "mod",
        "\\%": "%", "\\_": "_",
    }
    for k, v in symbols.items():
        text = text.replace(k, v)

    text = re.sub(r"\^\{([^{}]+)\}", r"^(\1)", text)
    text = re.sub(r"_\{([^{}]+)\}", r"_\1", text)
    text = re.sub(r"\\[a-zA-Z]+", "", text)
    text = text.replace("{", "").replace("}", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def get_topic(tags):
    if not tags:
        return None
    for t in tags:
        name = str(t).strip().lower()
        if name in TAGS_MAP:
            return TAGS_MAP[name]
    return None


def is_valid_problem(row):
    if row.get("interaction_format"):
        return False

    tags = [str(t).lower() for t in (row.get("tags") or [])]
    if "interactive" in tags or "special" in tags:
        return False

    full_text = (
        f"{row.get('title', '')} {row.get('description', '')} "
        f"{row.get('input_format', '')} {row.get('output_format', '')} "
        f"{row.get('note', '')}"
    ).lower()

    for word in BAD_WORDS:
        if word in full_text:
            return False

    return True


def parse_tests(row):
    examples = row.get("examples") or []
    official = row.get("official_tests") or []

    sample_in, sample_out = "", ""
    for ex in examples:
        i = str(ex.get("input") or "").strip()
        o = str(ex.get("output") or "").strip()
        if i and o:
            sample_in, sample_out = i, o
            break

    raw_list = official if official else examples
    tests = []
    for tc in raw_list:
        i = str(tc.get("input") or "").strip()
        o = str(tc.get("output") or "").strip()
        if not i or not o or "..." in i or "..." in o:
            continue
        if len(i) > 10000 or len(o) > 10000:
            continue
        tests.append({"in": i, "out": o})
        if len(tests) == 8:
            break

    if not sample_in and tests:
        sample_in = tests[0]["in"]
        sample_out = tests[0]["out"]

    return sample_in, sample_out, tests


def parse_solution(row):
    for key in ["solutions", "accepted_solutions", "generated_solutions"]:
        sols = row.get(key)
        if isinstance(sols, list) and sols:
            for s in sols:
                if isinstance(s, dict):
                    code = str(s.get("code") or s.get("solution") or "").strip()
                    lang = str(s.get("language") or "cpp").lower()
                    if code:
                        return code, ("python" if "py" in lang else "cpp")
                elif isinstance(s, str) and s.strip():
                    return s.strip(), ("python" if "def " in s or "import " in s else "cpp")

    editorial = str(row.get("editorial") or "")
    match = re.search(r"```(?:cpp|c\+\+|python|py)?\s*\n(.*?)```", editorial, re.DOTALL | re.IGNORECASE)
    if match:
        code = match.group(1).strip()
        return code, ("cpp" if "#include" in code else "python")

    return "", "cpp"


def fetch_rows(max_rows=25000):
    try:
        from datasets import load_dataset
        ds = load_dataset(DATASET_NAME, split="train", streaming=True)
        for idx, item in enumerate(ds):
            if idx >= max_rows:
                break
            yield item
        return
    except ImportError:
        pass

    # fallback to HF API if datasets library is not installed
    offset = 0
    while offset < max_rows:
        res = requests.get(
            HF_API,
            params={
                "dataset": DATASET_NAME,
                "config": "default",
                "split": "train",
                "offset": offset,
                "length": 100,
            },
            timeout=20,
        )
        if res.status_code == 429:
            time.sleep(2)
            continue
        res.raise_for_status()

        rows = res.json().get("rows") or []
        if not rows:
            break

        for r in rows:
            yield r.get("row", r)
        offset += len(rows)


def get_clean_candidates(limit=1080):
    per_rating = limit // len(RATINGS)
    per_topic = max(1, per_rating // len(TOPICS))

    grid = {(r, t): [] for r in RATINGS for t in TOPICS}
    extra = {r: [] for r in RATINGS}
    seen = set()

    for row in fetch_rows():
        done = all(
            sum(len(grid[(r, t)]) for t in TOPICS) + len(extra[r]) >= per_rating
            for r in RATINGS
        )
        if done:
            break

        rating = row.get("rating")
        if rating not in RATINGS:
            continue

        current_total = sum(len(grid[(rating, t)]) for t in TOPICS) + len(extra[rating])
        if current_total >= per_rating:
            continue

        topic = get_topic(row.get("tags"))
        if not topic or not is_valid_problem(row):
            continue

        title = clean_latex(row.get("title"))
        if not title or title.lower() in seen:
            continue

        desc = clean_latex(row.get("description"))
        inp_desc = clean_latex(row.get("input_format"))
        out_desc = clean_latex(row.get("output_format"))
        if not desc or not inp_desc or not out_desc:
            continue

        sample_in, sample_out, tests = parse_tests(row)
        if not sample_in or not sample_out or not tests:
            continue

        ref_code, ref_lang = parse_solution(row)
        seen.add(title.lower())

        problem = {
            "title": title,
            "topic": topic,
            "rating": int(rating),
            "description": desc,
            "input_desc": inp_desc,
            "output_desc": out_desc,
            "sample_input": sample_in,
            "sample_output": sample_out,
            "test_cases": json.dumps(tests, ensure_ascii=False),
            "reference_code": ref_code,
            "reference_language": ref_lang,
        }

        if len(grid[(rating, topic)]) < per_topic:
            grid[(rating, topic)].append(problem)
        elif current_total < per_rating:
            extra[rating].append(problem)

    result = []
    for r in RATINGS:
        batch = []
        for t in TOPICS:
            batch.extend(grid[(r, t)])
        if len(batch) < per_rating:
            batch.extend(extra[r][: per_rating - len(batch)])
        result.extend(batch)

    return result


if __name__ == "__main__":
    data = get_clean_candidates()
    print("Total fetched:", len(data))
