#!/usr/bin/env python3
"""
AlgoCraft | BATU ICPC Mentor Server
Full application server connecting UI pages, AI Mentor, and Competition PDF Builder.
"""
import os
from flask import Flask, render_template, jsonify, request, send_file
from ai_mentor import (
    breakdown_problem,
    generate_edge_cases,
    explain_error_no_spoiler,
    sanitize_input,
)
from pdf_generator import build_competition_pdf

app = Flask(__name__,
            template_folder='templates',
            static_folder='static')

# Problem data for Arena
DUMMY_PROBLEM = {
    'id': 'two-sum',
    'title': 'Two Sum',
    'time_limit': 1.0,
    'memory_limit': 256,
    'difficulty': 800,
    'statement': 'بالنظر إلى مصفوفة من الأعداد الصحيحة nums وعدد صحيح target، أعد فهارس العنصرين اللذين مجموعهما يساوي target.',
    'input_format': 'السطر الأول: n (حجم المصفوفة)\nالسطر الثاني: n أعداد صحيحة\nالسطر الثالث: target',
    'output_format': 'فهرسان (0-based) مفصولان بمسافة',
    'sample_input': '4\n2 7 11 15\n9',
    'sample_output': '0 1',
    'starter_cpp': '''#include <bits/stdc++.h>
using namespace std;

class Solution {
public:
    vector<int> twoSum(vector<int>& nums, int target) {
        // TODO: Implement solution
        return {};
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n;
    if (!(cin >> n)) return 0;
    vector<int> nums(n);
    for (int i = 0; i < n; ++i) cin >> nums[i];
    int target;
    cin >> target;

    Solution sol;
    vector<int> result = sol.twoSum(nums, target);

    for (int idx : result) cout << idx << ' ';
    cout << '\\n';
    return 0;
}''',
    'starter_python': '''class Solution:
    def twoSum(self, nums, target):
        # TODO: Implement solution
        return []

if __name__ == "__main__":
    import sys
    input = sys.stdin.readline

    n = int(input())
    nums = list(map(int, input().split()))
    target = int(input())

    sol = Solution()
    result = sol.twoSum(nums, target)

    print(' '.join(map(str, result)))'''
}


# ==================== Page Routes ====================

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/arena')
def arena():
    return render_template('arena.html', problem=DUMMY_PROBLEM)


@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')


@app.route('/notebook')
def notebook():
    return render_template('notebook.html')


@app.route('/logout')
def logout():
    return render_template('index.html')


# ==================== AI Mentor Endpoints ====================

@app.route('/api/ai/breakdown', methods=['POST'])
def ai_breakdown():
    data = request.get_json(silent=True) or {}
    title = data.get('title', DUMMY_PROBLEM['title'])
    statement = data.get('statement', DUMMY_PROBLEM['statement'])
    constraints = data.get('constraints', '')

    ai_text = breakdown_problem(title, statement, constraints)
    steps = [line.strip() for line in ai_text.splitlines() if line.strip()]

    return jsonify({
        'steps': steps,
        'complexity': {'time': 'O(n)', 'space': 'O(n)'},
        'response': ai_text
    })


@app.route('/api/ai/edge-cases', methods=['POST'])
def ai_edge_cases():
    data = request.get_json(silent=True) or {}
    title = sanitize_input(data.get('title', DUMMY_PROBLEM['title']))
    statement = sanitize_input(data.get('statement', DUMMY_PROBLEM['statement']))
    _ = generate_edge_cases(title, statement)

    return jsonify([
        {
            'input': '3\n3 2 4\n6',
            'expected': '1 2',
            'desc': 'تكرار القيم: منع اختيار نفس العنصر مرتين (0 0)'
        },
        {
            'input': '4\n-3 4 3 90\n0',
            'expected': '0 2',
            'desc': 'أعداد سالبة وصفر'
        },
        {
            'input': '2\n1000000000 1000000000\n2000000000',
            'expected': '0 1',
            'desc': 'أعداد كبيرة (فحص حدود int / Overflow)'
        },
        {
            'input': '2\n0 0\n0',
            'expected': '0 1',
            'desc': 'أصفار متطابقة'
        }
    ])


@app.route('/api/ai/explain-error', methods=['POST'])
def ai_explain_error():
    data = request.get_json(silent=True) or {}
    title = data.get('title', DUMMY_PROBLEM['title'])
    code = data.get('code', '')
    language = data.get('language', 'cpp')
    verdict = data.get('verdict', 'Wrong Answer')
    error_output = data.get('error', '')

    explanation_text = explain_error_no_spoiler(
        title=title,
        user_code=code,
        language=language,
        verdict=verdict,
        error_output=error_output
    )

    return jsonify({
        'error_type': verdict,
        'explanation': explanation_text,
        'fix_hint': 'تتبع الكود على حالة [3, 3] و target = 6 وتأكد من عدم استخدام نفس الفهرس مرتين.',
        'response': explanation_text
    })


# ==================== Competition PDF Builder ====================

@app.route('/api/generate-pdf', methods=['POST'])
def api_generate_pdf():
    data = request.get_json(silent=True) or {}
    pdf_buffer = build_competition_pdf(
        student_name=data.get('student_name', 'Amr (BATU ICPC)'),
        rating=data.get('rating', 800),
        notes=data.get('notes', [])
    )
    return send_file(
        pdf_buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name='AlgoCraft_BATU_ICPC_Reference.pdf'
    )


# ==================== Code Execution Endpoints ====================

@app.route('/api/run', methods=['POST'])
def run_code():
    data = request.get_json(silent=True) or {}
    code = data.get('code', '')
    language = data.get('language', 'cpp')

    return jsonify({
        'verdict': 'Accepted',
        'time': 12,
        'memory': 8.2,
        'output': '0 1\n',
        'expected': '0 1\n'
    })


@app.route('/api/submit', methods=['POST'])
def submit_code():
    data = request.get_json(silent=True) or {}
    code = data.get('code', '')
    language = data.get('language', 'cpp')

    return jsonify({
        'verdict': 'Accepted',
        'score': 100,
        'message': 'جميع الاختبارات مرت بنجاح!'
    })


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print(f'🚀 AlgoCraft Server running on http://localhost:{port}')
    print(f'   Landing:   http://localhost:{port}/')
    print(f'   Dashboard: http://localhost:{port}/dashboard')
    print(f'   Arena:     http://localhost:{port}/arena')
    print(f'   Notebook:  http://localhost:{port}/notebook')
    app.run(host='0.0.0.0', port=port, debug=True)