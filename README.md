<div align="center">

# 🎮 EduPlay Studio

### Learning-game creation platform · AI-powered · Offline-first

<p>
  <img src="https://img.shields.io/badge/version-1.0.1-6366F1?style=for-the-badge&labelColor=1E1B4B" alt="version"/>
  <img src="https://img.shields.io/badge/platform-Windows_10%2F11-0078D4?style=for-the-badge&logo=windows&logoColor=white" alt="windows"/>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="python"/>
  <img src="https://img.shields.io/badge/license-PolyForm_NC-0EA5E9?style=for-the-badge" alt="license"/>
</p>

<p>
  <a href="https://github.com/Tan0807-creat3/EduPlay-Studio"><img src="https://img.shields.io/github/stars/Tan0807-creat3/EduPlay-Studio?style=social" alt="stars"/></a>
  <a href="INSTALLATION.md"><img src="https://img.shields.io/badge/docs-guide-10B981?style=flat-square" alt="docs"/></a>
  <a href="SECURITY.md"><img src="https://img.shields.io/badge/security-policy-EF4444?style=flat-square" alt="security"/></a>
  <a href="https://www.bestpractices.dev/projects/18090"><img src="https://www.bestpractices.dev/projects/18090/badge" alt="OpenSSF Best Practices"/></a>
</p>

> *Turn teaching ideas into interactive games in minutes — no coding required.*

[🚀 Get started](#-quick-install) · [📖 Documentation](#-documentation) · [🗺️ Roadmap](ROADMAP.md) · [💬 Contribute](CONTRIBUTING.md)

</div>

---

## ✨ Why EduPlay Studio?

<table>
<tr>
<td width="33%" align="center">

### 🤖 AI Teaching Assistant
**Edubot** generates questions, answers & suggestions through EduPlay's own AI server — no API key needed. Understands **59 commands** that control the app

</td>
<td width="33%" align="center">

### 🎨 No code required
Template-based editing · Instant preview · Export to HTML5 or a web link

</td>
<td width="33%" align="center">

### 🔌 PowerPoint Native
Embed games directly into slides, run offline with WebView2

</td>
</tr>
<tr>
<td align="center">

### 📦 100% Offline
Self-contained HTML5 games (single file), play without internet

</td>
<td align="center">

### 🧩 3 game templates
Classic quiz · Fish Catching · Who Wants to Be a Millionaire (3 lifelines)

</td>
<td align="center">

### 🪟 Windows optimized
Inno Setup installer (EN/VI) · Auto update check from GitHub · Clean uninstall

</td>
</tr>
</table>

---

## 🧩 Full feature list

> The list below documents **the complete capabilities of version 1.0.1**
> (exam export, PowerPoint add-in and all 1.0.0 features, plus the bug-fix
> round documented in [CHANGELOG](CHANGELOG.md)).

### 🏠 Interface & Navigation

| Feature | Details |
|:---|:---|
| **Home screen** | 3 action cards (Create · Edit · Play) with `+`/`✎`/`▶` glyphs; hover lifts 5px with a colored glow; 5 quick buttons: Create · Open recent · Import questions · Play recent project · Take screenshot (minimizes the app then opens Snipping Tool, Win+Shift+S style) |
| **Project browser** | Card grid auto-flows by width; instant search, filter by template / tag / "recent"; cards ripple in when entering the screen; rename · duplicate · delete · tag |
| **Play games** | Pick a project → automatically uses `{id}_preview.html`; preview inside the app with Qt WebEngine |
| **Editor** | 3 panels: question list · content editing · preview; buttons Save · Undo · Redo · Preview · Export web · Export HTML · **Export exam (.docx)** |
| **Transitions & intro** | Smooth fades between screens; app intro: logo scales in + gradient title typewriter + scrolling credits (replayable) |
| **Edubot chat** | Messages appear with a light animation; "AI is working" bubble with 3 dots; per-step status lines (authenticating device → thinking → trying model → executing command); read aloud (Google TTS); voice input; **New chat** button (✚) in the header — saves the previous conversation memory like closing the app, then starts a new session |
| **Help** | Two-pane dialog (table of contents + content) by topic, in 5 languages; `Ctrl+K` quick commands; `Ctrl+T` calculator |

### ✍️ Question Editor

| Feature | Details |
|:---|:---|
| **5 question types** | Multiple choice · True/False · Fill in the blank · Matching · Short answer (edited in the Quiz/Millionaire editor) |
| **Math/Chemistry formulas** | Insert inline LaTeX via the symbol bar (∑), crisp supersampled rendering aligned to the text baseline, in-place editing with structure frames (fractions, exponents/subscripts, roots, Σ/∏/∫, brackets, overbar) — auto-scales with each machine's font & DPI |
| **Media** | Attach images to questions (file or URL), the AI can find/download images when allowed; media is stored per project |
| **Undo/Redo** | Editor buttons + project-level undo/redo (multi-step snapshots) |
| **Autosave + Backup** | Configurable autosave interval; every save writes a **rotating backup**; corrupted files are auto-restored from the newest valid backup |
| **Duplicate prevention** | Normalization & matching when adding/editing; `REMOVE_DUPLICATES` command via AI |
| **Game configuration** | Time per question, points, shuffle, explanations, exam mode, music... applied to new projects |
| **Question import** | `.docx` / `.doc` / `.pdf` / `.xlsx` / `.txt` + download import templates from Settings |
| **Publishing** | Offline HTML5 single-file (bundles all assets) · Export web via Firebase (public link ~15 days, re-export overwrites) · Manage published links in-app · **Export exam as Word (.docx)** following the standard template (multiple choice · fill in the blank · multi-part True/False · essay) with an **ANSWER KEY & MARKING GUIDE**, math formulas as OMML, total score normalized to max 100 |
| **Lifelines** | Millionaire has 3 lifelines: 50:50 · Phone-a-Friend · Ask the Audience |

### 🤖 Edubot (AI)

| Feature | Details |
|:---|:---|
| **59 app-control commands** | (plus ~30 accepted alias variants such as NEW_PROJECT, DEL_QUESTIONS, STATS…) CREATE_PROJECT · ADD_QUESTION · UPDATE_QUESTION · DELETE_QUESTION · DUPLICATE_QUESTION · SET_QUESTION_IMAGE · SEARCH_IMAGE · UPDATE_GAME_CONFIG · SET_QUESTION_TIME · SET_POINTS · ENABLE_SHUFFLE · SET_EXAM_MODE · SET_MUSIC · NAVIGATE · PREVIEW · EXPORT_HTML · EXPORT_WEB · SET_THEME · SET_LANGUAGE · SET_FONT · CALCULATE · TAKE_SCREENSHOT · WEB_SEARCH · WEB_FETCH · CLEAR_CHAT · RESET_MEMORY · AUTO_CREATE_FULL_PROJECT · SPLIT_DOCUMENT... (full list of 59 commands in the system prompt) |
| **Auto-create projects** | `AUTO_CREATE_FULL_PROJECT`: create project + generate questions + (optionally) attach images + publish |
| **Web research** | WEB_SEARCH / WEB_FETCH; when many sources are needed (25+ pages) the system automatically upgrades to Groq Compound |
| **Vision** | Send an image → describe → auto-generate questions from the image |
| **Translate & summarize** | Translate questions (target: en by default, set via command) · summarize projects |
| **Two-tier memory** | Long-term (user portrait ≤ 800 chars) + session (last 5 user messages); summarized when the app closes; separate file `%APPDATA%\EduPlayStudio\ai_memory.json`; `RESET_MEMORY` command |
| **Abuse prevention** | Automatic cooldown when sending too fast / repeating |
| **Working effects** | 3-dot bubble + status line for **every** phase — no junk messages mid-work, only the final result becomes a message |
| **AI fallback chain** | The EduPlay server (Render) is primary (server rotates Groq → Gemini → Any-API → Nvidia keys) → if the server is unresponsive, the app tries in order: Any-API → Nvidia → Gemini → Qwen-UntUrF → UncloseAI → Empero (step-by-step status shown in chat) |

### 🎨 Experience & Accessibility

| Feature | Details |
|:---|:---|
| **Dark / Light theme** | Instant switch in Settings |
| **5 languages** | Vietnamese · English · Français · Español · Deutsch (each project stores its own language, published games follow it) |
| **App-wide font** | Pick family + size in *Settings → Editor* — applies to **all text** in the app |
| **Accessibility** | UI font scale (%) · High contrast · Reduced motion (disables animations app-wide) |
| **Update check** | Checks GitHub Releases for new versions, asks before downloading |
| **System tray** | Tray icon + Windows notifications |

### 🗄️ Data & Safety

| Feature | Details |
|:---|:---|
| **Rotating backup** | Snapshot on every save; auto-restore from the newest valid backup if the file is corrupted |
| **Project undo/redo** | Multi-step, including after backup restore |
| **Published links manager** | Dialog lists links published from this machine; re-exporting on the same machine overwrites the old link |
| **Crash diagnostics** | `%LOCALAPPDATA%\EduPlayStudio\logs\crash.log` + `run.log` (falls back to Temp if not writable); system notifications on errors |
| **AI step logs** | `[AI-STEP]` printed to console/log for tracing the processing flow |

---

## 📑 Table of contents

- [✨ Why EduPlay Studio?](#-why-eduplay-studio)
- [🧩 Full feature list](#-full-feature-list)
- [🖼️ Interface](#️-interface)
- [⚡ Quick install](#-quick-install)
- [🧠 AI connection (Edubot)](#-ai-connection-edubot)
- [🔌 PowerPoint integration](#-powerpoint-integration)
- [📤 Publishing](#-publishing)
- [🏗️ Project architecture](#️-project-architecture)
- [📖 Documentation](#-documentation)
- [🤝 Contributing](#-contributing)
- [📄 License](#-license)

---

## 🖼️ Interface

<div align="center">

| Studio — Editor | Preview | PowerPoint Add-in |
|:---:|:---:|:---:|
| *Author questions, media, logic* | *Instant game preview* | *EduPlay tab on the Ribbon* |
| `eduplay_studio/` | `WebEngine Preview` | `VSTO / COM Add-in` |

> 💡 *Tip: In the editor, press **Preview** to try the whole lesson; `Ctrl+K` for quick commands, `Ctrl+T` for the calculator.*

</div>

---

## ⚡ Quick install

### System requirements

| Component | Requirement |
|:---|:---|
| **OS** | Windows 10 / 11 (64-bit, build ≥ 17763) |
| **Python** | 3.10+ (3.12 recommended) |
| **RAM / Disk** | ≥ 4 GB RAM · ≥ 1 GB free |
| **PowerPoint** | 2016+ (activated) — optional, for the Add-in |
| **WebView2** | Evergreen Runtime — for the COM Add-in |
| **Microphone** | Optional — for voice input in chat |

### ▶️ Option 1: Run from source (for developers)

```powershell
# 1. Create a virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run (no extra configuration needed)
python eduplay_studio\app.py
```

> [!TIP]
> Use `requirements.lock` if you want strictly pinned dependency versions.

### 📦 Option 2: Windows installer (end users)

Download the latest installer from [GitHub Releases](https://github.com/Tan0807-creat3/EduPlay-Studio/releases):

```powershell
# Build the standalone bundle
.\build_release.bat        # → dist\EduPlayStudio\EduPlayStudio.exe

# Package the installer
.\build_installer.bat      # → installer\EduPlay-Studio-Setup.exe
```

See [**INSTALLATION.md**](INSTALLATION.md) for details.

---

## 🧠 AI connection (Edubot)

**The code is not made public for security reasons.** EduPlay's own AI server is
not published in this repository. You can deploy your own OpenAI-compatible
server and enter its Base URL in *Settings → AI*, or use your own API key.

| Variable | Required | Default | Description |
|:---|:---:|:---|:---|
| — | ❌ | *(empty)* | Base URL of your self-hosted OpenAI-compatible server |
| `GROQ_MODEL` | — | default light model | Override the model if needed |

```powershell
# Only if you want to pin the model
$env:GROQ_MODEL="openai/gpt-oss-20b"
```

In **Settings → AI**:
- **Test AI Server** — checks the server, runs in the background with a "Checking..." effect (UI never freezes)
- *Allow AI to browse the internet* — enables WEB_SEARCH / WEB_FETCH
- *Allow downloading images and attaching them to questions* — the AI attaches images automatically

While the AI works, every phase has in-chat effects (3-dot bubble + status line)
and **no** junk messages in between — only the final result becomes a message. If
the primary server is unresponsive, the app tries the fallback chain in order
(Any-API → Nvidia → Gemini → Qwen-UntUrF → UncloseAI → Empero) and shows the
step-by-step status.

AI memory (user portrait + last 5 messages per session) lives at
`%APPDATA%\EduPlayStudio\ai_memory.json` — delete the file (or type
`RESET_MEMORY` in chat) to start fresh.

> [!CAUTION]
> OpenAI/Gemini keys (if you enter them yourself in Settings) are stored locally. **Do not** commit them to git, and mask keys when sharing logs/screenshots.

---

## 🔌 PowerPoint integration

<div align="center">

```mermaid
flowchart LR
    A[EduPlay Studio] -->|Export single-file HTML| B[Import into PPT]
    B -->|GZip + CustomXMLParts| C[(.pptx file)]
    C -->|Slideshow| D[WebView2 Overlay]
    D -->|Interaction| E[Students play right on the slide]
```

</div>

**Steps:**

1. Open **EduPlay Studio → Settings → Add-ins → Install / Repair Add-in**
2. Accept the **UAC** prompt (admin rights)
3. **Restart PowerPoint**
4. On the Ribbon find the **EduPlay** tab (or `Add-ins` if Office groups it)

<details>
<summary>🛠️ Add-in not showing? Troubleshooting</summary>

- Make sure Office is **activated** (unactivated Office hides Add-ins).
- Go to `File → Options → Add-ins → COM Add-ins → Go...` and check whether `EduPlay` is ticked.
- The COM Add-in requires the **WebView2 Evergreen Runtime**.
- Re-run `Install / Repair Add-in` in Studio with admin rights.

</details>

Detailed docs: see the `ppt_vsto_addin/` and `ppt_com_addin/` modules in the full source distribution.

---

## 📤 Publishing

| Format | Description | Where it runs |
|:---|:---|:---|
| **🌐 HTML5 (orange button)** | Offline bundle: a single `.html` file with all assets | Browser, Zalo/Email, USB, PowerPoint |
| **🔗 Web link (green button)** | Publishes to Firebase, returns a public play link (~15 days) | Browser, LMS — students need internet |

> All resources (images, sounds, fonts) are **bundled** — send one file and it runs.
> EXE/Native export **has no UI button yet** (the code exists; `on_export_native`/
> `on_export_exe` is not wired to any button), so the docs do not cover it.

---

## 🏗️ Project architecture

```
EDUPLAY-OFFLINE/
├── eduplay_studio/          # Main application (PySide6)
│   ├── app.py               # Entry point
│   ├── eduplay/
│   │   ├── core/            # project_manager, export/import, ai_service,
│   │   │                    # memory_manager, update_checker, i18n,
│   │   │                    # settings, math_render, ppt_vsto_addin_service
│   │   ├── ui/              # screens (home/browser/player/editor...),
│   │   │                    # widgets (chat, settings, center panel, math...),
│   │   │                    # motion.py + visuals.py (shared effects)
│   │   └── resources/       # QSS themes, i18n (5 languages), icons, fonts,
│   │                        # game HTML runtime, VSTO MSI
│   └── tests/               # Unit tests (PySide6 offscreen)
```

**Core technologies:** `PySide6` · `Qt WebEngine` · `Nuitka + Cython` · `Inno Setup` · `VSTO / COM + WebView2` · Self-registering AI server (OpenAI-compatible, Render) + multi-vendor fallback chain

---

## 📖 Documentation

| Document | Description |
|:---|:---|
| [📥 INSTALLATION.md](INSTALLATION.md) | Detailed installation & build guide |
| [🗺️ ROADMAP.md](ROADMAP.md) | Roadmap for upcoming versions |
| [🔒 SECURITY.md](SECURITY.md) | Security policy & vulnerability reporting |
| [📜 TERMS OF USE.md](TERMS%20OF%20USE.md) | Terms of use |
| [🙏 ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md) | Credits & inspiration |
| [📝 CHANGELOG.md](CHANGELOG.md) | Version history (alpha → beta → rc → official) |

> 📖 Detailed usage docs live **inside the app**: click the **?** button at the top-right (the *Help* section), or press `Ctrl+K` and type "help".

---

## 🤝 Contributing

EduPlay is an education project — every contribution (code, docs, design, feedback) is valuable!

- Read [CONTRIBUTING.md](CONTRIBUTING.md) for the workflow, branch & commit conventions.
- Your ideas will be credited in the **Contribution Notes** of the next release.

> [!NOTE]
> Contribution branches are treated as *idea proposals* — the core team will review & refine them to fit the shared direction.

---

## 📄 License

Licensed under the **PolyForm Noncommercial License 1.0.0** — see [LICENSE](LICENSE).

- ✅ Personal, educational, research and non-profit use
- ❌ Commercial use without an agreement

---

<div align="center">

**Built with ❤️ for education**

*Scratch · GDevelop · Wordwall · Kahoot — the great sources of inspiration*

[⬆ Back to top](#-eduplay-studio)

</div>
