# Security Policy (EduPlay Studio 1.0.0)

This document explains how to report security vulnerabilities related to EduPlay Studio.

## Scope

- Source code in this repository
- Installers and binaries built from this repository

## Secret management

- Do not commit API keys or tokens into the repository.
- EduPlay Studio talks to its own AI gateway (OpenAI-compatible, deployed on
  Render at `https://eduplay-ai.onrender.com`) and registers the device automatically — **no API key is required
  to run the app**. Optional fallback AI providers are built into
  `eduplay/core/ai_service.py`.
- Optional user-entered keys (OpenAI / Gemini, in *Cài đặt → AI*) are stored
  locally in `Documents\EduPlay\Settings`. Device tokens live in
  `ai_proxy_token.txt` there.
- AI memory (user profile + last 5 session messages) lives in
  `%APPDATA%\EduPlayStudio\ai_memory.json` — delete it (or send `RESET_MEMORY`
  in chat) to reset; it contains no credentials.
- Logs live in `%LOCALAPPDATA%\EduPlayStudio\logs` — `crash.log`, `run.log`,
  `faulthandler.log` (fallback to the system Temp folder if those cannot be
  written). When sharing logs/screenshots, remove/obfuscate any secrets.

## Reporting a vulnerability

Please do not publicly disclose vulnerabilities before contacting the maintainers.

- Email: support@eduplay-studio.io.vn

Include:
- OS + Python version
- EduPlay Studio version (1.0.0)
- Reproduction steps
- Any relevant logs (without secrets)
