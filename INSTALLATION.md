<div align="center">

# 📥 Installation Guide

### EduPlay Studio 1.0.0 (official release) · Windows 10/11

<p>
  <img src="https://img.shields.io/badge/Windows-0078D4?style=for-the-badge&logo=windows&logoColor=white" alt="windows"/>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="python"/>
  <img src="https://img.shields.io/badge/Build-Nuitka%20%2B%20Cython-43A047?style=for-the-badge" alt="build"/>
</p>

[⬅ Back to README](README.md) · [🛡️ Security](SECURITY.md)

</div>

---

## 📑 Table of contents

1. [System requirements](#-1-system-requirements)
2. [Install from source](#-2-install-from-source-windows)
3. [AI connection (no key needed)](#-3-ai-connection-no-key-needed)
4. [PowerPoint add-in](#-4-powerpoint-add-in)
5. [Building a release](#-5-building-a-release--installer)
6. [Uninstalling](#-6-uninstalling)
7. [Common troubleshooting](#-7-common-troubleshooting)

---

## 🖥️ 1. System requirements

| Component | Minimum | Recommended |
|:---|:---|:---|
| **OS** | Windows 10 64-bit (17763+) | Windows 11 22H2+ |
| **CPU / RAM** | Dual-core · 4 GB | Quad-core · 8 GB+ |
| **Disk** | 1 GB free | 5 GB (with projects & exports) |
| **Python** | 3.10 | **3.12** (tested) |
| **PowerPoint** | 2016+ (optional) | Microsoft 365 (activated) |
| **WebView2** | Evergreen Runtime (for the COM Add-in) | Latest |
| **Microphone** | Optional — for voice input in chat | — |

> [!NOTE]
> EduPlay Studio **only supports Windows** in version 1.0.0. macOS/Linux are untested.

---

## 📦 2. Install from source (Windows)

### Step 1 — Prepare

```powershell
# Check Python
python --version   # must be ≥ 3.10
pip --version
```

> [!TIP]
> Use **Windows Terminal** or **PowerShell 7+** to render Vietnamese text & emoji correctly.

### Step 2 — Create a virtual environment

```powershell
# From the project root (EDUPLAY-OFFLINE)
python -m venv venv

# Activate
.\venv\Scripts\Activate.ps1          # PowerShell
# or
.\venv\Scripts\activate.bat          # CMD
```

You should see the `(venv)` prefix at the start of your prompt — that means the virtual environment is active.

### Step 3 — Install dependencies

```powershell
pip install --upgrade pip
pip install -r requirements.txt      # primary install
# or the strictly pinned versions:
pip install -r requirements.lock
```

| File | When to use |
|:---|:---|
| `requirements.txt` | Flexible install, pulls the newest compatible versions |
| `requirements.lock` | **Reproducible** install — pins the exact tested versions |

### Step 4 — Run the application

```powershell
python eduplay_studio\app.py
```

🎉 The **EduPlay Studio** window opens. Everything works offline right away —
no AI configuration needed beforehand (see section 3).

---

## 🤖 3. AI connection (no key needed)

| Item | Required | Default |
|:---|:---:|:---|
| AI server | ❌ | The code is not made public for security reasons. |
| `GROQ_MODEL` (only to change the model) | ❌ | `openai/gpt-oss-20b` |

EduPlay's own AI server is not published in this repository. You can enter your
own OpenAI-compatible server's Base URL in *Settings → AI*, or use your own
API key.

```powershell
# Only if you want to pin the model
$env:GROQ_MODEL="openai/gpt-oss-20b"
python eduplay_studio\app.py
```

In **Settings → AI** you can:
- Enable *Allow AI to browse the internet* (WEB_SEARCH / WEB_FETCH) and *Allow
  downloading images and attaching them to questions*.
- Press **Test AI Server** — a quick check with a "Checking..." effect that never
  freezes the window (the request runs in the background).

The EduPlay server (Render) is primary (the server rotates Groq/Gemini/Any-API/Nvidia
keys server-side). If the primary is unresponsive, the app tries the fallback chain in
the exact order implemented in code: Any-API → Nvidia → Gemini → Qwen-UntUrF →
UncloseAI → Empero — step-by-step status is shown in chat.

While Edubot works, every phase has in-chat effects (3-dot bubble + status line:
*authenticating device → thinking → trying model → executing command*) and no junk
messages — only the final result becomes a message.

AI memory (user portrait + last 5 messages per session) lives at
`%APPDATA%\EduPlayStudio\ai_memory.json` — delete the file (or type `RESET_MEMORY`
in chat) to start fresh.

<details>
<summary>🔐 Security notes</summary>

- OpenAI/Gemini keys entered by you are stored **locally**, never committed to git.
- When sharing logs/screenshots, **mask the keys**.
- Device registration token lives at `Documents\EduPlay\Settings\ai_proxy_token.txt`.

</details>

---

## 🔌 4. PowerPoint add-in

### Automatic (recommended)

1. Open **EduPlay Studio → ⚙️ Settings → Add-ins → Install / Repair Add-in**
2. Accept the **UAC** prompt (allow device changes)
3. **Restart PowerPoint**
4. Look for the **EduPlay** tab on the Ribbon (if not visible → check `Add-ins`)

### Manual (for IT / computer-lab deployments)

| Add-in type | File | Requirements |
|:---|:---|:---|
| **VSTO (MSI)** | `eduplay/resources/vsto_addin/EduPlayPowerPointAddin.msi` | VSTO Runtime, activated Office |
| **COM (x64)** | Build `Release\|x64` from `ppt_com_addin/EduPlayPowerPointAddin.sln` | .NET 4.8, WebView2 |

Registry keys registered by the COM Add-in:

```
HKCU\Software\Microsoft\Office\PowerPoint\Addins\EduPlay.PowerPointAddin.Connect
  LoadBehavior = 3 (DWORD)
  FriendlyName = EduPlay
  Description  = EduPlay PowerPoint Add-in
```

> [!IMPORTANT]
> **Unactivated** Office may hide all Add-ins. Activate Office first.

---

## 🏗️ 5. Building a release + installer

### 5.1 Portable build (Nuitka + Cython)

```powershell
.\build_release.bat
```

- Requires: **Visual Studio Build Tools** → the **Desktop development with C++** workload + Windows SDK.
- Isolated workspace: `build_nuitka/` (keeps the source tree clean).
- Result: `dist\EduPlayStudio\EduPlayStudio.exe` + libraries (not onefile-packaged to keep Qt WebEngine stable).

### 5.2 Installer packaging (Inno Setup 6)

```powershell
.\build_installer.bat
# → installer\EduPlay-Studio-v1.0.0-Setup.exe
```

| Installer option | Description |
|:---|:---|
| `desktopicon` | Create a Desktop shortcut |
| `fileassoc` | Associate `.eduplay` with Studio |
| `addtopath` | Add to PATH |
| `firewall` | Add a Windows Firewall rule |

> [!TIP]
> The `setup.iss` script is preconfigured for **EN/VI**, auto-detects old versions (Upgrade vs Clean Install) and cleans caches on uninstall.

---

## 🧹 6. Uninstalling

Open **Windows Settings → Apps → EduPlay Studio → Uninstall**.

The uninstaller asks twice:

1. **Delete settings/cache?** → `Documents\EduPlay\PublishCache`, `%LOCALAPPDATA%\EduPlayStudio` (including `logs\`), ...
2. **Delete projects?** → `Documents\EduPlay\Projects` & `Exports`

> ⚠️ `Documents\EduPlay\Settings` (containing `ai_proxy_token`) is **only deleted when you choose a clean uninstall (both = Yes)** — the app then also sends a server command to delete the device key, so a reinstall issues a new one.

---

## 🛠️ 7. Common troubleshooting

<details>
<summary>❌ <code>python</code> not recognized / pip errors</summary>

- Install Python from https://www.python.org — tick **Add python.exe to PATH**.
- Try `py --version` instead of `python`.
- Run PowerShell **without admin rights** when creating the venv.

</details>

<details>
<summary>❌ Edubot not responding</summary>

- Check your internet connection (Edubot is the **only** feature that needs Internet).
- On first use the server may be waking up — wait a few seconds and send again.
- Watch the status line in chat (each phase: authentication, thinking, model, execution
  has its own effect).
- Press **Test AI Server** in **Settings → AI** for a quick check.
- Restart the app to register the device again.
- Deep tracing: `[AI-STEP]` logs in `%LOCALAPPDATA%\EduPlayStudio\logs\run.log`.
- All other features (question editing, HTML export, web publishing) work normally.

</details>

<details>
<summary>❌ Nuitka build reports a missing compiler</summary>

- Install **Visual Studio Build Tools 2022** + **Desktop development with C++**.
- Install the latest **Windows SDK**.
- Run `build_release.bat` from the **x64 Native Tools Command Prompt** if it still fails.

</details>

<details>
<summary>❌ PowerPoint does not show the Add-in</summary>

- Office must be **activated**.
- Check `File → Options → Add-ins → COM Add-ins → Go...` — tick `EduPlay`.
- Install the **WebView2 Evergreen Runtime** (COM Add-in).
- Re-run **Install / Repair Add-in** in Studio with **Run as Administrator**.

</details>

<details>
<summary>❌ Antivirus blocks <code>EduPlayStudio.exe</code></summary>

- This is a false positive caused by Nuitka. Add the `dist\EduPlayStudio` folder to the **Exclusions** of Windows Defender / your AV.
- Or rebuild on a clean machine.

</details>

---

<div align="center">

Need more help? → click the **?** button in the app (the *Help* section) · [SECURITY.md](SECURITY.md) · ✉️ support@eduplay-studio.io.vn

[⬆ Back to top](#-installation-guide)

</div>
