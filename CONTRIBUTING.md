<div align="center">

# 🤝 Contributing to EduPlay Studio

### Every contribution — code, documentation, or a small suggestion — is deeply valued

<p>
  <img src="https://img.shields.io/badge/contributions-welcome-10B981?style=for-the-badge" alt="welcome"/>
  <img src="https://img.shields.io/badge/style-conventional_commits-FE5196?style=flat-square" alt="commits"/>
  <img src="https://img.shields.io/badge/license-PolyForm_NC-0EA5E9?style=flat-square" alt="license"/>
</p>

[💡 Ideas](https://github.com/Tan0807-creat3/EduPlay-Studio/issues) · [🐛 Report a bug](https://github.com/Tan0807-creat3/EduPlay-Studio/issues/new) · [⬅ Back to README](README.md)

</div>

---

> **EduPlay spirit:** Clarity over flash · Educational value comes first · Long-term sustainability.
>
> The source is shared under **PolyForm Noncommercial 1.0.0** — see [`LICENSE`](LICENSE).
> Branches you submit are treated as **idea proposals**; the core team reviews, refines, and merges them into official releases according to the shared direction.
> Your name will be credited in the **Contribution Notes** of the next release & on the credits page.

---

## 📑 Table of contents

- [🔗 Project links](#-project-links)
- [🌱 Ways to contribute](#-ways-to-contribute)
- [🔄 Contribution workflow](#-contribution-workflow)
- [🌿 Branch conventions](#-branch-conventions)
- [📝 Commit conventions](#-commit-conventions)
- [🎨 Code style](#-code-style)
- [🧪 Running tests](#-running-tests)
- [🌐 Languages](#-languages)
- [✅ Pre-PR checklist](#-pre-pr-checklist)

---

## 🔗 Project links

| Channel | Link |
|:---|:---|
| **Repository** | `https://github.com/Tan0807-creat3/EduPlay-Studio` *(set the correct URL for your distribution)* |
| **Issues** | [Open a new issue](https://github.com/Tan0807-creat3/EduPlay-Studio/issues/new) |
| **Pull Requests** | [PR list](https://github.com/Tan0807-creat3/EduPlay-Studio/pulls) |

---

## 🌱 Ways to contribute

### 👥 No coding needed

| What you can do | Value |
|:---|:---|
| Answer questions and join discussions in Issues | Helps the community learn from each other |
| Reproduce bugs on your machine & confirm them | Helps devs reproduce issues quickly |
| Ask clarifying questions on vague issues | Makes specs clearer |
| Suggest better wording, variable names, UX flows | Improves the teacher/student experience |
| Give feedback from the **teacher's / learner's** perspective | Keeps the project aligned with its educational goals |

> 💬 *Clear communication is as valuable as clean code.*

### 💻 Contributing code

Start small, stay focused. Browse by label:

| Label | Meaning | Link |
|:---|:---|:---|
| `good first issue` | Newcomer-friendly tasks | [View](https://github.com/Tan0807-creat3/EduPlay-Studio/issues?q=is%3Aopen+label%3A%22good+first+issue%22) |
| `help wanted` | Needs assistance | [View](https://github.com/Tan0807-creat3/EduPlay-Studio/issues?q=is%3Aopen+label%3A%22help+wanted%22) |
| `bug` | Priority fixes | [View](https://github.com/Tan0807-creat3/EduPlay-Studio/issues?q=is%3Aopen+label%3Abug) |
| `enhancement` | Big features & improvements | [View](https://github.com/Tan0807-creat3/EduPlay-Studio/issues?q=is%3Aopen+label%3Aenhancement) |

---

## 🔄 Contribution workflow

```mermaid
flowchart LR
    A[1. Pick / create an Issue] --> B[2. Fork & branch from dev]
    B --> C[3. Code & commit]
    C --> D[4. Open a Pull Request]
    D --> E[5. Review & refine]
    E --> F[6. Credited in Release Notes]
```

**Details:**

1. **Tie it to an Issue** — every contribution should link to an Issue (existing or newly created).
2. **Fork** the repository → create a new branch from `dev`.
3. **Code** following the style of the module you touch.
4. **Commit** using Conventional Commits (see below).
5. **Open a PR** with a clear description: *the problem — the solution — how it was tested*.
6. Wait for review. The core team may adjust things to fit the shared direction.

> [!IMPORTANT]
> - Prefer **readability** over **clever tricks**.
> - Avoid adding unnecessary dependencies.
> - Every change should carry **educational** value.

---

## 🌿 Branch conventions

### Long-lived branches

| Branch | Role |
|:---|:---|
| `main` | Stable, release-ready |
| `dev` | Main development branch |
| `test` | Testing before merging into `main` |

### Temporary branches

| Prefix | Used for | Example |
|:---|:---|:---|
| `feature/` | New features | `feature/interactive-quiz` |
| `bugfix/` | Regular fixes | `bugfix/score-calculation` |
| `hotfix/` | Urgent fixes | `hotfix/crash-on-export` |
| `docs/` | Documentation-only changes | `docs/setup-guide` |
| `experimental/` | Trying out ideas | `experimental/ai-hint-v2` |
| `wip/` | Work in progress | `wip/editor-undo` |
| `merging/` | Resolving conflicts | `merging/dev-into-feature` |

**Naming rules:**

- Use `/` or `-` as separators
- Start with a category (`feature`, `bugfix`, ...)
- Avoid purely numeric names
- Short and descriptive

---

## 📝 Commit conventions

Follow **[Conventional Commits](https://www.conventionalcommits.org/)**.

| Type | Meaning |
|:---|:---|
| `feat:` | New feature |
| `fix:` | Bug fix |
| `docs:` | Documentation |
| `style:` | Formatting, no logic change |
| `refactor:` | Restructuring |
| `perf:` | Performance |
| `test:` | Adding/updating tests |
| `chore:` | Maintenance |
| `ci:` | CI/CD |
| `build:` | Build system / dependencies |

**Rules:**

- Messages in **lowercase**
- Breaking changes: add `!` or a `BREAKING CHANGE:` footer

```bash
feat(game): add interactive quiz mode
fix(ui): prevent button overlap on small screens
docs(readme): improve installation steps
```

---

## 🎨 Code style

> *This repository is not just software — it is also a **learning resource**.*

**Priorities:**

- 📖 **Readable** — meaningful variable/function names, clear flow
- 🪶 **Simple** — avoid deep nesting and confusing shortcuts
- 💬 **Commented** for non-obvious logic
- 🧩 **Small functions & files** — each unit does one thing

Follow the existing style of the module you are modifying. When in doubt, choose the **clearest** approach.

---

## 🧪 Running tests

This repo does not use `pytest` — it uses the standard library's `unittest`.

```powershell
cd eduplay_studio

# Full suite
python -m unittest discover -s tests -t tests -p "test_*.py"

# One relevant group
python -m unittest tests.test_crash_safety tests.test_session6_features
```

| Test group | Coverage |
|:---|:---|
| `test_crash_safety.py` | Qt exception handling, crash logs, safe Tk splash on exit |
| `test_help_truthfulness.py` | In-app help must match the code (shortcuts, buttons, input formats) |
| `test_session6_features.py` | Help dialog, links, undo/redo |
| `test_export_css_balance.py` | Balanced `{}` in QSS |

> ⚠️ If you change button labels, shortcuts, import/export formats or link expiry →
> `test_help_truthfulness.py` will **fail** on purpose: update both the docs and the code so they match.

## 🌐 Languages

Every user-facing string must exist in all **5 languages**: `vi`, `en`, `fr`, `es`, `de`
(`eduplay_studio/eduplay/resources/i18n/*.json`).

Help content lives in the `help.sections.*.content` keys as HTML. Rules when writing:

- **Don't hardcode colors** — use the `{{fg}}`, `{{muted}}`, `{{surface_ok}}`,
  `{{accent}}`… tokens. The runtime replaces them with the correct colors for light/dark theme.
- **Don't use rare emoji** — stick to emoji available in Segoe UI Emoji on Windows,
  otherwise they render as empty boxes (e.g. `🛟` U+1F6DF has failed before).
- Don't write empty headings like *"Section 1 — Introduction"* — help content should read like documentation, not a changelog.

After bulk-editing content, re-run the scripts:

```powershell
python eduplay_studio\scripts\fix_help_accuracy.py     # fixes claims that contradict the code
python eduplay_studio\scripts\refresh_help_content.py  # cleans boilerplate + color tokens
```

---

## ✅ Pre-PR checklist

- [ ] Linked to an Issue
- [ ] Branch created from `dev`, named per convention
- [ ] Commits follow Conventional Commits, lowercase
- [ ] Ran `python -m unittest discover -s tests -t tests -p "test_*.py"` and all tests pass
- [ ] New strings exist in all 5 languages
- [ ] If labels/shortcuts/features changed: update i18n and `README.md`/`INSTALLATION.md`
- [ ] Manually tested (`python eduplay_studio/app.py`)
- [ ] No unnecessary dependencies added
- [ ] Docs updated if UX/API changed
- [ ] PR description is clear: *why — what — how tested*

---

<div align="center">

### Thank you for helping build EduPlay Studio 💙

*New here? This is a safe place to start.*
*Experienced? Your guidance is precious.*
*Passionate about education? Your contribution makes a difference.*

[⬆ Back to top](#-contributing-to-eduplay-studio)

</div>
