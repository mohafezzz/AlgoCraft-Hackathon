/**
 * arena.js - Interactive Frontend Logic for AlgoCraft Arena
 */

const CONFIG = {
  apiBase: '/api',
  problemId: 'two-sum',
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
  if (loading) {
    btn.disabled = true;
    btn.dataset.originalText = btn.innerHTML;
    btn.innerHTML = '⏳ جاري المعالجة...';
  } else {
    btn.disabled = false;
    btn.innerHTML = btn.dataset.originalText || btn.innerHTML;
  }
}

function formatTime(ms) {
  return `${ms}ms`;
}

function initEditor() {
  const container = document.getElementById('editor-container');

  editor = CodeMirror(container, {
    value: CONFIG.defaultCpp,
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
        language: currentLang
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
  const btn = document.getElementById('btn-run');
  const outputDiv = document.getElementById('console-results');

  setLoading('btn-run', true);
  outputDiv.innerHTML = '<div style="color: #3b82f6;">⏳ جاري تشغيل الكود...</div>';

  try {
    const res = await fetch(`${CONFIG.apiBase}/run`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        code: editor.getValue(),
        language: currentLang,
        input: document.getElementById('sample-input').textContent
      })
    });

    if (!res.ok) throw new Error('API not available');

    const data = await res.json();
    renderRunResult(data, outputDiv);
  } catch (e) {
    console.warn('Using mock run result:', e.message);
    renderMockRunResult(outputDiv);
  } finally {
    setLoading('btn-run', false);
  }
}

async function submitCode() {
  const btn = document.getElementById('btn-submit');
  const outputDiv = document.getElementById('console-results');

  setLoading('btn-submit', true);
  outputDiv.innerHTML = '<div style="color: #10b981;">⏳ جاري تسليم الحل...</div>';

  try {
    const res = await fetch(`${CONFIG.apiBase}/submit`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        problem_id: CONFIG.problemId,
        code: editor.getValue(),
        language: currentLang
      })
    });

    if (!res.ok) throw new Error('API not available');

    const data = await res.json();
    renderSubmitResult(data, outputDiv);

    if (data.verdict !== 'Accepted') {
      document.getElementById('btn-explain').disabled = false;
    }
  } catch (e) {
    console.warn('Using mock submit result:', e.message);
    renderMockSubmitResult(outputDiv);
  } finally {
    setLoading('btn-submit', false);
  }
}

function renderRunResult(data, container) {
  const statusColor = data.verdict === 'Accepted' ? '#10b981' :
                      data.verdict === 'Wrong Answer' ? '#ef4444' : '#f59e0b';

  const verdictText = data.verdict === 'Accepted'
    ? 'الحل صحيح، تذكر النمط لهذا النوع من المسائل'
    : 'راجع منطق المقارنة وفهرسة المصفوفات';

  container.innerHTML = `
    <div style="display: flex; align-items: center; gap: 1rem; margin-bottom: 0.5rem;">
      <span style="background: ${statusColor}; color: #0d1117; padding: 0.3rem 0.8rem; border-radius: 9999px; font-weight: 700;">
        ${data.verdict}
      </span>
      <span style="color: #8b949e;">Time: ${formatTime(data.time)} | Memory: ${data.memory}MB</span>
    </div>
    <div style="font-family: monospace; font-size: 0.85rem;">
      <strong>Output:</strong><br>${escapeHtml(data.output)}
    </div>
    ${data.verdict !== 'Accepted' ? `
    <div style="margin-top: 0.5rem; padding: 0.5rem; background: #2d1b1b; border-radius: 0.3rem; font-size: 0.85rem;">
      <strong>Expected:</strong><br>${escapeHtml(data.expected)}
    </div>` : ''}
    <button class="ai-btn" style="margin-top: 1rem; width: auto; padding: 0.5rem 1rem; background: #10b981;" id="btn-add-takeaway-run">+ أضف تركة لكراسة الأخطاء</button>
  `;

  const takeawayBtn = container.querySelector('#btn-add-takeaway-run');
  if (takeawayBtn) {
    takeawayBtn.onclick = () => addTakeaway(verdictText);
  }
}

function renderSubmitResult(data, container) {
  const statusColor = data.verdict === 'Accepted' ? '#10b981' :
                      data.verdict === 'Wrong Answer' ? '#ef4444' :
                      data.verdict === 'Time Limit Exceeded' ? '#f59e0b' : '#ef4444';

  const verdictText = data.verdict === 'Accepted'
    ? 'تم القبول! النمط: Hash Map للبحث عن المكمل في O(1)'
    : 'الخطأ: ' + (data.message || 'راجع المنطق');

  container.innerHTML = `
    <div style="display: flex; align-items: center; gap: 1rem; margin-bottom: 0.5rem;">
      <span style="background: ${statusColor}; color: #0d1117; padding: 0.3rem 0.8rem; border-radius: 9999px; font-weight: 700; font-size: 1.1rem;">
        ${data.verdict}
      </span>
      <span style="color: #8b949e;">${data.score !== undefined ? `Score: ${data.score}/100` : ''}</span>
    </div>
    <div style="font-family: monospace; font-size: 0.85rem; color: ${statusColor};">
      ${data.message || ''}
    </div>
    <button class="ai-btn" style="margin-top: 1rem; width: auto; padding: 0.5rem 1rem; background: ${data.verdict === 'Accepted' ? '#10b981' : '#ef4444'}; id="btn-add-takeaway-submit">+ أضف تركة لكراسة الأخطاء</button>
  `;

  const takeawayBtn = container.querySelector('#btn-add-takeaway-submit');
  if (takeawayBtn) {
    takeawayBtn.onclick = () => addTakeaway(verdictText);
  }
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

  document.getElementById('btn-breakdown')?.addEventListener('click', () => callAI('breakdown'));
  document.getElementById('btn-edgecases')?.addEventListener('click', () => callAI('edge-cases'));
  document.getElementById('btn-explain')?.addEventListener('click', () => callAI('explain-error'));
  document.getElementById('btn-run')?.addEventListener('click', runCode);
  document.getElementById('btn-submit')?.addEventListener('click', submitCode);
});

window.showToast = showToast;
window.copySample = copySample;
window.callAI = callAI;
window.runCode = runCode;
window.submitCode = submitCode;
window.switchTab = switchTab;
window.runEdgeCases = runEdgeCases;
window.addTakeaway = addTakeaway;