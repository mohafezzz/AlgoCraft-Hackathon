(function () {
  // 1. Inject Light Mode & Notification Bell Styles
  const style = document.createElement('style');
  style.textContent = `
    /* Light Mode Overrides */
    html[data-theme="light"] {
      --bg-deep: #f1f5f9;
      --glass-surface: rgba(255, 255, 255, 0.88);
      --glass-elevated: rgba(248, 250, 252, 0.96);
      --border-subtle: rgba(14, 116, 144, 0.22);
      --border-highlight: rgba(14, 165, 233, 0.28);
      --text-primary: #0f172a;
      --text-muted: #475569;
    }
    html[data-theme="light"] body::before {
      background: radial-gradient(circle at 50% 40%, rgba(14, 165, 233, 0.08), rgba(241, 245, 249, 0.92) 78%);
    }
    html[data-theme="light"] .navbar {
      background: rgba(255, 255, 255, 0.92);
      border-bottom: 1px solid rgba(14, 116, 144, 0.2);
      box-shadow: 0 4px 20px rgba(15, 23, 42, 0.08);
    }
    html[data-theme="light"] .brand-title,
    html[data-theme="light"] .problem-header h1,
    html[data-theme="light"] .welcome-hero h1,
    html[data-theme="light"] .hub-card-3d h3,
    html[data-theme="light"] .section-heading h2 {
      color: #0f172a !important;
      text-shadow: none;
    }
    html[data-theme="light"] .navbar a,
    html[data-theme="light"] .nav-drawer-btn,
    html[data-theme="light"] .lang-switch-btn {
      color: #334155;
    }
    html[data-theme="light"] .navbar a.active {
      background: rgba(14, 165, 233, 0.14);
      color: #0284c7;
    }
    html[data-theme="light"] .welcome-hero,
    html[data-theme="light"] .hub-card-3d,
    html[data-theme="light"] .kpi-card,
    html[data-theme="light"] .panel-3d,
    html[data-theme="light"] .card-3d,
    html[data-theme="light"] .nb-header-card,
    html[data-theme="light"] .problem-panel,
    html[data-theme="light"] .editor-panel,
    html[data-theme="light"] .sidebar {
      background: rgba(255, 255, 255, 0.9) !important;
      color: #0f172a !important;
      box-shadow: 0 10px 28px rgba(15, 23, 42, 0.08);
    }
    html[data-theme="light"] .format-box,
    html[data-theme="light"] .sample-card,
    html[data-theme="light"] .level-step,
    html[data-theme="light"] .note-item,
    html[data-theme="light"] .tpl-box,
    html[data-theme="light"] .nb-input,
    html[data-theme="light"] .drawer-input,
    html[data-theme="light"] .console-output {
      background: #f8fafc !important;
      color: #0f172a !important;
      border-color: rgba(14, 116, 144, 0.25) !important;
    }
    html[data-theme="light"] .format-box pre,
    html[data-theme="light"] .tpl-code,
    html[data-theme="light"] .note-item p {
      color: #1e293b !important;
    }
    html[data-theme="light"] .editor-topbar,
    html[data-theme="light"] .footer,
    html[data-theme="light"] .console {
      background: #e2e8f0 !important;
      border-color: rgba(14, 116, 144, 0.2) !important;
    }
    html[data-theme="light"] .cm-editor {
      background: #ffffff !important;
    }
    html[data-theme="light"] .CodeMirror-gutters {
      background: #f1f5f9 !important;
      border-right: 1px solid #cbd5e1 !important;
    }
    html[data-theme="light"] .sidebar .soon {
      background: #f8fafc;
      color: #334155;
      border-color: #cbd5e1;
    }
    html[data-theme="light"] .ai-btn {
      background: linear-gradient(180deg, #0284c7 0%, #0369a1 100%);
      color: #ffffff;
    }

    /* Notification Bell & Dropdown */
    .notif-wrap {
      position: relative;
      display: inline-flex;
      align-items: center;
    }
    .notif-bell-btn {
      position: relative;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      background: rgba(15, 23, 42, 0.78);
      color: #e2e8f0;
      border: 1px solid rgba(56, 189, 248, 0.35);
      width: 34px;
      height: 34px;
      border-radius: 0.5rem;
      transition: all 0.2s ease;
    }
    html[data-theme="light"] .notif-bell-btn {
      background: #f8fafc;
      color: #0f172a;
    }
    .notif-bell-btn:hover {
      border-color: #38bdf8;
      color: #38bdf8;
    }
    .notif-badge {
      position: absolute;
      top: -5px;
      right: -5px;
      background: #ef4444;
      color: #ffffff;
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.68rem;
      font-weight: 800;
      min-width: 17px;
      height: 17px;
      border-radius: 999px;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 0 4px;
      box-shadow: 0 0 10px rgba(239, 68, 68, 0.6);
    }
    .notif-popover {
      position: absolute;
      top: 44px;
      left: 0;
      width: 350px;
      max-width: calc(100vw - 2rem);
      background: rgba(10, 17, 32, 0.98);
      backdrop-filter: blur(22px);
      -webkit-backdrop-filter: blur(22px);
      border: 1px solid rgba(56, 189, 248, 0.42);
      border-top: 1px solid rgba(255, 255, 255, 0.16);
      border-radius: 0.9rem;
      box-shadow: 0 22px 55px rgba(0, 0, 0, 0.82);
      z-index: 120;
      padding: 0.95rem;
      display: none;
      flex-direction: column;
      gap: 0.7rem;
      text-align: start;
      box-sizing: border-box;
      overflow: hidden;
    }
    html[dir="ltr"] .notif-popover {
      left: auto;
      right: 0;
    }
    html[data-theme="light"] .notif-popover {
      background: #ffffff;
      color: #0f172a;
      box-shadow: 0 18px 40px rgba(15, 23, 42, 0.18);
    }
    .notif-popover.open {
      display: flex;
    }
    .notif-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 0.5rem;
      border-bottom: 1px solid rgba(56, 189, 248, 0.22);
      padding-bottom: 0.55rem;
    }
    #notif-list {
      display: flex;
      flex-direction: column;
      gap: 0.55rem;
      width: 100%;
    }
    .notif-item {
      display: block;
      width: 100%;
      box-sizing: border-box;
      padding: 0.72rem 0.82rem;
      border-radius: 0.65rem;
      background: rgba(15, 24, 42, 0.92);
      border: 1px solid rgba(56, 189, 248, 0.22);
      border-inline-start: 3px solid #38bdf8;
      font-size: 0.84rem;
      line-height: 1.55;
      color: #e2e8f0;
      white-space: normal;
      word-wrap: break-word;
      cursor: pointer;
      transition: all 0.2s ease;
    }
    .notif-item:hover {
      background: rgba(23, 37, 64, 0.98);
      border-color: #38bdf8;
      transform: translateY(-1px);
    }
    html[data-theme="light"] .notif-item {
      background: #f8fafc;
      color: #0f172a;
    }
    html[data-theme="light"] .notif-item:hover {
      background: #f1f5f9;
    }
    .notif-item.unread {
      border-inline-start-color: #10b981;
      background: rgba(16, 185, 129, 0.1);
    }
    .notif-item-meta {
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-family: 'JetBrains Mono', 'Cairo', sans-serif;
      font-size: 0.72rem;
      font-weight: 800;
      color: #38bdf8;
      margin-bottom: 0.25rem;
    }
    .notif-new-pill {
      background: rgba(16, 185, 129, 0.18);
      color: #34d399;
      border: 1px solid rgba(52, 211, 153, 0.35);
      padding: 0.05rem 0.42rem;
      border-radius: 999px;
      font-size: 0.68rem;
    }
  `;
  document.head.appendChild(style);

  // 2. Dark / Light Mode Controller
  window.getTheme = function () {
    return localStorage.getItem('algocraft_theme') || 'dark';
  };

  window.applyTheme = function (theme) {
    const active = theme === 'light' ? 'light' : 'dark';
    localStorage.setItem('algocraft_theme', active);
    document.documentElement.setAttribute('data-theme', active);

    const cmWrapper = document.querySelector('.CodeMirror');
    if (cmWrapper && cmWrapper.CodeMirror) {
      cmWrapper.CodeMirror.setOption('theme', active === 'light' ? 'eclipse' : 'dracula');
    }

    document.querySelectorAll('.theme-toggle-icon').forEach((el) => {
      el.innerHTML = active === 'light'
        ? '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path>'
        : '<circle cx="12" cy="12" r="5"></circle><line x1="12" y1="1" x2="12" y2="3"></line><line x1="12" y1="21" x2="12" y2="23"></line><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"></line><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"></line><line x1="1" y1="12" x2="3" y2="12"></line><line x1="21" y1="12" x2="23" y2="12"></line><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"></line><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"></line>';
    });
  };

  window.toggleTheme = function () {
    window.applyTheme(window.getTheme() === 'dark' ? 'light' : 'dark');
  };

  // 3. Contest & Challenge Notifications Feed
  const defaultNotifications = [
    {
      id: 1,
      unread: true,
      tag: 'BATU CONTEST',
      titleAr: 'مسابقة BATU ICPC Weekly #14 تبدأ غداً الساعة 8:00 م',
      titleEn: 'BATU ICPC Weekly #14 starts tomorrow at 8:00 PM',
      link: '/arena'
    },
    {
      id: 2,
      unread: true,
      tag: 'NEW CHALLENGE',
      titleAr: 'تحدي يومي جديد (Rating 800): مصفوفات و Hash Maps',
      titleEn: 'New Daily Challenge (Rating 800): Arrays & Hash Maps',
      link: '/arena'
    },
    {
      id: 3,
      unread: true,
      tag: 'ECPC PREP',
      titleAr: 'تم إضافة قالب Java Fast I/O إلى كراسة المسابقة PDF',
      titleEn: 'Java Fast I/O template added to Contest Reference PDF',
      link: '/notebook'
    }
  ];

  function renderNotifications() {
    const listEl = document.getElementById('notif-list');
    const badgeEl = document.getElementById('notif-unread-count');
    if (!listEl || !badgeEl) return;

    const isEn = typeof window.getCurrentLang === 'function' && window.getCurrentLang() === 'en';
    const items = JSON.parse(localStorage.getItem('algocraft_notifs')) || defaultNotifications;
    const unreadCount = items.filter(i => i.unread).length;

    badgeEl.textContent = unreadCount;
    badgeEl.style.display = unreadCount > 0 ? 'flex' : 'none';

    listEl.innerHTML = items.map(item => `
      <div class="notif-item ${item.unread ? 'unread' : ''}" onclick="window.location.href='${item.link}'">
        <div class="notif-item-meta">
          <span>${item.tag}</span>
          ${item.unread ? `<span class="notif-new-pill">${isEn ? 'NEW' : 'جديد'}</span>` : ''}
        </div>
        <div>${isEn ? item.titleEn : item.titleAr}</div>
      </div>
    `).join('');
  }

  window.markAllNotificationsRead = function () {
    const items = (JSON.parse(localStorage.getItem('algocraft_notifs')) || defaultNotifications)
      .map(i => ({ ...i, unread: false }));
    localStorage.setItem('algocraft_notifs', JSON.stringify(items));
    renderNotifications();
  };

  window.toggleNotifPopover = function (e) {
    e.stopPropagation();
    document.getElementById('notif-popover')?.classList.toggle('open');
    renderNotifications();
  };

  document.addEventListener('click', () => {
    document.getElementById('notif-popover')?.classList.remove('open');
  });

  document.addEventListener('DOMContentLoaded', () => {
    const navLinks = document.querySelector('.nav-links');
    if (navLinks) {
      const isEn = typeof window.getCurrentLang === 'function' && window.getCurrentLang() === 'en';

      // Inject Notification Bell
      const notifWrap = document.createElement('div');
      notifWrap.className = 'notif-wrap';
      notifWrap.innerHTML = `
        <button type="button" class="notif-bell-btn" onclick="toggleNotifPopover(event)" title="Notifications">
          <svg class="svg-icon" viewBox="0 0 24 24">
            <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"></path>
            <path d="M13.73 21a2 2 0 0 1-3.46 0"></path>
          </svg>
          <span class="notif-badge" id="notif-unread-count">3</span>
        </button>
        <div class="notif-popover" id="notif-popover" onclick="event.stopPropagation()">
          <div class="notif-header">
            <strong style="color:#38bdf8; font-size:0.9rem;">${isEn ? 'Contests & Challenges' : 'إشعارات المسابقات والتحديات'}</strong>
            <button type="button" class="clear-editor-btn" onclick="markAllNotificationsRead()">${isEn ? 'Mark read' : 'قراءة الكل'}</button>
          </div>
          <div id="notif-list"></div>
        </div>
      `;

      // Inject Dark/Light Toggle Button
      const themeBtn = document.createElement('button');
      themeBtn.type = 'button';
      themeBtn.className = 'notif-bell-btn';
      themeBtn.title = 'Toggle Dark / Light Mode';
      themeBtn.onclick = window.toggleTheme;
      themeBtn.innerHTML = `<svg class="svg-icon theme-toggle-icon" viewBox="0 0 24 24"></svg>`;

      navLinks.insertBefore(notifWrap, navLinks.firstChild);
      navLinks.insertBefore(themeBtn, navLinks.firstChild);
      renderNotifications();
    }

    window.applyTheme(window.getTheme());
  });
})();