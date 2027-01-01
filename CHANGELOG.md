# Changelog

All notable changes to EduPlay Studio will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/)
and this project follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

> The **1.0.0** release cycle went through the stages: `alpha → beta → rc1 → rc2 →
> **1.0.0 (official)**`. The alpha/beta/rc stages were internal testing milestones
> (never publicly released), so only the official release carries a date. Every
> feature listed under [1.0.0] has been **re-verified directly against the source
> code** of the release.

## [1.0.1] — 2026-12-12

### Added

**Exam export (.docx)**
- **Export exam** button in the editor (placed before the Export-to-web button),
  generating an exam from the standard template `docs/De_kiem_tra_mau_Toan_10.docx`:
  "ĐỀ KIỂM TRA / NĂM HỌC" header, auto-fitted images, no table borders.
- Supports all 4 question types: multiple choice · fill in the blank ·
  **multi-part True/False** (each statement gets its own True/False row) ·
  essay (questions > 100 characters).
- Always includes the **ANSWER KEY & MARKING GUIDE** for every question type;
  total score is normalized to a maximum of **100 points**.
- Math formulas converted to **OMML** (native Word equations) via
  `eduplay/core/math_omml.py` — in both the exam and the answer key.
- Loading animation while saving a project + notification when done; fixed
  importing exams containing MathType equations.

**PowerPoint add-in v1.0.25**
- Game preview right inside the **thumbnails pane** while editing.
- **Always renders** (RAM condition removed); switching slides only hides the
  overlay, returning shows it instantly without reloading; if the game was
  mid-play, it reloads exactly once to return to the start screen.
- Pre-renders the next slide in a slideshow — no waiting when switching.
- The app **installs / upgrades the add-in automatically by version** when
  EduPlay Studio opens.

### Event — Tết Đinh Mùi 2027 🏮

- **Banner hoa mai + đèn lồng** trên trang chủ app (tự vẽ, 2 bản dark/light);
  hiện trong dịp sự kiện **15/12/2026 – 28/02/2027** (Tết 06/02/2027), tự ẩn
  sau đó không cần cập nhật bản mới. Chữ banner bản địa hoá đầy đủ 5 ngôn ngữ
  (vi/en/fr/es/de) và đổi theo theme.
- **Edubot** chào Tết: lời chúc "Chúc mừng năm mới Đinh Mùi" hiện trong bubble
  chào mừng khi mở chat mới trong dịp sự kiện.
- Tiêu đề cửa sổ app đeo 🏮 trong dịp Tết.

### Fixed
- Uninstaller dialog had overlapping text (TLabel AutoSize + WordWrap).
- Machine hangs when building the MSI (Git Bash `find` in PATH); the MSI is
  now self-contained (EmbedCab).
- **AI chat (Edubot) leaked raw JSON** — occasionally the assistant printed
  the create-project payload (e.g. `{"name":"…","game_type":"…"}`) as a chat
  bubble. Both single-line and multi-line payloads (including trailing
  commas) are now detected and suppressed; the actual command still runs.
- **AI chat input overflow** — when typing several lines, the text box grew
  taller than its frame and spilled outside it; height is now synced back to
  the frame and re-measured after layout.
- **Project name parsing** — “tạo dự án mới tên Đa thức thuộc thể loại game
  AI là triệu phú” no longer names the project the whole sentence; the name
  is cut at genre markers and the game type (“triệu phú” → quiz_millionaire,
  “câu cá” → fishing) is recognized from the request.
- **Formula editor stability (Word-like)** — normalized AI input such as
  `x^(-2)`, `\frac(a)(b)`, `x^2` and empty groups (`x^{}`) to valid LaTeX;
  fixed an early-return that skipped syntax fixes for plain-ASCII text; the
  in-document formula registry is no longer wiped on every keystroke (the
  ghost-sweep now scans real image fragments), so clicking **Σ** always opens
  the inline editor; an empty formula shows a dashed placeholder box instead
  of a broken-image icon; selecting text or placing the caret right after a
  math-like run (e.g. `4/(x-1)`) converts it into a formula — like Word.
- **“Ai là triệu phú” game** — answer options now render math formulas
  (KaTeX) instead of showing raw LaTeX text; only the question was rendered
  before.

## [1.0.0] — Official release · 2026-11-21

### Included in the release (verified against the source code)

**Interface & navigation**
- Home screen: 3 action cards (Create · Edit · Play, glyphs `+`/`✎`/`▶`) +
  5 quick buttons (Create · Open recent · Import questions · Play recent project ·
  Take screenshot).
- Project browser: auto-flowing card grid, instant search, filter by template / tag /
  "recent", rename · duplicate · delete · tag.
- Play games: uses the project's `{id}_preview.html`, previewed in-app (Qt WebEngine).
- 3-panel editor with Save · Undo · Redo · Preview · Export web · Export HTML buttons.
- Two-pane topic-based Help dialog; `Ctrl+K` quick commands; `Ctrl+T` calculator.
- Template-type chooser dialog when downloading question import templates (see Question import).

**Question authoring**
- 5 question types: multiple choice · true/false · fill in the blank · matching · short
  answer (edited in the Quiz/Millionaire editor).
- Inline LaTeX math/chemistry formulas (symbol bar ∑, supersampled crisp rendering)
  **aligned to the text baseline** — consistent while typing and when displayed
  (anchored to the text baseline inside the field, not the field edge) for every
  structure: fractions, exponents/subscripts, roots, Σ/∏/∫, brackets `()[]{}|`,
  overbars/vectors. Auto-scales with the user's font chosen in Settings and with the
  machine's DPI (verified at 1.0/1.25/1.5).
- Media: attach images (file/URL) to questions; the AI finds/downloads images when allowed.
- Autosave (configurable interval) + rotating backups + auto-restore from the newest
  valid backup.
- Undo/redo: editor buttons + project-level undo/redo (multi-step snapshots).
- Duplicate question prevention (normalization + matching; `REMOVE_DUPLICATES` command).
- Game configuration: time per question, points, shuffle, explanations, exam mode,
  music... applied to new projects.
- Millionaire: 3 lifelines (50:50 · Phone-a-Friend · Ask the Audience).
- Question import: `.docx` / `.doc` / `.pdf` / `.xlsx` / `.txt` + download import templates from Settings.

**Publishing**
- Offline HTML5 single-file with all assets bundled.
- Firebase web publishing with a public link (~15-day TTL); re-exporting from the same
  machine overwrites the old link; dialog to manage published links.
- EXE/Native export: **the code exists but no UI button calls it yet**
  (`on_export_native` / `on_export_exe` are not wired up) — it is not presented
  as an export option.

**Edubot (AI)**
- EduPlay's own server (the code is not made public for security reasons) —
  no API key needed.
- **59 commands** controlling the app (full list in the system prompt) + ~30
  accepted alias variants in the dispatcher (NEW_PROJECT, PROJECT_OPEN,
  DEL_QUESTIONS, RENAME_PROJECT, SET_SCORE, PUBLISH, STATS, CLEAR_MEMORY…):
  CREATE_PROJECT, OPEN_PROJECT, LIST_PROJECTS, SEARCH_PROJECTS, GET_STATS,
  COUNT_QUESTIONS, LIST_QUESTIONS, READ_PROJECT_DETAILS, ADD_QUESTION,
  UPDATE_QUESTION, DELETE_QUESTION, DUPLICATE_QUESTION, TRANSLATE_QUESTION,
  SUMMARIZE_PROJECT, IMPORT_QUESTIONS, REMOVE_DUPLICATES, REORDER_QUESTIONS,
  SET_QUESTION_IMAGE, SET_QUESTION_IMAGE_URL, SEARCH_IMAGE, GENERATE_FROM_IMAGE,
  UPDATE_GAME_CONFIG, SET_QUESTION_TIME, SET_POINTS, ENABLE_SHUFFLE,
  DISABLE_SHUFFLE, TOGGLE_EXPLANATION, SET_EXAM_MODE, SET_MUSIC,
  DUPLICATE_PROJECT, DELETE_PROJECT, UPDATE_PROJECT, SAVE_PROJECT,
  BACKUP_PROJECT, NAVIGATE, GO_HOME, OPEN_BROWSER, OPEN_EDITOR, OPEN_SETTINGS,
  OPEN_HELP, OPEN_COMMAND_PALETTE, PREVIEW, EXPORT_HTML, EXPORT_WEB,
  TAKE_SCREENSHOT, APP_INFO, CALCULATE, WEB_SEARCH, WEB_FETCH, SET_THEME,
  SET_LANGUAGE, SET_FONT, UPDATE_TAGS, ADD_TAG, REMOVE_TAG, CLEAR_CHAT,
  RESET_MEMORY, AUTO_CREATE_FULL_PROJECT, SPLIT_DOCUMENT.
- Fallback chain when the primary server is unresponsive (actual order in code):
  Any-API → Nvidia → Gemini → Qwen-UntUrF → UncloseAI → Empero (step-by-step
  status shown in chat). The primary server rotates Groq/Gemini/Any/Nvidia keys server-side.
- `AUTO_CREATE_FULL_PROJECT`: create project + generate questions + (optionally) attach images.
- WEB_SEARCH / WEB_FETCH; with 25+ sources the system automatically upgrades to Groq Compound.
- Vision: describe an image → generate questions from it.
- Translate questions (default target `en`, set via payload) · summarize projects.
- Two-tier memory (`eduplay/core/memory_manager.py`): long-term (user portrait
  ≤ 800 chars) + session (last 5 user messages), summarized when the app
  closes, stored in `%APPDATA%\EduPlayStudio\ai_memory.json`, `RESET_MEMORY` command.
- Automatic cooldown when sending too fast / repeating.
- Model override via the `GROQ_MODEL` environment variable.

**Experience, effects & accessibility**
- Shared effect library (`eduplay/ui/motion.py`, `eduplay/ui/visuals.py`):
  fade transitions between screens; light fades for editor tab/page switches; cards
  ripple up when entering a screen; hover glow + 5px lift; dialogs (Settings, Command
  Palette, Create project) open with fade + slight lift; toasts/notifications slide + fade.
- App intro: logo scales gently 94%→100%, background fades in, gradient typewriter
  title, scrolling credits with edge masking; replayable.
- "AI is working" effects: 3-dot bubble + status line for every phase
  (connecting to the server, reading attachments, thinking, trying models, executing commands, translation,
  summarization, image analysis) — **no junk messages mid-work**; the bubble only
  closes when the AI is truly done.
- Test AI Server in Settings: runs in the background (thread), "Checking..." button with
  animated dots, i18n in 5 languages.
- App-wide font: family + size chosen in *Settings → Editor* applies to all text
  (UI, chat, status bubbles, coach marks, preview, the content field,
  including newly added answer/matching rows).
- Dark/light theme; 5 UI languages (Vietnamese/English/French/Spanish/German).
- Accessibility: UI font scale (%), high contrast, reduced motion (disables animations app-wide).
- Voice input (SpeechRecognition) + read-aloud responses (Google TTS).
- Update check from GitHub Releases (`eduplay/core/update_checker.py`).
- System tray + Windows notifications.
- Coach-mark onboarding for each screen + a "what's new" section after startup.

**Data & safety**
- Rotating backups + automatic restore; project undo/redo.
- Diagnostics: `%LOCALAPPDATA%\EduPlayStudio\logs\crash.log` + `run.log`
  (Temp fallback); `[AI-STEP]` logs for the AI flow.
- Packaging: Nuitka + Cython build, Inno Setup installer (EN/VI; desktopicon /
  `.eduplay` fileassoc / addtopath / firewall; selective clean uninstall of
  `Documents\EduPlay` folders).

### Added
- **"New chat" button (✚) on the chat header**: starts a new conversation —
  the app SAVES the previous conversation's MEMORY first (summarizes the session into
  long-term memory, exactly like closing the app) before clearing the dialogue; if busy,
  it asks you to wait, so no data is lost. Tooltips in 5 languages.
- **Clear Edubot permissions**: granted full permission to control the app and read
  any in-app data when needed (questions, answers, explanations, images, game
  configuration, projects, memory) — without asking; proactively uses read commands
  (LIST_QUESTIONS / READ_PROJECT_DETAILS / GET_STATS) when it needs real content.
- **Analyze before acting**: Edubot analyzes the request first (goal → affected
  targets → command sequence needed → ask back if information is missing) before
  executing, works sequentially, and the final result clearly summarizes what was done.

### Fixed
- **Edubot "unresponsive"** (real cause, diagnosed 2026-11-29):
  (1) the system prompt was ~4,900 tokens + ~1,200-token answers = right at Groq LIGHT's
  8,000 TPM cap → 1-2 messages/minute triggered 429s, burning through all 5 rotating keys;
  (2) the client fallback chain contained dead providers (Qwen-UntUrF closed to beta, UncloseAI
  404, Empero 404, the Nvidia models `gemma-4-31b-it` and `deepseek-v4-pro-0813`
  past their 410 lifecycle) — every minor primary failure burned ~60s of silence. Fixes:
  compressed the prompt ~25% (4,900 → ~3,700 tokens, keeping all 59 commands + button-location
  knowledge), switched to living Nvidia models (`gemma-3-12b-it`,
  `nemotron-3-nano-omni-30b-a3b-reasoning`), added a **circuit breaker** (dead providers
  are skipped for 10 minutes instead of burning time each attempt), **background warm-up**
  pinging the Render server at app open / when reopening chat after ≥9 minutes idle, clear
  status when retrying ("Slow connection, retrying 2/3…" instead of silence) and a
  **countdown timer (Xs)** on the status bubble. The server gateway also needed a redeploy
  to fix the Nvidia model mapping server-side.
- **Edubot operating on the wrong project**: `ProjectManager.load_project()` had the side
  effect of assigning "the current project" — any code reading a different project (list,
  details, publishing…) dragged "the current project" along, so AI-added/edited questions
  landed in the previous or first project. `load_project` is now a pure read; "the current
  project" only changes when opening/saving in the editor (the source of truth is what is
  displayed in the editor). All content commands apply to the OPEN project; if none is open,
  Edubot asks before acting.
- **Raw JSON leaked into the Edubot chat**: the `TOOL: {.*?}` display-cleaning regex stopped at
  the first `}` — options containing LaTeX braces (`x^{1/2}`, `e^{x}…`) truncated the command,
  leaking the tail (`correct_answer`, `explanation`…) into the chat bubble. Replaced with a
  balanced-brace matcher (respecting strings + escapes).
- **Small formulas stretched into distortion**: formulas naturally smaller than 26×26 (x², 2³,
  empty templates…) were force-fitted to a minimum size then Qt-scaled to the full cell →
  distorted/empty squares. Now natural sizes are used; the 26×26 placeholder cell is only for
  freshly inserted Σ templates.
- **Formulas and () [] {} brackets hanging above the line**: the under-baseline space was
  computed as `max(tree depth, descent)` — which only coincidentally matched fractions; now it
  follows Qt's AlignBottom root rule:
  `reserve = max(tree depth, text ascent − 2×descent)`.
- **Formula input frame misaligned in 3 ways**: (1) anchored to the field's bottom instead of the
  TEXT baseline (QLineEdit centers text); (2) bracket/overbar/Σ nodes were not recognized
  → fell back to the old center alignment; (3) 2px offset of the dashed empty-cell frame. The frame
  now measures the REAL baseline from the layout every time — correct on every machine/DPI.
- **User font size overridden by theme QSS**: `QWidget { font-size: 14px }` beats
  `setFont` → the size chosen in Settings never actually applied to the content field with a theme
  enabled. The font is now injected into the widget's own stylesheet (highest priority).
- **First-time flow hidden in the second instance**: the shared SettingsManager cache kept a stale
  "file existed on load" flag — the second instance saw the file CREATED by the first but still
  reported it as missing. The disk is now re-checked on cache hits.
- Settings font never applied: a title/language update block was pasted into
  `_apply_global_accessibility_font` and always raised `NameError` (extracted into
  `_refresh_language_ui_after_settings()`).
- Chat status bubble never appeared: `set_status` used an undefined `_app_family` → `NameError` every time.
- Ghost cards were not removed from the layout when re-rendering the project grid.
- A 1000px window now fits all 3 cards side by side (responsive threshold 820px); cards no longer
  grow taller one after another (`_sync_card_heights`).
- Qt 6.11: the `QScrollArea` stylesheet must be set directly on the viewport.
- Font tofu boxes in chat: ①②③/1️⃣ normalized to ASCII `1.`.

### Notes
- PowerPoint add-ins may require activated Office + restarting PowerPoint.
- Web links expire after ~15 days; re-exporting from the same machine overwrites the old link.
- EXE/Native export exists in code but is not exposed in the UI (see Publishing).
