<div align="center">

# 🎮 EduPlay Studio

### Nền tảng tạo game học tập · AI-powered · Offline-first

<p>
  <img src="https://img.shields.io/badge/version-1.0.0-6366F1?style=for-the-badge&labelColor=1E1B4B" alt="version"/>
  <img src="https://img.shields.io/badge/platform-Windows_10%2F11-0078D4?style=for-the-badge&logo=windows&logoColor=white" alt="windows"/>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="python"/>
  <img src="https://img.shields.io/badge/license-PolyForm_NC-0EA5E9?style=for-the-badge" alt="license"/>
</p>

<p>
  <a href="https://github.com/Tan0807-creat3/EduPlay-Studio"><img src="https://img.shields.io/github/stars/Tan0807-creat3/EduPlay-Studio?style=social" alt="stars"/></a>
  <a href="INSTALLATION.md"><img src="https://img.shields.io/badge/docs-hướng_dẫn-10B981?style=flat-square" alt="docs"/></a>
  <a href="SECURITY.md"><img src="https://img.shields.io/badge/security-policy-EF4444?style=flat-square" alt="security"/></a>
</p>

> *Biến ý tưởng dạy học thành game tương tác chỉ trong vài phút — không cần biết code.*

[🚀 Bắt đầu ngay](#-cai-dat-nhanh) · [📖 Tài liệu](#-tai-lieu) · [🗺️ Lộ trình](ROADMAP.md) · [💬 Đóng góp](CONTRIBUTING.md)

</div>

---

## ✨ Vì sao chọn EduPlay Studio?

<table>
<tr>
<td width="33%" align="center">

### 🤖 AI Trợ giảng
**Edubot** tự sinh câu hỏi, đáp án & gợi ý qua máy chủ AI của EduPlay — không cần API key. Hiểu **59 lệnh** điều khiển app

</td>
<td width="33%" align="center">

### 🎨 Không cần code
Soạn theo mẫu sẵn · Xem trước tức thì · Xuất HTML5 hoặc link web

</td>
<td width="33%" align="center">

### 🔌 PowerPoint Native
Nhúng game trực tiếp vào slide, chạy offline với WebView2

</td>
</tr>
<tr>
<td align="center">

### 📦 Offline 100%
Game HTML5 tự chứa (single-file), chạy không cần mạng

</td>
<td align="center">

### 🧩 3 mẫu game
Trắc nghiệm cổ điển · Bắt cá · Ai là triệu phú (3 quyền cứu trợ)

</td>
<td align="center">

### 🪟 Windows tối ưu
Installer Inno Setup (EN/VI) · Tự kiểm tra cập nhật từ GitHub · Gỡ sạch

</td>
</tr>
</table>

---

## 🧩 Tính năng đầy đủ

> Danh sách dưới đây kê khai **toàn bộ năng lực hiện tại của app bản 1.0.0 (chính thức)**.

### 🏠 Giao diện & Điều hướng

| Tính năng | Chi tiết |
|:---|:---|
| **Trang chủ** | 3 thẻ hành động (Tạo mới · Chỉnh sửa · Chơi) với glyph `+`/`✎`/`▶`; hover nổi lên 5px với quầng sáng màu; 5 nút nhanh: Tạo mới · Mở gần đây · Import câu hỏi · Chơi dự án gần đây · Chụp ảnh màn hình (thu nhỏ app rồi mở Snipping Tool kiểu Win+Shift+S) |
| **Duyệt dự án** | Lưới thẻ dự án tự xếp cột theo bề rộng; tìm kiếm tức thì, lọc theo mẫu / tag / "gần đây"; thẻ hiện lên rợp sóng khi vào màn; đổi tên · nhân bản · xóa · gắn tag |
| **Chơi game** | Chọn dự án → tự dùng `{id}_preview.html`; xem trước ngay trong app bằng Qt WebEngine |
| **Màn soạn** | 3 panel: danh sách câu hỏi · soạn nội dung · xem trước; nút Lưu · Hoàn tác · Làm lại · Xem trước · Xuất web · Xuất HTML · **Xuất đề thi (.docx)** |
| **Chuyển cảnh & intro** | Fade mượt khi đổi màn; intro mở app: logo nở nhẹ + tiêu đề gradient gõ chữ + danh đề ghi công cuộn (chạy lại được) |
| **Chat Edubot** | Tin nhắn nổi lên nhẹ; bong "AI đang làm việc" 3 chấm; gạch trạng thái từng bước (xác thực thiết bị → suy nghĩ → thử model → thực thi lệnh); đọc to phản hồi (Google TTS); nhập bằng giọng nói; nút **Đoạn chat mới** (✚) trên header — lưu bộ nhớ cuộc trò chuyện trước như khi tắt app rồi bắt đầu phiên mới |
| **Trợ giúp** | Dialog 2 khung (mục lục + nội dung) theo chủ đề, 5 ngôn ngữ; `Ctrl+K` mở lệnh nhanh; `Ctrl+T` máy tính |

### ✍️ Soạn câu hỏi (Editor)

| Tính năng | Chi tiết |
|:---|:---|
| **5 dạng câu hỏi** | Trắc nghiệm · Đúng/Sai · Điền chỗ trống · Ghép cặp · Trả lời ngắn (soạn trong editor Quiz/Millionaire) |
| **Công thức Toán/Hóa** | Chèn LaTeX inline qua thanh ký hiệu (∑), render ảnh nét (supersample) đúng baseline dòng chữ, sửa tại chỗ với khung cấu trúc (phân số, mũ/chỉ số, căn, Σ/∏/∫, ngoặc, gạch trên) — tự co giãn theo font & DPI của từng máy |
| **Media** | Gắn ảnh vào câu hỏi (file hoặc URL), AI tự tìm/tải ảnh khi được phép; media lưu theo dự án |
| **Undo/Redo** | Nút trên editor + undo/redo ở mức dự án (snapshot nhiều bước) |
| **Tự lưu + Backup** | Khoảng cách tự lưu cấu hình được; mỗi lần lưu ghi **backup xoay vòng**; file hỏng tự khôi phục từ backup hợp lệ mới nhất |
| **Chống trùng câu hỏi** | Chuẩn hóa & so khớp khi thêm/sửa; lệnh `REMOVE_DUPLICATES` qua AI |
| **Cấu hình trò chơi** | Thời gian/câu, điểm, trộn câu, giải thích, chế độ thi, nhạc... áp dụng cho bài tạo mới |
| **Nhập câu hỏi** | `.docx` / `.doc` / `.pdf` / `.xlsx` / `.txt` + tải mẫu nhập từ Cài đặt |
| **Xuất bản** | HTML5 single-file offline (bundle toàn bộ assets) · Xuất web Firebase (link công khai ~15 ngày, xuất lại ghi đè) · Quản lý link đã xuất trong app · **Xuất đề thi Word (.docx)** theo mẫu chuẩn (trắc nghiệm · điền từ · Đúng/Sai nhiều ý · tự luận) kèm **PHẦN ĐÁP ÁN VÀ HƯỚNG DẪN CHẤM**, công thức toán dạng OMML, tổng điểm chuẩn hoá tối đa 100 |
| **Thử nghiệm đáp án** | Millionaire có 3 quyền cứu trợ: 50:50 · Gọi điện · Hỏi khán giả |

### 🤖 Edubot (AI)

| Tính năng | Chi tiết |
|:---|:---|
| **59 lệnh điều khiển app** | (cộng ~30 biến thể bí danh được chấp nhận như NEW_PROJECT, DEL_QUESTIONS, STATS…) CREATE_PROJECT · ADD_QUESTION · UPDATE_QUESTION · DELETE_QUESTION · DUPLICATE_QUESTION · SET_QUESTION_IMAGE · SEARCH_IMAGE · UPDATE_GAME_CONFIG · SET_QUESTION_TIME · SET_POINTS · ENABLE_SHUFFLE · SET_EXAM_MODE · SET_MUSIC · NAVIGATE · PREVIEW · EXPORT_HTML · EXPORT_WEB · SET_THEME · SET_LANGUAGE · SET_FONT · CALCULATE · TAKE_SCREENSHOT · WEB_SEARCH · WEB_FETCH · CLEAR_CHAT · RESET_MEMORY · AUTO_CREATE_FULL_PROJECT · SPLIT_DOCUMENT... (danh sách đầy đủ 59 lệnh trong prompt hệ thống) |
| **Tự tạo dự án** | `AUTO_CREATE_FULL_PROJECT`: tạo dự án + sinh câu hỏi + (tùy chọn) gắn ảnh + xuất bản |
| **Nghiên cứu web** | WEB_SEARCH / WEB_FETCH; cần nhiều nguồn (25+ trang) hệ thống tự nâng lên Groq Compound |
| **Vision** | Gửi ảnh → mô tả → tự tạo câu hỏi từ ảnh |
| **Dịch & tóm tắt** | Dịch câu hỏi (target: en mặc định, đặt qua lệnh) · tóm tắt dự án |
| **Bộ nhớ 2 tầng** | Long-term (chân dung người dùng ≤ 800 ký tự) + session (5 tin người dùng gần nhất); tổng kết khi đóng app; file riêng `%APPDATA%\EduPlayStudio\ai_memory.json`; lệnh `RESET_MEMORY` |
| **Chống lạm dụng** | Cooldown tự động khi gửi quá nhanh/lặp lại |
| **Hiệu ứng khi làm việc** | Bong 3 chấm + gạch trạng thái cho **mọi** pha — không sinh tin nhắn rác giữa chừng, chỉ kết quả cuối thành tin nhắn |
| **Chuỗi dự phòng AI** | Máy chủ EduPlay (Render) là chính (server tự xoay key Groq → Gemini → Any-API → Nvidia) → nếu server không phản hồi, app tự thử tuần tự: Any-API → Nvidia → Gemini → Qwen-UntUrF → UncloseAI → Empero (trạng thái từng bước hiện trong chat) |

### 🎨 Trải nghiệm & Trợ năng

| Tính năng | Chi tiết |
|:---|:---|
| **Dark / Light theme** | Đổi tức thì trong Cài đặt |
| **5 ngôn ngữ** | Tiếng Việt · English · Français · Español · Deutsch (dự án ghi ngôn ngữ riêng, game xuất bản theo ngôn ngữ đó) |
| **Font toàn app** | Chọn họ + cỡ trong *Cài đặt → Trình chỉnh sửa* — áp cho **mọi chữ** trong app |
| **Trợ năng** | Cỡ chữ UI (%) · Tương phản cao · Giảm chuyển động (tắt animation toàn app) |
| **Tự kiểm tra cập nhật** | Kiểm tra bản mới từ GitHub Releases, hỏi trước khi tải |
| **System tray** | Biểu tượng khay hệ thống + thông báo Windows |

### 🗄️ Dữ liệu & An toàn

| Tính năng | Chi tiết |
|:---|:---|
| **Backup xoay vòng** | Mỗi lần lưu ghi snapshot; tự khôi phục từ backup mới nhất hợp lệ khi file hỏng |
| **Undo/redo dự án** | Nhiều bước, cả sau khi khôi phục backup |
| **Quản lý link xuất bản** | Dialog liệt kê link máy này đã xuất; xuất lại cùng máy ghi đè link cũ |
| **Chẩn đoán lỗi** | `%LOCALAPPDATA%\EduPlayStudio\logs\crash.log` + `run.log` (fallback vào Temp nếu không ghi được); thông báo hệ thống khi lỗi |
| **Nhật ký AI từng bước** | `[AI-STEP]` in console/log để truy vết luồng xử lý |

---

## 📑 Mục lục

- [✨ Vì sao chọn EduPlay Studio?](#-vi-sao-chon-eduplay-studio)
- [🧩 Tính năng đầy đủ](#-tinh-nang-day-du)
- [🖼️ Giao diện](#️-giao-dien)
- [⚡ Cài đặt nhanh](#-cai-dat-nhanh)
- [🧠 Kết nối AI (Edubot)](#-ket-noi-ai-edubot)
- [🔌 Tích hợp PowerPoint](#-tich-hop-powerpoint)
- [📤 Xuất bản](#-xuat-ban)
- [🏗️ Kiến trúc dự án](#️-kien-truc-du-an)
- [📖 Tài liệu](#-tai-lieu)
- [🤝 Đóng góp](#-dong-gop)
- [📄 Giấy phép](#-giay-phep)

---

## 🖼️ Giao diện

<div align="center">

| Studio — Trình chỉnh sửa | Xem trước (Preview) | PowerPoint Add-in |
|:---:|:---:|:---:|
| *Soạn câu hỏi, media, logic* | *Chạy thử game tức thì* | *Nút EduPlay trên Ribbon* |
| `eduplay_studio/` | `WebEngine Preview` | `VSTO / COM Add-in` |

> 💡 *Mẹo: Trong màn hình soạn, bấm **Xem trước** để chơi thử cả bài; `Ctrl+K` tìm nhanh lệnh, `Ctrl+T` máy tính.*

</div>

---

## ⚡ Cài đặt nhanh

### Yêu cầu hệ thống

| Thành phần | Yêu cầu |
|:---|:---|
| **HĐH** | Windows 10 / 11 (64-bit, build ≥ 17763) |
| **Python** | 3.10+ (khuyến nghị 3.12) |
| **RAM / Ổ cứng** | ≥ 4 GB RAM · ≥ 1 GB trống |
| **PowerPoint** | 2016+ (đã kích hoạt) — tùy chọn, cho Add-in |
| **WebView2** | Evergreen Runtime — cho COM Add-in |
| **Microphone** | Tùy chọn — cho nhập giọng nói trong chat |

### ▶️ Cách 1: Chạy từ mã nguồn (dành cho dev)

```powershell
# 1. Tạo môi trường ảo
python -m venv venv
.\venv\Scripts\Activate.ps1

# 2. Cài phụ thuộc
pip install -r requirements.txt

# 3. Chạy (không cần cấu hình gì thêm)
python eduplay_studio\app.py
```

> [!TIP]
> Dùng `requirements.lock` nếu muốn phiên bản phụ thuộc khóa chặt chẽ.

### 📦 Cách 2: Bộ cài Windows (người dùng cuối)

```powershell
# Build bản portable
.\build_release.bat        # → dist\EduPlayStudio\EduPlayStudio.exe

# Đóng gói installer
.\build_installer.bat      # → installer\EduPlay-Studio-Setup.exe
```

Chi tiết xem [**INSTALLATION.md**](INSTALLATION.md).

---

## 🧠 Kết nối AI (Edubot)

**The code is not made public for security reasons.** Máy chủ AI riêng của
EduPlay không được công bố trong mã nguồn này. Bạn có thể tự triển khai một
server OpenAI-compatible và điền Base URL trong *Cài đặt → AI*, hoặc dùng
API key riêng của mình.

| Tên biến | Bắt buộc | Mặc định | Mô tả |
|:---|:---:|:---|:---|
| — | ❌ | *(trống)* | Base URL server OpenAI-compatible tự triển khai |
| `GROQ_MODEL` | — | model nhẹ mặc định | Ghi đè model khi cần |

```powershell
# Chỉ khi muốn ghim model
$env:GROQ_MODEL="openai/gpt-oss-20b"
```

Trong **Cài đặt → AI**:
- **Test AI Server** — kiểm tra máy chủ, chạy nền với hiệu ứng "Đang kiểm tra..." (UI không treo)
- *Cho phép AI tra cứu internet* — bật WEB_SEARCH / WEB_FETCH
- *Cho phép tải ảnh về và gán vào câu hỏi* — AI tự gắn ảnh

Khi AI làm việc, mọi pha đều có hiệu ứng trong chat (bong 3 chấm + gạch trạng
thái) và **không** sinh tin nhắn rác giữa chừng — chỉ kết quả cuối mới thành tin
nhắn. Máy chủ chính không phản hồi thì app tự thử chuỗi dự phòng theo thứ tự
(Any-API → Nvidia → Gemini → Qwen-UntUrF → UncloseAI → Empero) và hiện trạng
thái từng bước.

Bộ nhớ AI (chân dung người dùng + 5 tin gần nhất mỗi phiên) nằm ở
`%APPDATA%\EduPlayStudio\ai_memory.json` — xóa file (hoặc gõ `RESET_MEMORY`
trong chat) để bắt đầu lại từ đầu.

> [!CAUTION]
> Key OpenAI/Gemini (nếu bạn tự nhập trong Cài đặt) được lưu cục bộ. **Không** commit lên git, và hãy che key khi gửi log/ảnh.

---

## 🔌 Tích hợp PowerPoint

<div align="center">

```mermaid
flowchart LR
    A[EduPlay Studio] -->|Xuất HTML single-file| B[Import vào PPT]
    B -->|GZip + CustomXMLParts| C[(File .pptx)]
    C -->|Trình chiếu| D[WebView2 Overlay]
    D -->|Tương tác| E[Học sinh chơi ngay trên slide]
```

</div>

**Các bước:**

1. Mở **EduPlay Studio → Cài đặt → Tiện ích bổ sung → Cài / Sửa Add-in**
2. Chấp nhận hộp thoại **UAC** (quyền Admin)
3. **Khởi động lại PowerPoint**
4. Trên Ribbon tìm tab **EduPlay** (hoặc `Add-ins` nếu Office gom nhóm)

<details>
<summary>🛠️ Gỡ rối Add-in không hiện?</summary>

- Kiểm tra Office đã **kích hoạt** (Office chưa active sẽ ẩn Add-in).
- Vào `Tệp → Tùy chọn → Add-ins → COM Add-ins → Đi...` xem `EduPlay` có được tick không.
- Với COM Add-in cần **WebView2 Runtime Evergreen** đã cài.
- Chạy lại `Cài / Sửa Add-in` trong Studio với quyền Admin.

</details>

Tài liệu chi tiết: [`ppt_vsto_addin/README.md`](ppt_vsto_addin/README.md) · [`ppt_com_addin/README.md`](ppt_com_addin/README.md)

---

## 📤 Xuất bản

| Định dạng | Mô tả | Chạy ở đâu |
|:---|:---|:---|
| **🌐 HTML5 (nút cam)** | Gói offline: 1 file `.html` chứa toàn bộ assets | Trình duyệt, Zalo/Email, USB, PowerPoint |
| **🔗 Link web (nút xanh)** | Xuất lên Firebase, nhận link chơi công khai (~15 ngày) | Trình duyệt, LMS — học sinh cần mạng |

> Tất cả tài nguyên (ảnh, âm thanh, font) được **bundle** — gửi 1 file là chạy.
> Xuất EXE/Native **chưa có nút trên giao diện** (code có, hàm `on_export_native`/
> `on_export_exe` chưa được gắn vào nút nào), nên tài liệu không hướng dẫn dùng.

---

## 🏗️ Kiến trúc dự án

```
EDUPLAY-OFFLINE/
├── eduplay_studio/          # Ứng dụng chính (PySide6)
│   ├── app.py               # Entry point
│   ├── eduplay/
│   │   ├── core/            # project_manager, export/import, ai_service,
│   │   │                    # memory_manager, update_checker, i18n,
│   │   │                    # settings, math_render, ppt_vsto_addin_service
│   │   ├── ui/              # screens (home/browser/player/editor...),
│   │   │                    # widgets (chat, settings, center panel, math...),
│   │   │                    # motion.py + visuals.py (hiệu ứng dùng chung)
│   │   └── resources/       # QSS themes, i18n (5 ngôn ngữ), icons, fonts,
│   │                        # game HTML runtime, VSTO MSI
│   └── tests/               # Unit tests (PySide6 offscreen)
```

**Công nghệ chính:** `PySide6` · `Qt WebEngine` · `Nuitka + Cython` · `Inno Setup` · `VSTO / COM + WebView2` · Máy chủ AI tự đăng ký thiết bị (OpenAI-compatible, Render) + chuỗi dự phòng đa nhà cung cấp

---

## 📖 Tài liệu

| Tài liệu | Mô tả |
|:---|:---|
| [📥 INSTALLATION.md](INSTALLATION.md) | Hướng dẫn cài đặt & build chi tiết |
| [🗺️ ROADMAP.md](ROADMAP.md) | Lộ trình các phiên bản kế tiếp |
| [🔒 SECURITY.md](SECURITY.md) | Chính sách bảo mật & báo lỗi |
| [📜 TERMS OF USE.md](TERMS%20OF%20USE.md) | Điều khoản sử dụng |
| [🙏 ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md) | Tri ân & nguồn cảm hứng |
| [📝 CHANGELOG.md](CHANGELOG.md) | Lịch sử phiên bản (alpha → beta → rc → chính thức) |

> 📖 Hướng dẫn sử dụng chi tiết nằm **trong app**: bấm nút **?** ở góc trên-phải (mục *Trợ giúp*), hoặc bấm `Ctrl+K` rồi gõ "trợ giúp".

---

## 🤝 Đóng góp

EduPlay là dự án giáo dục — mọi đóng góp (code, tài liệu, thiết kế, phản hồi) đều quý giá!

- Đọc [CONTRIBUTING.md](CONTRIBUTING.md) để nắm quy trình, quy ước nhánh & commit.
- Ý tưởng của bạn sẽ được ghi nhận trong **Contribution Notes** của bản phát hành kế tiếp.

> [!NOTE]
> Nhánh đóng góp được xem là *đề xuất ý tưởng* — core team sẽ xem xét & tinh chỉnh để phù hợp định hướng chung.

---

## 📄 Giấy phép

Dự án được cấp phép theo **PolyForm Noncommercial License 1.0.0** — xem [LICENSE](LICENSE).

- ✅ Dùng cho cá nhân, giáo dục, nghiên cứu, phi lợi nhuận
- ❌ Không dùng cho mục đích thương mại khi chưa có thỏa thuận

---

<div align="center">

**Được xây dựng với ❤️ cho giáo dục**

*Scratch · GDevelop · Wordwall · Kahoot — những nguồn cảm hứng lớn*

[⬆ Lên đầu trang](#-eduplay-studio)

</div>
