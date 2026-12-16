(function () {
  const style = document.createElement('style');
  style.textContent = `
    .agent-fab {
      position: fixed;
      bottom: 1.35rem;
      left: 1.35rem;
      z-index: 90;
      display: inline-flex;
      align-items: center;
      gap: 0.55rem;
      background: linear-gradient(135deg, rgba(14, 116, 144, 0.92), rgba(15, 23, 42, 0.96));
      color: #f8fafc;
      border: 1px solid rgba(56, 189, 248, 0.55);
      padding: 0.65rem 1.05rem;
      border-radius: 999px;
      font-family: 'Cairo', 'JetBrains Mono', sans-serif;
      font-size: 0.88rem;
      font-weight: 800;
      box-shadow: 0 12px 30px rgba(0, 0, 0, 0.6), 0 0 22px rgba(56, 189, 248, 0.35);
      transition: all 0.25s ease;
    }
    html[dir="ltr"] .agent-fab { left: auto; right: 1.35rem; }
    .agent-fab:hover {
      transform: translateY(-3px);
      border-color: #7dd3fc;
      box-shadow: 0 16px 36px rgba(0, 0, 0, 0.7), 0 0 30px rgba(56, 189, 248, 0.5);
    }
    .agent-status-dot {
      width: 9px;
      height: 9px;
      border-radius: 50%;
      background: #34d399;
      box-shadow: 0 0 10px #34d399;
    }
    .agent-dock {
      position: fixed;
      bottom: 4.8rem;
      left: 1.35rem;
      width: 390px;
      max-width: calc(100vw - 2.2rem);
      height: 510px;
      max-height: calc(100vh - 6.5rem);
      background: rgba(9, 15, 28, 0.95);
      backdrop-filter: blur(22px);
      -webkit-backdrop-filter: blur(22px);
      border: 1px solid rgba(56, 189, 248, 0.38);
      border-top: 1px solid rgba(255, 255, 255, 0.2);
      border-radius: 1rem;
      box-shadow: 0 25px 60px rgba(0, 0, 0, 0.8), 0 0 35px rgba(56, 189, 248, 0.18);
      z-index: 95;
      display: none;
      flex-direction: column;
      overflow: hidden;
    }
    html[dir="ltr"] .agent-dock { left: auto; right: 1.35rem; }
    .agent-dock.open { display: flex; }

    .agent-dock-header {
      padding: 0.85rem 1rem;
      background: rgba(13, 21, 36, 0.9);
      border-bottom: 1px solid rgba(56, 189, 248, 0.22);
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
    .agent-quick-tools {
      display: flex;
      gap: 0.4rem;
      padding: 0.55rem 0.75rem;
      background: rgba(6, 11, 20, 0.75);
      border-bottom: 1px solid rgba(56, 189, 248, 0.14);
      overflow-x: auto;
    }
    .agent-chip {
      background: rgba(56, 189, 248, 0.12);
      color: #7dd3fc;
      border: 1px solid rgba(56, 189, 248, 0.3);
      padding: 0.24rem 0.62rem;
      border-radius: 999px;
      font-size: 0.76rem;
      font-weight: 700;
      white-space: nowrap;
      transition: all 0.2s ease;
    }
    .agent-chip:hover {
      background: rgba(56, 189, 248, 0.24);
      color: #ffffff;
    }
    .agent-messages {
      flex: 1;
      overflow-y: auto;
      padding: 0.9rem;
      display: flex;
      flex-direction: column;
      gap: 0.75rem;
      font-size: 0.88rem;
    }
    .agent-msg {
      padding: 0.72rem 0.9rem;
      border-radius: 0.75rem;
      line-height: 1.65;
      max-width: 92%;
    }
    .agent-msg.bot {
      align-self: flex-start;
      background: rgba(15, 23, 42, 0.9);
      border: 1px solid rgba(56, 189, 248, 0.25);
      color: #e2e8f0;
    }
    .agent-msg.user {
      align-self: flex-end;
      background: rgba(14, 116, 144, 0.35);
      border: 1px solid rgba(56, 189, 248, 0.45);
      color: #ffffff;
    }
    .socratic-box {
      margin-top: 0.55rem;
      padding: 0.65rem;
      background: rgba(6, 11, 20, 0.85);
      border: 1px solid rgba(245, 158, 11, 0.4);
      border-radius: 0.55rem;
      color: #fde68a;
      font-size: 0.84rem;
    }
    .agent-input-bar {
      padding: 0.65rem 0.75rem;
      background: rgba(6, 11, 20, 0.9);
      border-top: 1px solid rgba(56, 189, 248, 0.2);
      display: flex;
      gap: 0.5rem;
    }
    .agent-input-bar input {
      flex: 1;
      background: rgba(15, 23, 42, 0.9);
      border: 1px solid rgba(56, 189, 248, 0.3);
      color: #ffffff;
      padding: 0.55rem 0.8rem;
      border-radius: 0.55rem;
      font-family: 'Cairo', sans-serif;
      font-size: 0.86rem;
    }
    .agent-input-bar input:focus { outline: none; border-color: #38bdf8; }
    .agent-send-btn {
      background: rgba(56, 189, 248, 0.22);
      color: #38bdf8;
      border: 1px solid rgba(56, 189, 248, 0.5);
      padding: 0 0.85rem;
      border-radius: 0.55rem;
      font-weight: 700;
      font-size: 0.85rem;
    }
    .agent-send-btn:hover { background: rgba(56, 189, 248, 0.35); color: #fff; }
    .agent-line-highlight {
      background: rgba(56, 189, 248, 0.22) !important;
      border-left: 3px solid #38bdf8 !important;
    }
  `;
  document.head.appendChild(style);

  let agentHistory = [];
  let activeLineHandle = null;

  function highlightEditorLine(lineNumber) {
    const cmWrapper = document.querySelector('.CodeMirror');
    if (!cmWrapper || !cmWrapper.CodeMirror || !lineNumber) return;
    const cm = cmWrapper.CodeMirror;
    if (activeLineHandle !== null) {
      cm.removeLineClass(activeLineHandle, 'background', 'agent-line-highlight');
    }
    const zeroIdx = Math.max(0, lineNumber - 1);
    activeLineHandle = cm.addLineClass(zeroIdx, 'background', 'agent-line-highlight');
    cm.scrollIntoView({ line: zeroIdx, ch: 0 }, 120);
    cm.setCursor({ line: zeroIdx, ch: 0 });
  }

  function getEditorContext() {
    const cmWrapper = document.querySelector('.CodeMirror');
    const code = cmWrapper && cmWrapper.CodeMirror ? cmWrapper.CodeMirror.getValue() : '';
    const langSel = document.getElementById('lang-select');
    const codeLang = langSel ? langSel.value : 'cpp';
    const probEl = document.getElementById('problem-title');
    const problem = probEl ? probEl.innerText.trim() : 'Two Sum';
    const consoleEl = document.getElementById('console-results');
    const consoleOutput = consoleEl ? consoleEl.innerText.trim() : '';
    const uiLang = typeof window.getCurrentLang === 'function' ? window.getCurrentLang() : 'ar';
    return { code, code_lang: codeLang, problem, console_output: consoleOutput, lang: uiLang };
  }

  function appendMessage(role, text, extraHtml = '') {
    const box = document.getElementById('agent-messages');
    const div = document.createElement('div');
    div.className = `agent-msg ${role}`;
    div.innerHTML = text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>') + extraHtml;
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
  }

  window.sendAgentPrompt = async function (customText) {
    const input = document.getElementById('agent-input');
    const text = (customText || input.value).trim();
    if (!text) return;
    if (!customText) input.value = '';

    appendMessage('user', text);
    const ctx = getEditorContext();
    const isEn = ctx.lang === 'en';

    const thinkingId = 'thinking-' + Date.now();
    const box = document.getElementById('agent-messages');
    const loadDiv = document.createElement('div');
    loadDiv.id = thinkingId;
    loadDiv.className = 'agent-msg bot';
    loadDiv.style.color = '#38bdf8';
    loadDiv.textContent = isEn ? 'Analyzing workspace context...' : 'جاري فحص الكود والسياق...';
    box.appendChild(loadDiv);
    box.scrollTop = box.scrollHeight;

    try {
      const res = await fetch('/api/agent', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: text,
          ...ctx,
          history: agentHistory.slice(-4)
        })
      });
      const data = await res.json();
      document.getElementById(thinkingId)?.remove();

      let extraHtml = '';
      if (data.action === 'socratic_gate' && Array.isArray(data.questions) && data.questions.length) {
        extraHtml = `<div class="socratic-box">${data.questions.map(q => `<div style="margin-bottom:0.35rem;">${q}</div>`).join('')}</div>`;
      }

      appendMessage('bot', data.reply, extraHtml);
      agentHistory.push({ role: 'user', text }, { role: 'agent', action: data.action, target_line: data.target_line });

      if (data.target_line) {
        highlightEditorLine(data.target_line);
      }

      if (data.action === 'save_note' && data.note_payload) {
        const notes = JSON.parse(localStorage.getItem('algocraft_notes')) || [];
        notes.unshift(data.note_payload);
        localStorage.setItem('algocraft_notes', JSON.stringify(notes));
        if (typeof showToast === 'function') {
          showToast(isEn ? 'Takeaway saved to PDF Notebook' : 'تم حفظ التركة في كراسة المسابقة PDF');
        }
      }
    } catch (err) {
      document.getElementById(thinkingId)?.remove();
      appendMessage('bot', isEn ? 'Connection error with AI Agent.' : 'تعذر الاتصال بالـ AI Agent حالياً.');
    }
  };

  window.toggleAgentDock = function () {
    document.getElementById('agent-dock').classList.toggle('open');
  };

  document.addEventListener('DOMContentLoaded', () => {
    const isEn = typeof window.getCurrentLang === 'function' && window.getCurrentLang() === 'en';
    const fab = document.createElement('button');
    fab.type = 'button';
    fab.className = 'agent-fab';
    fab.onclick = window.toggleAgentDock;
    fab.innerHTML = `<span class="agent-status-dot"></span><span>AI Mentor Agent</span>`;
    document.body.appendChild(fab);

    const dock = document.createElement('aside');
    dock.id = 'agent-dock';
    dock.className = 'agent-dock';
    dock.innerHTML = `
      <div class="agent-dock-header">
        <div style="display:flex; align-items:center; gap:0.5rem;">
          <span class="agent-status-dot"></span>
          <strong style="color:#38bdf8; font-family:'JetBrains Mono',monospace; font-size:0.9rem;">ALGOCRAFT AGENT</strong>
        </div>
        <button type="button" class="clear-editor-btn" onclick="toggleAgentDock()">✕</button>
      </div>
      <div class="agent-quick-tools">
        <button type="button" class="agent-chip" onclick="sendAgentPrompt('افحص كودي وقولي المشكلة فين بدون حرق الحل')">
          ${isEn ? 'Inspect My Code' : 'افحص كودي'}
        </button>
        <button type="button" class="agent-chip" onclick="sendAgentPrompt('اختبرني بسؤالين استنتاجيين')">
          ${isEn ? '2-Question Gate' : 'سؤالين استنتاجيين'}
        </button>
        <button type="button" class="agent-chip" onclick="sendAgentPrompt('احفظ تركة المسألة في كراسة الـ PDF')">
          ${isEn ? 'Save to PDF Book' : 'احفظ في كراسة PDF'}
        </button>
      </div>
      <div class="agent-messages" id="agent-messages">
        <div class="agent-msg bot">
          ${isEn
            ? 'I am your live ALGOCRAFT AI Agent. I can inspect your editor code, highlight buggy lines, quiz you with 2 non-MCQ questions, and save notes to your PDF book.'
            : 'أهلاً بك! أنا الـ <strong>AI Agent</strong> المتصل بمحرر الكود. أقدر أفحص كودك وأظلل السطر اللي فيه المشكلة، أسألك سؤالين استنتاجيين بدون حرق الحل، أو أحفظ تركة المسألة في كراسة الـ PDF.'}
        </div>
      </div>
      <form class="agent-input-bar" onsubmit="event.preventDefault(); sendAgentPrompt();">
        <input type="text" id="agent-input" placeholder="${isEn ? 'Ask the AI Agent or answer its questions...' : 'اسأل الـ Agent أو اكتب إجابتك هنا...'}" autocomplete="off">
        <button type="submit" class="agent-send-btn">${isEn ? 'Send' : 'إرسال'}</button>
      </form>
    `;
    document.body.appendChild(dock);
  });
})();