import json
import re
import sys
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
    "dynamic programming": "Dynamic Programming",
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


class FetchAPIError(RuntimeError):
    pass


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

    sample_pairs = set()
    sample_in, sample_out = "", ""
    tests = []

    for ex in examples:
        i = str(ex.get("input") or "").strip()
        o = str(ex.get("output") or "").strip()
        if i and o and "..." not in i and "..." not in o:
            if not sample_in:
                sample_in, sample_out = i, o
            sample_pairs.add((i, o))
            if len(tests) < 8:
                tests.append({"in": i, "out": o, "is_sample": True})

    for tc in official:
        if len(tests) >= 8:
            break
        i = str(tc.get("input") or "").strip()
        o = str(tc.get("output") or "").strip()
        if not i or not o or "..." in i or "..." in o:
            continue
        if len(i) > 10000 or len(o) > 10000:
            continue
        if (i, o) in sample_pairs:
            continue
        tests.append({"in": i, "out": o, "is_sample": False})

    if not sample_in and tests:
        sample_in = tests[0]["in"]
        sample_out = tests[0]["out"]
        tests[0]["is_sample"] = True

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
    except Exception as exc:
        raise FetchAPIError(f"HuggingFace datasets stream failed: {exc}") from exc

    offset = 0
    retries = 0
    while offset < max_rows:
        try:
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
        except requests.RequestException as exc:
            raise FetchAPIError(f"HuggingFace API network error at offset {offset}: {exc}") from exc

        if res.status_code == 429:
            retries += 1
            if retries > 4:
                raise FetchAPIError("HuggingFace API rate limit exceeded (HTTP 429).")
            time.sleep(2 * retries)
            continue

        if res.status_code >= 400:
            raise FetchAPIError(f"HuggingFace API error HTTP {res.status_code}: {res.text[:200]}")

        retries = 0
        try:
            payload = res.json()
        except ValueError as exc:
            raise FetchAPIError("HuggingFace API returned invalid JSON.") from exc

        rows = payload.get("rows") or []
        if not rows:
            break

        for r in rows:
            yield r.get("row", r)
        offset += len(rows)


def get_clean_candidates(limit=1080, max_scan=25000):
    total_cells = len(RATINGS) * len(TOPICS)
    per_cell = max(1, limit // total_cells)

    grid = {(r, t): [] for r in RATINGS for t in TOPICS}
    seen = set()

    for row in fetch_rows(max_rows=max_scan):
        if all(len(cell) >= per_cell for cell in grid.values()):
            break

        rating = row.get("rating")
        if rating not in RATINGS:
            continue

        topic = get_topic(row.get("tags"))
        if not topic:
            continue

        if len(grid[(rating, topic)]) >= per_cell:
            continue

        if not is_valid_problem(row):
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
            "time_limit": float(row.get("time_limit") or 2.0),
            "memory_limit": int(row.get("memory_limit") or 256),
            "reference_code": ref_code,
            "reference_language": ref_lang,
        }
        grid[(rating, topic)].append(problem)

    result = []
    for r in RATINGS:
        for t in TOPICS:
            result.extend(grid[(r, t)])

    return result


def build_coverage_report(items):
    counts = {(r, t): 0 for r in RATINGS for t in TOPICS}
    for item in items:
        r = item["rating"] if isinstance(item, dict) else item[2]
        t = item["topic"] if isinstance(item, dict) else item[1]
        if (r, t) in counts:
            counts[(r, t)] += 1
    empty_cells = [(r, t) for (r, t), c in counts.items() if c == 0]
    return {
        "counts": counts,
        "total_cells": len(counts),
        "covered_cells": len(counts) - len(empty_cells),
        "empty_cells": empty_cells,
    }


def print_coverage_report(items):
    report = build_coverage_report(items)
    counts = report["counts"]

    header = f"{'Topic':<20} | " + " | ".join(f"{r:>4}" for r in RATINGS) + " | Total"
    print(header)
    print("-" * len(header))
    for t in TOPICS:
        row_vals = [counts[(r, t)] for r in RATINGS]
        print(f"{t:<20} | " + " | ".join(f"{v:>4}" for v in row_vals) + f" | {sum(row_vals):>5}")
    print("-" * len(header))
    print(f"Covered cells: {report['covered_cells']}/{report['total_cells']} | Empty: {len(report['empty_cells'])}")
    return report


if __name__ == "__main__":
    try:
        candidates = get_clean_candidates(limit=144)
        print(f"Total fetched: {len(candidates)}")
        if "--report" in sys.argv:
            print_coverage_report(candidates)
    except FetchAPIError as err:
        print(f"Fetch error: {err}", file=sys.stderr)
        sys.exit(1)
