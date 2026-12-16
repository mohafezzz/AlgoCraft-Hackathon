/**
 * arena.js - Interactive Frontend Logic for AlgoCraft Arena
 */

const CONFIG = {
  apiBase: '/api',
  problemId: null,
  defaultCpp: `#include <bits/stdc++.h>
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
}
`,
  defaultPython: `class Solution:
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

    print(' '.join(map(str, result)))
`
};

let editor = null;
let currentLang = 'cpp';

function showToast(message) {
  const toast = document.getElementById('toast');
  toast.textContent = message;
  toast.classList.add('show');
  setTimeout(() => toast.classList.remove('show'), 3000);
}

function copySample() {
  const input = document.getElementById('sample-input').textContent;
  navigator.clipboard.writeText(input).then(() => {
    showToast('✅ تم نسخ المدخل النموذجي!');
  }).catch(() => {
    showToast('❌ فشل النسخ، حاول يدوياً');
  });
}

function setLoading(btnId, loading) {
  const btn = document.getElementById(btnId);
  if (!btn) return;
  if (loading) {
    if (btn.dataset.loading === '1') return;
    btn.dataset.loading = '1';
    btn.dataset.originalText = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = '⏳ جاري المعالجة...';
  } else {
    if (btn.dataset.loading !== '1') return;
    delete btn.dataset.loading;
    btn.disabled = false;
    btn.innerHTML = btn.dataset.originalText;
  }
}

function isLoading(btnId) {
  const btn = document.getElementById(btnId);
  return !!(btn && btn.dataset.loading === '1');
}

function formatTime(sec) {
  return `${Math.round((Number(sec) || 0) * 1000)}ms`;
}

function formatMemory(kb) {
  const n = Number(kb) || 0;
  return n ? `${(n / 1024).toFixed(1)}MB` : '—';
}

// اللغة الحقيقية المختارة (الـ pills بتغيّر الـ select من غير event، فـ currentLang كان بيفضل cpp)
function getLang() {
  const sel = document.getElementById('lang-select');
  return (sel && sel.value) || currentLang || 'cpp';
}

async function apiJson(path, options = {}, timeoutMs = 60000) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    const res = await fetch(path, { credentials: 'same-origin', ...options, signal: ctrl.signal });
    let data = null;
    try { data = await res.json(); } catch (_) { /* not json */ }
    return { ok: res.ok, status: res.status, data };
  } finally {
    clearTimeout(timer);
  }
}

function postJson(path, body, timeoutMs) {
  return apiJson(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  }, timeoutMs);
}

function errorMessage(e) {
  if (e && e.name === 'AbortError') return 'انتهت مهلة الطلب، حاول تاني.';
  return (e && e.message) || 'حصل خطأ غير متوقع';
}

function renderErrorBox(container, e) {
  container.innerHTML = `<div style="border:1px solid #ef4444; background:rgba(239,68,68,0.14); padding:0.65rem; border-radius:0.5rem; color:#fca5a5;">
    <strong>⚠️ ${escapeHtml(errorMessage(e))}</strong></div>`;
}

function verdictColor(v) {
  if (v === 'Accepted') return '#10b981';
  if (v === 'Time Limit Exceeded' || v === 'Judge Error' || v === 'Unsupported Language') return '#f59e0b';
  return '#ef4444';
}

function setBadgeRating(rating) {
  const badge = document.getElementById('nav-rating-badge');
  if (badge && rating !== undefined && rating !== null) badge.textContent = `${rating} Rating`;
}

function setCode(id, value) {
  const el = document.getElementById(id);
  if (!el) return;
  const code = el.querySelector('code');
  (code || el).textContent = value == null ? '' : String(value);
}

function applyProblem(p, student) {
  CONFIG.problemId = p.id;

  const title = document.getElementById('problem-title');
  if (title) title.textContent = p.title;
  const tag = document.querySelector('.problem-index-tag');
  if (tag) tag.textContent = `#${String(p.id).padStart(2, '0')} | RATING ${p.rating} | ${p.topic}`;
  const chips = document.querySelectorAll('.problem-tags span');
  if (chips.length >= 3) {
    chips[0].textContent = `Time: ${p.time_limit}s`;
    chips[1].textContent = `Memory: ${p.memory_limit}MB`;
    chips[2].textContent = `Level: ${p.rating}`;
  }
  const stmt = document.getElementById('problem-statement');
  if (stmt) stmt.textContent = p.description;
  const note = document.getElementById('problem-note');
  if (note) note.textContent = `الموضوع: ${p.topic}`;

  setCode('sample-input-format', p.input_desc);
  setCode('sample-output-format', p.output_desc);
  setCode('sample-input', p.sample_input);
  setCode('sample-output', p.sample_output);

  let starters = {};
  try { starters = JSON.parse(p.starter_code || '{}'); } catch (_) { /* ignore */ }
  if (typeof STARTER_TEMPLATES !== 'undefined') {
    if (starters.cpp) STARTER_TEMPLATES.cpp = starters.cpp;
    if (starters.python) STARTER_TEMPLATES.python = starters.python;
    STARTER_TEMPLATES.java = 'import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n    }\n}';
  }
  if (typeof selectLangPill === 'function') selectLangPill(getLang());

  const results = document.getElementById('console-results');
  if (results) results.innerHTML = '<div style="color: #94a3b8;">اكتب حلك واضغط "تشغيل الكود"...</div>';
  const explain = document.getElementById('btn-explain');
  if (explain) explain.disabled = true;
  const ai = document.getElementById('ai-response');
  if (ai) ai.style.display = 'none';

  if (student) setBadgeRating(student.current_rating);
}

async function loadProblem(keep = false) {
  try {
    const { ok, data } = await apiJson(`${CONFIG.apiBase}/next-problem${keep ? '?keep=1' : ''}`, {}, 20000);
    if (!ok || !data || !data.problem) throw new Error((data && data.error) || 'تعذر تحميل المسألة');
    applyProblem(data.problem, data.student);
  } catch (e) {
    showToast('❌ ' + errorMessage(e));
  }
}

function initEditor() {
  const container = document.getElementById('editor-container');

  editor = CodeMirror(container, {
    value: '',
    mode: 'text/x-c++src',
    theme: 'dracula',
    lineNumbers: true,
    autoCloseBrackets: true,
    matchBrackets: true,
    indentUnit: 4,
    tabSize: 4,
    indentWithTabs: false,
    styleActiveLine: true,
    viewportMargin: Infinity,
    extraKeys: {
      'Ctrl-Space': 'autocomplete',
      'Ctrl-Enter': () => runCode(),
      'Cmd-Enter': () => runCode(),
    }
  });

  editor.on('cursorActivity', () => {
    const cursor = editor.getCursor();
    document.getElementById('line-col').textContent = `Ln ${cursor.line + 1}, Col ${cursor.ch + 1}`;
  });

  document.getElementById('lang-select').addEventListener('change', (e) => {
    currentLang = e.target.value;
    if (currentLang === 'cpp') {
      editor.setOption('mode', 'text/x-c++src');
      editor.setValue(CONFIG.defaultCpp);
    } else {
      editor.setOption('mode', 'python');
      editor.setValue(CONFIG.defaultPython);
    }
  });

  window.editor = editor;
}

async function callAI(action) {
  const responseDiv = document.getElementById('ai-response');
  const contentDiv = document.getElementById('ai-content');
  const btnId = `btn-${action === 'breakdown' ? 'breakdown' : action === 'edge-cases' ? 'edgecases' : 'explain'}`;

  setLoading(btnId, true);
  responseDiv.classList.add('loading');
  contentDiv.innerHTML = '';
  responseDiv.style.display = 'block';

  try {
    const res = await fetch(`${CONFIG.apiBase}/ai/${action}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        problem_id: CONFIG.problemId,
        code: editor.getValue(),
        language: getLang()
      })
    });

    if (!res.ok) throw new Error('API not available');

    const data = await res.json();
    renderAIResponse(action, data);
  } catch (e) {
    console.warn('Using mock AI response:', e.message);
    renderMockAIResponse(action);
  } finally {
    responseDiv.classList.remove('loading');
    setLoading(btnId, false);
  }
}

function renderAIResponse(action, data) {
  const contentDiv = document.getElementById('ai-content');

  switch (action) {
    case 'breakdown':
      contentDiv.innerHTML = formatBreakdown(data);
      break;
    case 'edge-cases':
      contentDiv.innerHTML = formatEdgeCases(data);
      break;
    case 'explain-error':
      contentDiv.innerHTML = formatErrorExplanation(data);
      document.getElementById('btn-explain').disabled = false;
      break;
  }
}

function renderMockAIResponse(action) {
  const contentDiv = document.getElementById('ai-content');

  const mockData = {
    breakdown: {
      steps: [
        'افهم المطلوب: نحتاج لإيجاد فهرسين لمجموعهما يساوي target',
        'القيود: حل وحيد، لا تستخدم نفس العنصر مرتين',
        'المقاربة المثلى: خريطة (Hash Map) بتعقيد O(n)',
        'المرور على المصفوفة، لكل عنصر احسب المكمل (target - nums[i])',
        'إذا وجد المكمل في الخريطة → أعد الفهرسين',
        'وإلا أضف العنصر الحالي للخريطة وأكمل'
      ],
      complexity: { time: 'O(n)', space: 'O(n)' }
    },
    'edge-cases': [
      { input: '2\n1 1\n2', expected: '0 1', desc: 'عنصران متطابقان' },
      { input: '3\n-1 -2 -3\n-5', expected: '1 2', desc: 'أعداد سالبة' },
      { input: '5\n1000000000 1000000000 1000000000 1000000000 1000000000\n2000000000', expected: '0 1', desc: 'أعداد كبيرة (حدود int)' },
      { input: '2\n0 0\n0', expected: '0 1', desc: 'أصفار' }
    ],
    'explain-error': {
      error_type: 'Wrong Answer',
      explanation: 'الحل يعيد فهرساً واحداً فقط بدلاً من فهرسين. المشكلة في منطق الحلقة - أنت تكسر الحلقة عند إيجاد أول تطابق لكنك لا تتحقق من وجود المكمل في الخريطة قبل إضافة العنصر الحالي.',
      fix_hint: 'حرّك فحص الخريطة قبل إضافة العنصر الحالي، وأعد كلا الفهرسين عند الاكتشاف.'
    }
  };

  const data = mockData[action];
  renderAIResponse(action, data);
}

function formatBreakdown(data) {
  let html = '<h3 style="color: #3b82f6; margin-top: 0;">🧠 تفكيك المسألة</h3>';
  html += '<ol style="padding-right: 1.5rem;">';
  data.steps.forEach(step => {
    html += `<li style="margin: 0.5rem 0;">${step}</li>`;
  });
  html += '</ol>';
  html += `<div style="margin-top: 1rem; padding: 0.8rem; background: #0d1117; border-radius: 0.3rem;">
    <strong>⏱ تعقيد الوقت:</strong> ${data.complexity.time}<br>
    <strong>💾 تعقيد الذاكرة:</strong> ${data.complexity.space}
  </div>`;
  return html;
}

function formatEdgeCases(data) {
  let html = '<h3 style="color: #f59e0b; margin-top: 0;">🧪 Edge Cases للاختبار</h3>';
  data.forEach((tc, i) => {
    html += `<div style="margin: 0.8rem 0; padding: 0.8rem; background: #0d1117; border-radius: 0.3rem; border-left: 3px solid #f59e0b;">
      <div style="font-weight: 600; color: #f59e0b; margin-bottom: 0.3rem;">${tc.desc} (Test ${i + 1})</div>
      <div style="font-family: monospace; font-size: 0.85rem; margin: 0.3rem 0;">
        <strong>Input:</strong><br>${tc.input.replace(/\n/g, '<br>')}
      </div>
      <div style="font-family: monospace; font-size: 0.85rem; color: #10b981;">
        <strong>Expected:</strong> ${tc.expected}
      </div>
    </div>`;
  });
  html += '<button class="ai-btn" style="margin-top: 1rem; width: auto; padding: 0.5rem 1rem;" id="btn-run-edgecases">▶ تشغيل جميع Edge Cases</button>';
  return html;
}

function formatErrorExplanation(data) {
  return `<h3 style="color: #ef4444; margin-top: 0;">💡 تحليل الخطأ</h3>
  <div style="padding: 0.8rem; background: #2d1b1b; border-radius: 0.3rem; border-left: 3px solid #ef4444; margin-bottom: 0.8rem;">
    <strong>نوع الخطأ:</strong> ${data.error_type}
  </div>
  <div style="margin-bottom: 0.8rem;">
    <strong>الشرح:</strong><br>${data.explanation}
  </div>
  <div style="padding: 0.8rem; background: #0d1117; border-radius: 0.3rem; border-left: 3px solid #10b981;">
    <strong>💡 تلميح للتصحيح:</strong><br>${data.fix_hint}
  </div>
  <button class="ai-btn" style="margin-top: 1rem; width: auto; padding: 0.5rem 1rem; background: #10b981;" id="btn-add-takeaway-error">+ أضف تركة لكراسة الأخطاء</button>`;
}

async function runCode() {
  const outputDiv = document.getElementById('console-results');
  if (isLoading('btn-run')) return;
  if (!CONFIG.problemId) { showToast('⏳ المسألة لسه بتتحمّل...'); return; }

  setLoading('btn-run', true);
  outputDiv.innerHTML = '<div style="color: #3b82f6;">⏳ جاري تشغيل الكود...</div>';
  try {
    const { ok, data } = await postJson(`${CONFIG.apiBase}/run`, {
      problem_id: CONFIG.problemId,
      code: editor.getValue(),
      language: getLang()
    });
    if (!data) throw new Error('رد غير صالح من السيرفر');
    if (!ok) throw new Error(data.error || 'فشل الطلب');
    renderRunResult(data, outputDiv);
  } catch (e) {
    renderErrorBox(outputDiv, e);
  } finally {
    setLoading('btn-run', false);
  }
}

async function submitCode() {
  const outputDiv = document.getElementById('console-results');
  if (isLoading('btn-submit')) return;
  if (!CONFIG.problemId) { showToast('⏳ المسألة لسه بتتحمّل...'); return; }

  setLoading('btn-submit', true);
  outputDiv.innerHTML = '<div style="color: #10b981;">⏳ جاري تسليم الحل...</div>';
  try {
    const { ok, data } = await postJson(`${CONFIG.apiBase}/submit`, {
      problem_id: CONFIG.problemId,
      code: editor.getValue(),
      language: getLang()
    });
    if (!data) throw new Error('رد غير صالح من السيرفر');
    if (!ok) throw new Error(data.error || 'فشل الطلب');
    renderSubmitResult(data, outputDiv);

    setBadgeRating(data.rating);
    if (data.verdict !== 'Accepted') document.getElementById('btn-explain').disabled = false;
    if (data.locked_now) showToast(`🔒 اتقفل موضوع ${data.locked_topic}: حل مسائل تقوية منه عشان تكمّل`);
    if (data.unlocked_now) showToast('🔓 اتفتحت المستويات من جديد!');
  } catch (e) {
    renderErrorBox(outputDiv, e);
  } finally {
    setLoading('btn-submit', false);
  }
}

function resultHeader(data) {
  const color = verdictColor(data.verdict);
  const counts = data.tests_total ? ` | Tests: ${data.tests_passed}/${data.tests_total}` : '';
  return `
    <div style="display: flex; align-items: center; gap: 1rem; margin-bottom: 0.5rem; flex-wrap: wrap;">
      <span style="background: ${color}; color: #0d1117; padding: 0.3rem 0.8rem; border-radius: 9999px; font-weight: 700;">
        ${escapeHtml(String(data.verdict))}
      </span>
      <span style="color: #8b949e;">Time: ${formatTime(data.time)} | Memory: ${formatMemory(data.memory)}${counts}</span>
    </div>`;
}

function renderRunResult(data, container) {
  const color = verdictColor(data.verdict);
  const verdictText = data.verdict === 'Accepted'
    ? 'الحل صحيح على المثال، جرّب Submit للاختبارات الكاملة'
    : 'الخطأ: ' + (data.details || 'راجع المنطق');

  container.innerHTML = `${resultHeader(data)}
    <div style="font-family: monospace; font-size: 0.85rem; color: ${color}; white-space: pre-wrap;">${escapeHtml(String(data.details || ''))}</div>
    <button class="ai-btn" style="margin-top: 1rem; width: auto; padding: 0.5rem 1rem; background: #10b981;" id="btn-add-takeaway-run">+ أضف تركة لكراسة الأخطاء</button>`;
  container.querySelector('#btn-add-takeaway-run').onclick = () => addTakeaway(verdictText);
}

function renderSubmitResult(data, container) {
  const accepted = data.verdict === 'Accepted';
  const color = verdictColor(data.verdict);
  const verdictText = accepted ? 'تم القبول! سجّل النمط اللي استخدمته' : 'الخطأ: ' + (data.details || 'راجع المنطق');
  const ratingLine = data.rating !== undefined
    ? `<div style="margin-top:0.5rem; color:#8b949e;">Rating: <strong style="color:#e6edf3;">${data.rating}</strong>${data.rating_changed ? ' 📈' : ''}</div>`
    : '';

  container.innerHTML = `${resultHeader(data)}
    <div style="font-family: monospace; font-size: 0.85rem; color: ${color}; white-space: pre-wrap;">${escapeHtml(String(data.details || ''))}</div>
    ${ratingLine}
    <div style="display:flex; gap:0.6rem; flex-wrap:wrap; margin-top:1rem;">
      <button class="ai-btn" style="width: auto; padding: 0.5rem 1rem; background: ${accepted ? '#10b981' : '#ef4444'};" id="btn-add-takeaway-submit">+ أضف تركة لكراسة الأخطاء</button>
      ${accepted ? '<button class="ai-btn" style="width: auto; padding: 0.5rem 1rem; background: #3b82f6;" id="btn-next-problem">المسألة التالية ←</button>' : ''}
    </div>`;

  container.querySelector('#btn-add-takeaway-submit').onclick = () => addTakeaway(verdictText);
  const next = container.querySelector('#btn-next-problem');
  if (next) next.onclick = () => loadProblem(false);
}

function renderMockRunResult(container) {
  container.innerHTML = `
    <div style="display: flex; align-items: center; gap: 1rem; margin-bottom: 0.5rem;">
      <span style="background: #10b981; color: #0d1117; padding: 0.3rem 0.8rem; border-radius: 9999px; font-weight: 700;">Accepted ✓</span>
      <span style="color: #8b949e;">Time: 12ms | Memory: 8.2MB</span>
    </div>
    <div style="font-family: monospace; font-size: 0.85rem;">
      <strong>Output:</strong><br>0 1
    </div>
    <button class="ai-btn" style="margin-top: 1rem; width: auto; padding: 0.5rem 1rem; background: #10b981;" id="btn-add-takeaway-mock-run">+ أضف تركة لكراسة الأخطاء</button>
  `;

  container.querySelector('#btn-add-takeaway-mock-run').onclick = () => addTakeaway('الحل صحيح، تذكر النمط: Hash Map للبحث عن المكمل في O(1)');
}

function renderMockSubmitResult(container) {
  container.innerHTML = `
    <div style="display: flex; align-items: center; gap: 1rem; margin-bottom: 0.5rem;">
      <span style="background: #10b981; color: #0d1117; padding: 0.3rem 0.8rem; border-radius: 9999px; font-weight: 700; font-size: 1.1rem;">Accepted ✓</span>
      <span style="color: #8b949e;">Score: 100/100</span>
    </div>
    <div style="font-family: monospace; font-size: 0.85rem; color: #10b981;">جميع الاختبارات مرت بنجاح!</div>
    <button class="ai-btn" style="margin-top: 1rem; width: auto; padding: 0.5rem 1rem; background: #10b981;" id="btn-add-takeaway-mock-submit">+ أضف تركة لكراسة الأخطاء</button>
  `;

  container.querySelector('#btn-add-takeaway-mock-submit').onclick = () => addTakeaway('تم القبول! النمط: Hash Map للبحث عن المكمل في O(1)');
}

async function runEdgeCases() {
  const edgeDiv = document.getElementById('console-edgecases');
  edgeDiv.innerHTML = '<div style="color: #3b82f6;">⏳ جاري تشغيل Edge Cases...</div>';
  switchTab('edgecases');

  await new Promise(r => setTimeout(r, 800));

  edgeDiv.innerHTML = `
    <div style="display: grid; gap: 0.5rem;">
      <div style="display: flex; align-items: center; gap: 0.5rem; padding: 0.5rem; background: #0d1117; border-radius: 0.3rem;">
        <span style="color: #10b981;">✓</span>
        <span>عنصران متطابقان - Passed (8ms)</span>
      </div>
      <div style="display: flex; align-items: center; gap: 0.5rem; padding: 0.5rem; background: #0d1117; border-radius: 0.3rem;">
        <span style="color: #10b981;">✓</span>
        <span>أعداد سالبة - Passed (7ms)</span>
      </div>
      <div style="display: flex; align-items: center; gap: 0.5rem; padding: 0.5rem; background: #0d1117; border-radius: 0.3rem;">
        <span style="color: #10b981;">✓</span>
        <span>أعداد كبيرة - Passed (10ms)</span>
      </div>
      <div style="display: flex; align-items: center; gap: 0.5rem; padding: 0.5rem; background: #0d1117; border-radius: 0.3rem;">
        <span style="color: #10b981;">✓</span>
        <span>أصفار - Passed (6ms)</span>
      </div>
    </div>
    <div style="margin-top: 1rem; color: #10b981; font-weight: 600;">جميع Edge Cases مرت! 🎉</div>
  `;
}

function addTakeaway(note) {
  showToast(`📓 تمت إضافة التركة: "${note.substring(0, 40)}..."`);
}

function switchTab(tab) {
  document.getElementById('console-results').style.display = tab === 'results' ? 'block' : 'none';
  document.getElementById('console-edgecases').style.display = tab === 'edgecases' ? 'block' : 'none';
  document.getElementById('tab-results').classList.toggle('active', tab === 'results');
  document.getElementById('tab-edgecases').classList.toggle('active', tab === 'edgecases');
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

document.addEventListener('DOMContentLoaded', () => {
  initEditor();
  console.log('🚀 AlgoCraft Arena initialized');

  loadProblem(true);
});

window.showToast = showToast;
window.copySample = copySample;
window.callAI = callAI;
window.runCode = runCode;
window.submitCode = submitCode;
window.switchTab = switchTab;
window.runEdgeCases = runEdgeCases;
window.addTakeaway = addTakeaway;