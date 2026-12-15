import os
import json
import re
import google.generativeai as genai
from dotenv import load_dotenv
from PIL import Image

load_dotenv()

class AIMentor:
    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        if api_key:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel("gemini-2.5-flash")
        else:
            self.model = None

    def _clean_json(self, text):
        text = text.strip()
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
        return json.loads(text)

    def analyze_and_solve(self, text_prompt="", image_path=None, language="Arabic"):
        if not self.model:
            return self._fallback_solution("API Key missing. Please set GEMINI_API_KEY in .env")

        prompt = f"""
        You are AlgoCraft AI Mentor, an expert Competitive Programming coach for BATU students.
        Explain and solve the problem clearly in {language} (keep technical terms and code in English).
        
        User Problem / Question:
        {text_prompt}
        
        Return ONLY valid JSON with this exact structure:
        {{
            "title": "Short Problem Title",
            "topic": "Main Algorithm/Data Structure Topic (e.g., Arrays, DP, Graphs, Strings, Math)",
            "difficulty": "Easy or Medium or Hard",
            "understanding": "Clear breakdown of the problem statement and constraints",
            "hints": ["Step-by-step hint 1", "Step-by-step hint 2"],
            "approach": "Optimal algorithm explanation",
            "complexity": {{
                "time": "O(...)",
                "space": "O(...)"
            }},
            "python_code": "Clean, commented Python 3 solution",
            "cpp_code": "Clean, commented C++17 solution"
        }}
        """

        try:
            content = [prompt]
            if image_path and os.path.exists(image_path):
                img = Image.open(image_path)
                content.append(img)

            response = self.model.generate_content(content)
            return self._clean_json(response.text)
        except Exception as e:
            return self._fallback_solution(str(e))

    def generate_problem(self, topic="Arrays", difficulty="Easy", weakness="General", language="English"):
        if not self.model:
            return self._fallback_problem(topic, difficulty)

        prompt = f"""
        Create a unique competitive programming problem tailored for a university student.
        Topic: {topic}
        Difficulty: {difficulty}
        Student Weakness to target: {weakness}
        Language for description: {language}

        Return ONLY valid JSON with this exact schema:
        {{
            "title": "Problem Title",
            "topic": "{topic}",
            "difficulty": "{difficulty}",
            "description": "<p>Clear problem statement with input/output format and constraints.</p>",
            "examples": [
                {{"input": "5\\n1 2 3 4 5", "output": "15", "explanation": "Sum of elements"}}
            ],
            "starter_code": "# Write your Python solution here\\nimport sys\\n\\ndef solve():\\n    pass\\n\\nif __name__ == '__main__':\\n    solve()\\n",
            "test_cases": [
                {{"input": "5\\n1 2 3 4 5", "output": "15"}},
                {{"input": "3\\n10 20 30", "output": "60"}},
                {{"input": "1\\n7", "output": "7"}}
            ],
            "hints": ["Think about iterating once over the input.", "Check edge cases like n=1."]
        }}
        """

        try:
            response = self.model.generate_content(prompt)
            data = self._clean_json(response.text)
            if "test_cases" not in data or not data["test_cases"]:
                data["test_cases"] = self._fallback_problem(topic, difficulty)["test_cases"]
            return data
        except Exception:
            return self._fallback_problem(topic, difficulty)

    def review_code(self, code, language="python", problem_context=""):
        if not self.model:
            return {"feedback": "API Key missing.", "optimizations": [], "rating": 5}

        prompt = f"""
        Review this {language} competitive programming solution.
        Problem Context: {problem_context}
        Code:
        {code}

        Return ONLY valid JSON:
        {{
            "feedback": "Constructive review of logic, edge cases, and readability",
            "time_complexity": "O(...)",
            "space_complexity": "O(...)",
            "optimizations": ["Suggestion 1", "Suggestion 2"],
            "rating": 8
        }}
        """
        try:
            response = self.model.generate_content(prompt)
            return self._clean_json(response.text)
        except Exception as e:
            return {"feedback": f"Could not complete review: {str(e)}", "optimizations": [], "rating": 0}

    def _fallback_solution(self, err=""):
        return {
            "title": "Sample Problem Analysis",
            "topic": "Arrays",
            "difficulty": "Easy",
            "understanding": f"Fallback mode active ({err}). Check your GEMINI_API_KEY.",
            "hints": ["Read input carefully", "Use optimal data structures"],
            "approach": "Iterate through elements and compute the answer in linear time.",
            "complexity": {"time": "O(N)", "space": "O(1)"},
            "python_code": "n = int(input())\narr = list(map(int, input().split()))\nprint(sum(arr))",
            "cpp_code": "#include <iostream>\nusing namespace std;\nint main() {\n    int n, x, s = 0;\n    cin >> n;\n    while(n--) { cin >> x; s += x; }\n    cout << s;\n    return 0;\n}"
        }

    def _fallback_problem(self, topic, difficulty):
        return {
            "title": f"Array Sum Challenge ({topic})",
            "topic": topic,
            "difficulty": difficulty,
            "description": "<p>Given an integer <b>N</b> followed by <b>N</b> space-separated integers, output their total sum.</p><p><b>Constraints:</b> 1 &le; N &le; 10<sup>5</sup></p>",
            "examples": [{"input": "4\n2 4 6 8", "output": "20", "explanation": "2 + 4 + 6 + 8 = 20"}],
            "starter_code": "n = int(input())\narr = list(map(int, input().split()))\n# Print the sum below\n",
            "test_cases": [
                {"input": "4\n2 4 6 8", "output": "20"},
                {"input": "3\n1 1 1", "output": "3"},
                {"input": "1\n42", "output": "42"}
            ],
            "hints": ["Use Python's built-in sum() function or a simple loop."]
        }
