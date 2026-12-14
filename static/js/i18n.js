(function () {
  const dict = {
    ar: {
      // Navbar
      nav_dashboard: 'Dashboard',
      nav_arena: 'Arena',
      nav_tricks: 'كراسة التريكات',
      nav_pdf: 'الكتاب PDF',
      nav_logout: 'خروج',
      lang_btn_label: 'EN',

      // Index / Login
      login_subtitle: 'سجل بياناتك للدخول إلى لوحة التحكم وبدء مسار التدريب',
      login_name_ph: 'أدخل اسم الطالب (مثال: عمرو أحمد)',
      login_enter_btn: 'دخول المنصة',
      login_guest_btn: 'الدخول السريع كزائر (Guest Mode)',

      // Dashboard
      dash_welcome: 'مرحباً،',
      dash_subtitle: 'مسارك التكيفي جاهز على Rating 800. اختر وجهتك التالية من مركز التحكم بالأسفل لبدء التدريب أو إدارة كتاب المسابقة.',
      dash_hub_title: 'مركز التحكم — اختر وجهتك الآن',
      dash_card1_title: 'غرفة التدريب والتنفيذ (Coding Arena)',
      dash_card1_desc: 'ابدأ حل المسائل المناسبة لمستواك مع محرر C++17 و Python 3، مساعد الذكاء الاصطناعي بدون حرق الحل، واختبارات Edge Cases الفورية.',
      dash_card1_btn: 'الدخول إلى Arena',
      dash_card2_title: 'كراسة التريكات وكتاب المسابقة (PDF)',
      dash_card2_desc: 'سجّل ملاحظاتك وأخطاءك الشائعة في سطر واحد، انسخ قوالب الأكواد الجاهزة، واطبع ملف PDF منسق لدخول مسابقة ECPC/ICPC.',
      dash_card2_btn: 'فتح الكراسة وتصدير PDF',
      dash_card3_title: 'المسار العلاجي ونقاط الضعف',
      dash_card3_desc: 'تم رصد حاجة لتحسين التعامل مع Time Complexity O(N^2). تدرب على مسألة موجهة لتجاوز نقطة الضعف.',
      dash_card3_btn: 'بدء التمرين العلاجي',
      dash_kpi1_label: 'التقييم الحالي (Current Rating)',
      dash_kpi1_sub: '+50 نقطة خلال الجلسات الأخيرة',
      dash_kpi2_label: 'المسائل المحلولة (Solved)',
      dash_kpi2_sub: 'نسبة القبول من المحاولة الأولى: 72%',
      dash_kpi3_label: 'أبرز نقطة ضعف مرصودة',
      dash_kpi3_sub: 'الحل المقترح: Hash Map O(N)',
      dash_kpi4_label: 'ملاحظات كراسة المسابقة',
      dash_kpi4_sub: 'جاهزة للطباعة بصيغة PDF',
      dash_chart1: 'منحنى تطور التقييم في مسار BATU',
      dash_chart2: 'تحليل المهارات ونقاط القوة',
      dash_roadmap_title: 'خارطة الصعود التكيفية (Adaptive Progression Roadmap)',

      // Arena
      arena_path_title: 'مسار التدريب الحالي',
      arena_path_level: 'Rating 800 — المستوى الأول',
      arena_path_focus: 'التركيز: الحلقات، الشروط، المصفوفات',
      arena_soon_title: 'وحدات قيد التطوير',
      arena_soon_1: 'محاكي المسابقة (5-Hour Contest)',
      arena_soon_2: 'تكوين الفرق الذكي (Team Matcher)',
      arena_soon_3: 'سبورة الرسم (Graph Visualizer)',
      arena_soon_4: 'ربط Codeforces & VJudge',
      arena_stmt_label: 'البيان:',
      arena_stmt_body: 'بالنظر إلى مصفوفة من الأعداد الصحيحة nums وعدد صحيح target، أعد فهارس العنصرين اللذين مجموعهما يساوي target.',
      arena_stmt_note: 'يمكنك افتراض أن كل مدخل سيكون له حل وحيد بالضبط، ولا يمكنك استخدام نفس العنصر مرتين.',
      arena_in_fmt: 'تنسيق المدخلات (Input)',
      arena_out_fmt: 'تنسيق المخرجات (Output)',
      arena_copy_sample: 'نسخ المدخل النموذجي',
      arena_ai_breakdown: 'فصصلي المسألة',
      arena_ai_edge: 'اختبرني بـ Edge Cases',
      arena_ai_explain: 'اشرحلي غلطتي',
      arena_clear_btn: 'مسح المحرر',
      arena_run_btn: 'تشغيل الكود',
      arena_submit_btn: 'تسليم الحل',
      arena_tab_results: 'مخرجات المصحح الآلي',
      arena_tab_edge: 'اختبارات Edge Cases',
      arena_console_idle: 'المصحح في الخلفية يتفاعل مع كتابتك — اكتب حلك واضغط "تشغيل الكود"...',
      arena_edge_idle: 'نتائج اختبارات الحالات الحدية ستظهر هنا...',
      drawer_title: 'كراسة التريكات والملخص',
      drawer_close: 'إغلاق',
      drawer_ph: 'سجل فكرة أو تركة جديدة في سطر...',
      drawer_save: 'حفظ في الكراسة',
      drawer_open_full: 'فتح صفحة الكتاب الكاملة وتصدير PDF',

      // Notebook
      nb_title: 'حقيبة المتسابق وكراسة الأخطاء (ICPC Reference Builder)',
      nb_subtitle: 'سجل التركة في سطر واحد بعد كل مسألة، واطبع كراستك وأكوادك الجاهزة في ملف PDF رسمي لدخول مسابقة ECPC/ICPC.',
      nb_export_btn: 'تحميل كتاب المسابقة (PDF)',
      nb_add_title: 'سجل التركة في سطر',
      nb_prob_ph: 'اسم المسألة (مثال: Two Sum)',
      nb_tag_ph: 'نوع الخطأ (مثال: Integer Overflow / Off-by-one)',
      nb_trick_ph: 'التركة في سطر: استخدم long long لو الضرب يعدي 10^9',
      nb_add_btn: 'إضافة للكراسة',
      nb_saved_title: 'ملاحظاتي المحفوظة',
      nb_tpl_title: 'قوالب الأكواد الجاهزة (Team Reference)',
      nb_copy_btn: 'نسخ'
    },
    en: {
      // Navbar
      nav_dashboard: 'Dashboard',
      nav_arena: 'Arena',
      nav_tricks: 'Tricks Notes',
      nav_pdf: 'PDF Book',
      nav_logout: 'Logout',
      lang_btn_label: 'عربي',

      // Index / Login
      login_subtitle: 'Enter your details to access the dashboard and start adaptive training',
      login_name_ph: 'Enter student name (e.g. Amr Ahmed)',
      login_enter_btn: 'Enter Platform',
      login_guest_btn: 'Quick Access as Guest',

      // Dashboard
      dash_welcome: 'Welcome,',
      dash_subtitle: 'Your adaptive track is active at Rating 800. Choose your next workspace module below to train or build your contest reference book.',
      dash_hub_title: 'Command Hub — Choose Your Workspace',
      dash_card1_title: 'Coding & Execution Arena',
      dash_card1_desc: 'Solve problems matched to your rating with a C++17 & Python 3 editor, spoiler-free AI mentor, and instant edge-case checks.',
      dash_card1_btn: 'Launch Arena',
      dash_card2_title: 'Tricks Notebook & Contest PDF',
      dash_card2_desc: 'Log key takeaways in one line, copy verified competitive templates, and export a print-ready PDF for ECPC/ICPC.',
      dash_card2_btn: 'Open Notebook & Export PDF',
      dash_card3_title: 'Adaptive Remediation Track',
      dash_card3_desc: 'Detected recurring Time Complexity O(N^2) bottlenecks. Practice targeted drills to overcome this weakness.',
      dash_card3_btn: 'Start Remediation Drill',
      dash_kpi1_label: 'Current Rating',
      dash_kpi1_sub: '+50 points in recent sessions',
      dash_kpi2_label: 'Problems Solved',
      dash_kpi2_sub: 'First-attempt acceptance rate: 72%',
      dash_kpi3_label: 'Top Detected Weakness',
      dash_kpi3_sub: 'Recommended fix: Hash Map O(N)',
      dash_kpi4_label: 'Contest Notebook Notes',
      dash_kpi4_sub: 'Ready for PDF export',
      dash_chart1: 'BATU Rating Progression Curve',
      dash_chart2: 'Skills & Weakness Radar',
      dash_roadmap_title: 'Adaptive Progression Roadmap',

      // Arena
      arena_path_title: 'Current Training Path',
      arena_path_level: 'Rating 800 — Level 01',
      arena_path_focus: 'Focus: Loops, Conditionals, Arrays',
      arena_soon_title: 'Upcoming Modules',
      arena_soon_1: '5-Hour Contest Simulator',
      arena_soon_2: 'Smart Team Matcher',
      arena_soon_3: 'Graph & Array Visualizer',
      arena_soon_4: 'Codeforces & VJudge Sync',
      arena_stmt_label: 'Statement:',
      arena_stmt_body: 'Given an array of integers nums and an integer target, return the indices of the two numbers such that they add up to target.',
      arena_stmt_note: 'You may assume that each input would have exactly one solution, and you may not use the same element twice.',
      arena_in_fmt: 'Input Format',
      arena_out_fmt: 'Output Format',
      arena_copy_sample: 'Copy Sample Input',
      arena_ai_breakdown: 'Break Down Problem',
      arena_ai_edge: 'Test Edge Cases',
      arena_ai_explain: 'Explain My Error',
      arena_clear_btn: 'Clear Editor',
      arena_run_btn: 'Run Code',
      arena_submit_btn: 'Submit Solution',
      arena_tab_results: 'Judge Output',
      arena_tab_edge: 'Edge Cases Output',
      arena_console_idle: 'Background judge ready — write your solution and click "Run Code"...',
      arena_edge_idle: 'Edge case test outputs will appear here...',
      drawer_title: 'Tricks & Summary Drawer',
      drawer_close: 'Close',
      drawer_ph: 'Log a new trick or takeaway in one line...',
      drawer_save: 'Save to Notebook',
      drawer_open_full: 'Open Full Reference & Export PDF',

      // Notebook
      nb_title: 'Competitor Reference & Pitfalls Notebook (ICPC Builder)',
      nb_subtitle: 'Log one-line takeaways after each problem and export your notes and templates into an official PDF for ECPC/ICPC.',
      nb_export_btn: 'Download Contest Book (PDF)',
      nb_add_title: 'Log a One-Line Takeaway',
      nb_prob_ph: 'Problem name (e.g. Two Sum)',
      nb_tag_ph: 'Error type (e.g. Integer Overflow / Off-by-one)',
      nb_trick_ph: 'One-line trick: Use long long when products exceed 10^9',
      nb_add_btn: 'Add to Notebook',
      nb_saved_title: 'Saved Notes',
      nb_tpl_title: 'Verified Code Templates (Team Reference)',
      nb_copy_btn: 'Copy'
    }
  };

  window.getCurrentLang = function () {
    return localStorage.getItem('algocraft_lang') || 'ar';
  };

  window.applyLanguage = function (lang) {
    const activeLang = lang === 'en' ? 'en' : 'ar';
    localStorage.setItem('algocraft_lang', activeLang);
    document.documentElement.lang = activeLang;
    document.documentElement.dir = activeLang === 'ar' ? 'rtl' : 'ltr';

    const strings = dict[activeLang];
    document.querySelectorAll('[data-i18n]').forEach((el) => {
      const key = el.getAttribute('data-i18n');
      if (strings[key]) el.textContent = strings[key];
    });

    document.querySelectorAll('[data-i18n-ph]').forEach((el) => {
      const key = el.getAttribute('data-i18n-ph');
      if (strings[key]) el.setAttribute('placeholder', strings[key]);
    });

    document.querySelectorAll('.lang-switch-label').forEach((el) => {
      el.textContent = strings.lang_btn_label;
    });
  };

  window.toggleLanguage = function () {
    const next = window.getCurrentLang() === 'ar' ? 'en' : 'ar';
    window.applyLanguage(next);
  };

  document.addEventListener('DOMContentLoaded', () => {
    window.applyLanguage(window.getCurrentLang());
  });
})();