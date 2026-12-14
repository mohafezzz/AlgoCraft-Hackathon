import json
import os
import sys
from database import generate_starter_code, get_db, init_db
from fetch_raw_problems import (
    FetchAPIError,
    RATINGS,
    TOPICS,
    get_clean_candidates,
    print_coverage_report,
)

problems_data = [
    # Rating 800
    (
        "Watermelon", "Math", 800,
        "Given an integer W representing the weight of a watermelon, print YES if it can be divided into two parts each with an even positive weight, otherwise print NO.",
        "Single integer W (1 <= W <= 100)", "YES or NO",
        "8", "YES",
        json.dumps([
            {"in": "8", "out": "YES", "is_sample": True},
            {"in": "2", "out": "NO", "is_sample": False},
            {"in": "1", "out": "NO", "is_sample": False},
            {"in": "100", "out": "YES", "is_sample": False},
            {"in": "7", "out": "NO", "is_sample": False},
        ])
    ),
    (
        "Way Too Long Words", "Strings", 800,
        "If a word has strictly more than 10 characters, replace it with: first letter, count of middle letters, and last letter. Otherwise print it unchanged.",
        "A single string S of lowercase Latin letters", "Abbreviated or original string",
        "localization", "l10n",
        json.dumps([
            {"in": "localization", "out": "l10n", "is_sample": True},
            {"in": "word", "out": "word", "is_sample": False},
            {"in": "internationalization", "out": "i18n", "is_sample": False},
            {"in": "abcdefghij", "out": "abcdefghij", "is_sample": False},
            {"in": "abcdefghijk", "out": "a9k", "is_sample": False},
        ])
    ),
    (
        "Team", "Greedy", 800,
        "Three friends decide to implement a problem if at least two of them are sure about the solution. Given N problems and their confidence (1 or 0), find how many problems they will implement.",
        "First line N, followed by N lines each with 3 integers (0 or 1)", "Single integer representing solved problems",
        "3\n1 1 0\n1 1 1\n1 0 0", "2",
        json.dumps([
            {"in": "3\n1 1 0\n1 1 1\n1 0 0", "out": "2", "is_sample": True},
            {"in": "2\n1 0 0\n0 1 0", "out": "0", "is_sample": False},
            {"in": "1\n0 0 0", "out": "0", "is_sample": False},
            {"in": "1\n1 1 1", "out": "1", "is_sample": False},
            {"in": "4\n0 1 1\n1 0 1\n1 1 0\n0 0 1", "out": "3", "is_sample": False},
        ])
    ),
    (
        "Bit++", "Arrays", 800,
        "A variable X starts at 0. Given N statements (++X, X++, --X, X--), find the final value of X.",
        "Integer N followed by N statement strings", "Final integer value of X",
        "2\nX++\n--X", "0",
        json.dumps([
            {"in": "2\nX++\n--X", "out": "0", "is_sample": True},
            {"in": "1\n++X", "out": "1", "is_sample": False},
            {"in": "1\nX--", "out": "-1", "is_sample": False},
            {"in": "3\n++X\n++X\n++X", "out": "3", "is_sample": False},
            {"in": "4\n--X\nX--\n++X\n--X", "out": "-2", "is_sample": False},
        ])
    ),
    (
        "Domino Piling", "Math", 800,
        "Given a rectangular board of M x N squares, find the maximum number of 2x1 dominoes that can be placed without overlapping.",
        "Two integers M and N", "Maximum number of dominoes",
        "2 4", "4",
        json.dumps([
            {"in": "2 4", "out": "4", "is_sample": True},
            {"in": "3 3", "out": "4", "is_sample": False},
            {"in": "1 1", "out": "0", "is_sample": False},
            {"in": "1 5", "out": "2", "is_sample": False},
            {"in": "16 16", "out": "128", "is_sample": False},
        ])
    ),

    # Rating 900
    (
        "Football", "Strings", 900,
        "Given a string of 0s and 1s representing players of two teams, print YES if there are at least 7 consecutive players of the same team, otherwise NO.",
        "Non-empty string of 0 and 1", "YES or NO",
        "00100110111111101", "YES",
        json.dumps([
            {"in": "00100110111111101", "out": "YES", "is_sample": True},
            {"in": "10000001", "out": "NO", "is_sample": False},
            {"in": "1111111", "out": "YES", "is_sample": False},
            {"in": "0", "out": "NO", "is_sample": False},
            {"in": "10101010101010", "out": "NO", "is_sample": False},
        ])
    ),
    (
        "Twins", "Greedy", 900,
        "Given N coins with values, find the minimum number of coins you need to take so that the sum of your coins is strictly greater than the sum of the remaining coins.",
        "Integer N followed by N coin values", "Minimum number of coins",
        "2\n3 3", "2",
        json.dumps([
            {"in": "2\n3 3", "out": "2", "is_sample": True},
            {"in": "3\n2 1 2", "out": "2", "is_sample": False},
            {"in": "1\n5", "out": "1", "is_sample": False},
            {"in": "4\n1 1 1 10", "out": "1", "is_sample": False},
            {"in": "5\n2 2 2 2 2", "out": "3", "is_sample": False},
        ])
    ),
    (
        "Even Odds", "Math", 900,
        "All odd integers from 1 to N are listed first in ascending order, followed by all even integers from 1 to N. Find the number at position K.",
        "Two integers N and K", "The integer at position K",
        "10 3", "5",
        json.dumps([
            {"in": "10 3", "out": "5", "is_sample": True},
            {"in": "7 7", "out": "6", "is_sample": False},
            {"in": "1 1", "out": "1", "is_sample": False},
            {"in": "10 5", "out": "9", "is_sample": False},
            {"in": "10 6", "out": "2", "is_sample": False},
        ])
    ),
    (
        "Gravity Flip", "Arrays", 900,
        "Given N columns of toy cubes, gravity switches to pull cubes to the right. Print the resulting heights of the columns in ascending order.",
        "Integer N followed by N column heights", "N space-separated integers",
        "4\n3 2 1 2", "1 2 2 3",
        json.dumps([
            {"in": "4\n3 2 1 2", "out": "1 2 2 3", "is_sample": True},
            {"in": "3\n2 3 8", "out": "2 3 8", "is_sample": False},
            {"in": "1\n5", "out": "5", "is_sample": False},
            {"in": "5\n5 4 3 2 1", "out": "1 2 3 4 5", "is_sample": False},
            {"in": "4\n1 1 1 1", "out": "1 1 1 1", "is_sample": False},
        ])
    ),
    (
        "Dubstep", "Strings", 900,
        "A song was remixed by inserting any number of 'WUB' substrings before, between, and after the original words. Restore the original words separated by a single space.",
        "Single uppercase string without spaces", "Original song words",
        "WUBWEWUBAREWUBWUBTHEWUBCHAMPIONS", "WE ARE THE CHAMPIONS",
        json.dumps([
            {"in": "WUBWEWUBAREWUBWUBTHEWUBCHAMPIONS", "out": "WE ARE THE CHAMPIONS", "is_sample": True},
            {"in": "WUBABCWUB", "out": "ABC", "is_sample": False},
            {"in": "HELLO", "out": "HELLO", "is_sample": False},
            {"in": "WUBWUBA", "out": "A", "is_sample": False},
            {"in": "AWUBWUBB", "out": "A B", "is_sample": False},
        ])
    ),

    # Rating 1000
    (
        "String Task", "Strings", 1000,
        "Delete all vowels (A, O, Y, E, U, I), insert a '.' before each consonant, and convert all uppercase consonants to lowercase.",
        "Single string of Latin letters", "Processed string",
        "tour", ".t.r",
        json.dumps([
            {"in": "tour", "out": ".t.r", "is_sample": True},
            {"in": "Codeforces", "out": ".c.d.f.r.c.s", "is_sample": False},
            {"in": "aBAcAba", "out": ".b.c.b", "is_sample": False},
            {"in": "BCD", "out": ".b.c.d", "is_sample": False},
            {"in": "yY", "out": "", "is_sample": False},
        ])
    ),
    (
        "Theatre Square", "Math", 1000,
        "Find the minimum number of A x A flagstones needed to cover a rectangular N x M square. Flagstones cannot be broken and must align with the sides.",
        "Three integers N, M, A", "Minimum number of flagstones",
        "6 6 4", "4",
        json.dumps([
            {"in": "6 6 4", "out": "4", "is_sample": True},
            {"in": "1 1 1", "out": "1", "is_sample": False},
            {"in": "2 2 4", "out": "1", "is_sample": False},
            {"in": "1000000000 1000000000 1", "out": "1000000000000000000", "is_sample": False},
            {"in": "7 5 3", "out": "6", "is_sample": False},
        ])
    ),
    (
        "Young Physicist", "Arrays", 1000,
        "Given N force vectors (x, y, z) acting on a body, print YES if the body is in equilibrium (sum of all vectors is 0), otherwise NO.",
        "Integer N followed by N lines of 3 integers", "YES or NO",
        "3\n4 1 7\n-2 4 -1\n1 -5 -3", "NO",
        json.dumps([
            {"in": "3\n4 1 7\n-2 4 -1\n1 -5 -3", "out": "NO", "is_sample": True},
            {"in": "3\n3 -1 7\n-5 2 -4\n2 -1 -3", "out": "YES", "is_sample": False},
            {"in": "1\n0 0 0", "out": "YES", "is_sample": False},
            {"in": "1\n1 -1 0", "out": "NO", "is_sample": False},
            {"in": "2\n5 -3 2\n-5 3 -2", "out": "YES", "is_sample": False},
        ])
    ),
    (
        "Chat Room", "Greedy", 1000,
        "Given a typed word S, determine if it is possible to delete some letters to form the word 'hello'. Print YES or NO.",
        "Single lowercase string S", "YES or NO",
        "ahhellllloou", "YES",
        json.dumps([
            {"in": "ahhellllloou", "out": "YES", "is_sample": True},
            {"in": "hlelo", "out": "NO", "is_sample": False},
            {"in": "hello", "out": "YES", "is_sample": False},
            {"in": "hell", "out": "NO", "is_sample": False},
            {"in": "hhhheeeellllllloooo", "out": "YES", "is_sample": False},
        ])
    ),
    (
        "Expression", "Math", 1000,
        "Given three integers a, b, c, place '+' and '*' signs and parentheses between them (without changing order) to get the maximum possible value.",
        "Three integers a, b, c on separate lines", "Maximum result",
        "1\n2\n3", "9",
        json.dumps([
            {"in": "1\n2\n3", "out": "9", "is_sample": True},
            {"in": "2\n10\n3", "out": "60", "is_sample": False},
            {"in": "1\n1\n1", "out": "3", "is_sample": False},
            {"in": "2\n1\n2", "out": "6", "is_sample": False},
            {"in": "3\n3\n3", "out": "27", "is_sample": False},
        ])
    ),

    # Rating 1100
    (
        "Taxi", "Greedy", 1100,
        "N groups of schoolchildren (1 to 4 students each) need taxis. Each taxi holds at most 4 passengers. Groups can share a taxi, but no group can be split. Find the minimum taxis needed.",
        "Integer N followed by N group sizes", "Minimum number of taxis",
        "5\n1 2 4 3 3", "4",
        json.dumps([
            {"in": "5\n1 2 4 3 3", "out": "4", "is_sample": True},
            {"in": "8\n2 3 4 4 2 1 3 1", "out": "5", "is_sample": False},
            {"in": "1\n4", "out": "1", "is_sample": False},
            {"in": "4\n1 1 1 1", "out": "1", "is_sample": False},
            {"in": "3\n3 3 2", "out": "3", "is_sample": False},
        ])
    ),
    (
        "Interesting Drink", "Arrays", 1100,
        "There are N shops selling a drink at various prices. Given Q days and the coins available each day, find how many shops you can afford to buy from on each day.",
        "N, N prices, Q, followed by Q coin amounts", "Q lines with count of affordable shops",
        "5\n3 10 8 6 11\n4\n1\n10\n3\n11", "0\n4\n1\n5",
        json.dumps([
            {"in": "5\n3 10 8 6 11\n4\n1\n10\n3\n11", "out": "0\n4\n1\n5", "is_sample": True},
            {"in": "1\n5\n2\n4\n5", "out": "0\n1", "is_sample": False},
            {"in": "3\n2 2 2\n2\n1\n2", "out": "0\n3", "is_sample": False},
            {"in": "4\n10 20 30 40\n3\n5\n25\n100", "out": "0\n2\n4", "is_sample": False},
            {"in": "2\n7 3\n1\n7", "out": "2", "is_sample": False},
        ])
    ),
    (
        "Laptops", "Arrays", 1100,
        "Given N laptops with price and quality, print 'Happy Alex' if there exist two laptops where one is strictly cheaper AND has strictly higher quality than the other, else 'Poor Alex'.",
        "Integer N followed by N pairs of (price, quality)", "Happy Alex or Poor Alex",
        "2\n1 2\n2 1", "Happy Alex",
        json.dumps([
            {"in": "2\n1 2\n2 1", "out": "Happy Alex", "is_sample": True},
            {"in": "2\n1 1\n2 2", "out": "Poor Alex", "is_sample": False},
            {"in": "1\n1 1", "out": "Poor Alex", "is_sample": False},
            {"in": "3\n1 1\n2 3\n3 2", "out": "Happy Alex", "is_sample": False},
            {"in": "3\n3 3\n1 1\n2 2", "out": "Poor Alex", "is_sample": False},
        ])
    ),
    (
        "Fence", "Arrays", 1100,
        "Given a fence of N planks with heights, find the 1-based starting index of K consecutive planks with the minimum total height.",
        "Integers N and K, followed by N heights", "1-based starting index",
        "7 3\n1 2 6 1 1 7 1", "3",
        json.dumps([
            {"in": "7 3\n1 2 6 1 1 7 1", "out": "3", "is_sample": True},
            {"in": "1 1\n5", "out": "1", "is_sample": False},
            {"in": "4 4\n4 3 2 1", "out": "1", "is_sample": False},
            {"in": "5 2\n5 4 3 2 1", "out": "4", "is_sample": False},
            {"in": "5 1\n9 2 8 1 7", "out": "4", "is_sample": False},
        ])
    ),
    (
        "Fancy Fence", "Math", 1100,
        "Given an interior angle A in degrees, print YES if a regular polygon can have interior angles equal to A, otherwise print NO.",
        "Integer T followed by T angles A", "YES or NO for each test case",
        "3\n30\n60\n90", "NO\nYES\nYES",
        json.dumps([
            {"in": "3\n30\n60\n90", "out": "NO\nYES\nYES", "is_sample": True},
            {"in": "2\n120\n179", "out": "YES\nYES", "is_sample": False},
            {"in": "2\n1\n178", "out": "NO\nYES", "is_sample": False},
            {"in": "1\n108", "out": "YES", "is_sample": False},
            {"in": "1\n100", "out": "NO", "is_sample": False},
        ])
    ),

    # Rating 1200
    (
        "Vanya and Lanterns", "Binary Search", 1200,
        "Vanya walks along a straight street of length L lit by N lanterns. Find the minimum light radius D needed to illuminate the whole street.",
        "Integers N and L, followed by N lantern positions", "Minimum radius D",
        "7 15\n15 5 3 7 9 14 0", "2.5",
        json.dumps([
            {"in": "7 15\n15 5 3 7 9 14 0", "out": "2.5", "is_sample": True},
            {"in": "2 5\n2 5", "out": "2.0", "is_sample": False},
            {"in": "1 10\n3", "out": "7.0", "is_sample": False},
            {"in": "3 10\n0 10 5", "out": "2.5", "is_sample": False},
            {"in": "2 10\n0 10", "out": "5.0", "is_sample": False},
        ])
    ),
    (
        "Worms", "Binary Search", 1200,
        "There are N piles of worms labeled sequentially starting from 1. Given M juicy worm labels, find which pile each worm belongs to.",
        "Integer N, N pile sizes, integer M, and M worm labels", "M lines with the 1-based pile index",
        "5\n2 7 3 4 9\n3\n1 25 11", "1\n5\n3",
        json.dumps([
            {"in": "5\n2 7 3 4 9\n3\n1 25 11", "out": "1\n5\n3", "is_sample": True},
            {"in": "1\n5\n2\n1\n5", "out": "1\n1", "is_sample": False},
            {"in": "3\n1 1 1\n3\n1 2 3", "out": "1\n2\n3", "is_sample": False},
            {"in": "2\n10 10\n2\n10\n11", "out": "1\n2", "is_sample": False},
            {"in": "4\n3 4 2 6\n2\n7\n15", "out": "2\n4", "is_sample": False},
        ])
    ),
    (
        "Books", "Two Pointers", 1200,
        "Valera has T free minutes and N books, where the i-th book takes A_i minutes to read. Find the maximum number of consecutive books he can read.",
        "Integers N and T, followed by N reading times", "Maximum number of books",
        "4 5\n3 1 2 1", "3",
        json.dumps([
            {"in": "4 5\n3 1 2 1", "out": "3", "is_sample": True},
            {"in": "3 3\n2 2 3", "out": "1", "is_sample": False},
            {"in": "1 5\n6", "out": "0", "is_sample": False},
            {"in": "4 10\n2 2 2 2", "out": "4", "is_sample": False},
            {"in": "5 4\n4 1 1 1 1", "out": "4", "is_sample": False},
        ])
    ),
    (
        "Sereja and Dima", "Two Pointers", 1200,
        "Sereja and Dima play a game taking turns picking either the leftmost or rightmost card from a row of N cards. Both play greedily picking the larger available card. Print their final scores.",
        "Integer N followed by N distinct card values", "Two integers: Sereja's score and Dima's score",
        "4\n4 1 2 10", "12 5",
        json.dumps([
            {"in": "4\n4 1 2 10", "out": "12 5", "is_sample": True},
            {"in": "7\n1 2 3 4 5 6 7", "out": "16 12", "is_sample": False},
            {"in": "1\n9", "out": "9 0", "is_sample": False},
            {"in": "2\n3 8", "out": "8 3", "is_sample": False},
            {"in": "3\n10 20 5", "out": "15 20", "is_sample": False},
        ])
    )
]


def is_clean_for_db(item):
    desc = item.get("description", "")
    inp = item.get("input_desc", "")
    out = item.get("output_desc", "")
    s_in = item.get("sample_input", "")
    s_out = item.get("sample_output", "")

    if not (30 <= len(desc) <= 1200):
        return False
    if len(inp) > 500 or len(out) > 500:
        return False
    if not s_in or not s_out or len(s_in) > 300 or len(s_out) > 300:
        return False

    bad_tokens = ["\\", "$$", "<html", "<div", "<table"]
    combined = f"{desc} {inp} {out}".lower()
    if any(tok in combined for tok in bad_tokens):
        return False

    try:
        raw_tc = item.get("test_cases", "[]")
        tests = raw_tc if isinstance(raw_tc, list) else json.loads(raw_tc)
        if not tests:
            return False
        for tc in tests:
            if len(tc.get("in", "")) > 2000 or len(tc.get("out", "")) > 2000:
                return False
    except Exception:
        return False

    return True


def load_curated_json():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    json_path = os.path.join(base_dir, "problems_data", "curated_problems.json")
    if not os.path.exists(json_path):
        return []
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, list) else []


def filter_verified_problems(candidates, limit=144, existing_titles=None):
    seen = {t.lower() for t in (existing_titles or set())}
    by_cell = {(r, t): [] for r in RATINGS for t in TOPICS}

    for item in candidates:
        title = item.get("title", "").strip()
        rating = item.get("rating")
        topic = item.get("topic")
        if not title or title.lower() in seen or (rating, topic) not in by_cell:
            continue
        if not is_clean_for_db(item):
            continue
        seen.add(title.lower())
        by_cell[(rating, topic)].append(item)

    selected = []
    idx = 0
    while len(selected) < limit:
        added_in_round = False
        for r in RATINGS:
            for t in TOPICS:
                if idx < len(by_cell[(r, t)]):
                    selected.append(by_cell[(r, t)][idx])
                    added_in_round = True
                    if len(selected) == limit:
                        break
            if len(selected) == limit:
                break
        if not added_in_round:
            break
        idx += 1

    return selected


def _insert_problem(cur, item_dict):
    tc_raw = item_dict["test_cases"]
    tc_json = tc_raw if isinstance(tc_raw, str) else json.dumps(tc_raw, ensure_ascii=False)
    starter = item_dict.get("starter_code") or generate_starter_code(item_dict)
    cur.execute("""
        INSERT INTO problems (
            title, topic, rating, description,
            input_desc, output_desc, sample_input, sample_output,
            test_cases, time_limit, memory_limit, starter_code
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        item_dict["title"],
        item_dict["topic"],
        int(item_dict["rating"]),
        item_dict["description"],
        item_dict["input_desc"],
        item_dict["output_desc"],
        item_dict["sample_input"],
        item_dict["sample_output"],
        tc_json,
        float(item_dict.get("time_limit") or 2.0),
        int(item_dict.get("memory_limit") or 256),
        starter,
    ))


def seed(extra_limit=144, show_report=False):
    init_db()
    conn = get_db()
    cur = conn.cursor()

    existing = {row[0] for row in cur.execute("SELECT title FROM problems").fetchall()}
    added = 0

    for item in problems_data:
        if item[0] not in existing:
            item_dict = {
                "title": item[0],
                "topic": item[1],
                "rating": item[2],
                "description": item[3],
                "input_desc": item[4],
                "output_desc": item[5],
                "sample_input": item[6],
                "sample_output": item[7],
                "test_cases": item[8],
            }
            _insert_problem(cur, item_dict)
            existing.add(item[0])
            added += 1

    for item in load_curated_json():
        title = item.get("title", "").strip()
        if title and title not in existing and is_clean_for_db(item):
            _insert_problem(cur, item)
            existing.add(title)
            added += 1

    if extra_limit > 0:
        try:
            raw_candidates = get_clean_candidates(limit=max(144, extra_limit * 2))
            verified = filter_verified_problems(raw_candidates, limit=extra_limit, existing_titles=existing)
            for p in verified:
                _insert_problem(cur, p)
                existing.add(p["title"])
                added += 1
        except FetchAPIError as e:
            print(f"Remote fetch skipped ({e})")
        except Exception as e:
            print(f"Remote fetch skipped: {e}")

    conn.commit()
    all_rows = [dict(r) for r in cur.execute("SELECT title, topic, rating FROM problems").fetchall()]
    conn.close()

    print(f"Seeded {added} new problems (total: {len(all_rows)}).")
    if show_report:
        print_coverage_report(all_rows)
    return all_rows


if __name__ == "__main__":
    seed(
        extra_limit=0 if "--offline" in sys.argv else 144,
        show_report="--report" in sys.argv or True
    )
