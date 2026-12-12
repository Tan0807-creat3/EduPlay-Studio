# Changelog

All notable changes to EduPlay Studio will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/)
and this project follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

> Chu kỳ phát hành **1.0.0** đi qua các giai đoạn: `alpha → beta → rc1 → rc2 →
> **1.0.0 (bản chính thức)**`. Các giai đoạn alpha/beta/rc là các mốc kiểm thử
> nội bộ (không phát hành công khai), nên chỉ bản chính thức có ngày phát hành.
> Toàn bộ tính năng liệt kê trong mục [1.0.0] đã được **kiểm chứng lại trực tiếp
> trên mã nguồn** của bản phát hành.

## [1.0.1] — 2026-12-12

### Thêm mới

**Xuất đề thi (.docx)**
- Nút **Xuất đề thi** trong trình chỉnh sửa (đặt trước nút Xuất lên web),
  xuất đề theo mẫu chuẩn `docs/De_kiem_tra_mau_Toan_10.docx`: header
  "ĐỀ KIỂM TRA / NĂM HỌC", ảnh tự căn chỉnh, không viền bảng.
- Hỗ trợ đủ 4 dạng câu: trắc nghiệm · điền từ · **Đúng/Sai nhiều ý**
  (mỗi ý một hàng Đúng/Sai) · tự luận (câu hỏi > 100 ký tự).
- Luôn có **PHẦN ĐÁP ÁN VÀ HƯỚNG DẪN CHẤM** cho mọi dạng câu; tổng điểm
  chuẩn hoá tối đa **100 điểm**.
- Công thức toán chuyển sang **OMML** (công thức gốc của Word) qua
  `eduplay/core/math_omml.py` — cả trong đề lẫn đáp án.
- Hiệu ứng loading khi lưu project + thông báo khi lưu xong; sửa lỗi
  import đề có công thức MathType.

**Add-in PowerPoint v1.0.25**
- Xem trước game ngay trong **dải trang (thumbnail)** khi chỉnh sửa.
- **Luôn luôn render** (bỏ điều kiện RAM); qua trang khác chỉ ẩn overlay,
  quay lại hiện ngay không tải lại; nếu game đang chơi thì tự tải lại
  đúng 1 lần để về trang có nút bắt đầu.
- Preload sẵn trang kế trong trình chiếu — chuyển trang không chờ tải.
- App **tự cài / tự nâng cấp add-in theo phiên bản** khi mở EduPlay Studio.

### Sửa lỗi
- Dialog gỡ cài đặt bị chữ chồng chữ (TLabel AutoSize + WordWrap).
- Treo máy khi build MSI (find của Git Bash trong PATH); MSI đóng gói
  self-contained (EmbedCab).

## [1.0.0] — Bản chính thức · 2026-11-21

### Đã có trong bản phát hành (đối chiếu với mã nguồn)

**Giao diện & điều hướng**
- Trang chủ: 3 thẻ hành động (Tạo mới · Chỉnh sửa · Chơi, glyph `+`/`✎`/`▶`) +
  5 nút nhanh (Tạo mới · Mở gần đây · Import câu hỏi · Chơi dự án gần đây ·
  Chụp ảnh màn hình).
- Duyệt dự án: lưới thẻ tự xếp cột, tìm kiếm tức thì, lọc theo mẫu / tag /
  "gần đây", đổi tên · nhân bản · xóa · tag.
- Chơi game: dùng `{id}_preview.html` của dự án, xem trước trong app (Qt WebEngine).
- Màn soạn 3 panel với nút Lưu · Hoàn tác · Làm lại · Xem trước · Xuất web ·
  Xuất HTML.
- Trợ giúp dialog 2 khung theo chủ đề; `Ctrl+K` lệnh nhanh; `Ctrl+T` máy tính.
- Dialog chọn loại mẫu khi tải mẫu nhập câu hỏi (xem mục Nhập câu hỏi).

**Soạn câu hỏi**
- 5 dạng câu hỏi: trắc nghiệm · đúng/sai · điền chỗ trống · ghép cặp · trả lời
  ngắn (soạn trong editor Quiz/Millionaire).
- Công thức Toán/Hóa LaTeX inline (thanh ký hiệu ∑, render ảnh nét
  supersample) **đúng baseline dòng chữ** — đồng bộ lúc gõ và lúc hiển thị
  (neo theo baseline chữ trong ô, không phải mép ô) cho mọi cấu trúc: phân số,
  mũ/chỉ số, căn, Σ/∏/∫, ngoặc `()[]{}|`, gạch trên/vectơ. Tự co giãn theo font
  người dùng chọn trong Cài đặt và theo DPI máy (đã kiểm chứng 1.0/1.25/1.5).
- Media: gắn ảnh (file/URL) vào câu hỏi, AI tự tìm/tải ảnh khi được phép.
- Tự lưu (khoảng cách cấu hình được) + backup xoay vòng + tự khôi phục từ backup
  hợp lệ mới nhất.
- Undo/redo: nút trên editor + undo/redo mức dự án (snapshot nhiều bước).
- Chống trùng câu hỏi (chuẩn hóa + so khớp; lệnh `REMOVE_DUPLICATES`).
- Cấu hình trò chơi: thời gian/câu, điểm, trộn câu, giải thích, chế độ thi,
  nhạc... áp dụng cho bài tạo mới.
- Millionaire: 3 quyền cứu trợ (50:50 · Gọi điện · Hỏi khán giả).
- Nhập câu hỏi: `.docx` / `.doc` / `.pdf` / `.xlsx` / `.txt` + tải mẫu nhập từ Cài đặt.

**Xuất bản**
- HTML5 single-file offline, bundle toàn bộ assets.
- Xuất web Firebase, link công khai (~15 ngày TTL), xuất lại cùng máy ghi đè
  link cũ; dialog quản lý link đã xuất.
- Xuất EXE/Native: **code có nhưng chưa có nút nào trên giao diện gọi tới**
  (`on_export_native` / `on_export_exe` chưa được gắn) — không được trình bày
  như lựa chọn xuất.

**Edubot (AI)**
- Máy chủ EduPlay riêng (The code is not made public for security reasons.) tự
  đăng ký thiết bị theo máy — không cần API key.
- **59 lệnh** điều khiển app (danh sách đầy đủ trong prompt hệ thống) + ~30
  biến thể bí danh được chấp nhận ở bộ dispatch (NEW_PROJECT, PROJECT_OPEN,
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
- Chuỗi dự phòng khi máy chủ chính không phản hồi (thứ tự thực trong code):
  Any-API → Nvidia → Gemini → Qwen-UntUrF → UncloseAI → Empero (trạng thái từng
  bước hiện trong chat). Máy chủ chính tự xoay key Groq/Gemini/Any/Nvidia phía
  server.
- `AUTO_CREATE_FULL_PROJECT`: tạo dự án + sinh câu hỏi + (tùy chọn) gắn ảnh.
- WEB_SEARCH / WEB_FETCH; cần 25+ nguồn hệ thống tự nâng Groq Compound.
- Vision: mô tả ảnh → tạo câu hỏi từ ảnh.
- Dịch câu hỏi (mặc định target `en`, đặt qua payload) · tóm tắt dự án.
- Bộ nhớ 2 tầng (`eduplay/core/memory_manager.py`): long-term (chân dung người
  dùng ≤ 800 ký tự) + session (5 tin người dùng gần nhất), tổng kết khi đóng
  app, file `%APPDATA%\EduPlayStudio\ai_memory.json`, lệnh `RESET_MEMORY`.
- Cooldown tự động khi gửi quá nhanh/lặp lại.
- Ghi đè model qua biến môi trường `GROQ_MODEL`.

**Trải nghiệm, hiệu ứng & trợ năng**
- Bộ hiệu ứng dùng chung (`eduplay/ui/motion.py`, `eduplay/ui/visuals.py`):
  chuyển cảnh fade khi đổi màn; editor đổi tab/trang fade nhẹ; thẻ vào màn bay
  lên rợp sóng; hover nở quầng sáng + nhấc thẻ 5px; dialog (Cài đặt, Command
  Palette, Tạo dự án) mở bằng fade + nâng nhẹ; toast/thông báo trượt + mờ dần.
- Intro mở app: logo nở nhẹ 94%→100%, nền mờ dần hiện ra, tiêu đề gradient gõ
  chữ, danh đề ghi công cuộn có hiệu ứng che theo biên; chạy lại được.
- Hiệu ứng "AI đang làm việc": bong 3 chấm + gạch trạng thái cho mọi pha
  (xác thực thiết bị, đọc đính kèm, suy nghĩ, thử model, thực thi lệnh, dịch,
  tóm tắt, phân tích ảnh) — **không sinh tin nhắn rác giữa chừng**, bong chỉ
  tắt khi AI thật sự xong.
- Test AI Server trong Cài đặt: chạy nền (thread), nút "Đang kiểm tra..." chấm
  động, i18n 5 ngôn ngữ.
- Font toàn app: họ + cỡ chọn trong *Cài đặt → Trình chỉnh sửa* áp cho mọi chữ
  (giao diện, chat, bubble trạng thái, coach marks, preview, ô soạn nội dung,
  cả hàng đáp án/ghép cặp thêm mới).
- Dark/light theme; 5 ngôn ngữ UI (Việt/Anh/Pháp/Tây Ban Nha/Đức).
- Trợ năng: cỡ chữ UI (%), tương phản cao, giảm chuyển động (tắt animation toàn app).
- Nhập giọng nói (SpeechRecognition) + đọc to phản hồi (Google TTS).
- Tự kiểm tra cập nhật từ GitHub Releases (`eduplay/core/update_checker.py`).
- System tray + thông báo Windows.
- Coach marks onboarding từng màn + mục "what's new" sau startup.

**Dữ liệu & an toàn**
- Backup xoay vòng + khôi phục tự động; undo/redo dự án.
- Chẩn đoán: `%LOCALAPPDATA%\EduPlayStudio\logs\crash.log` + `run.log`
  (fallback Temp); log `[AI-STEP]` cho luồng AI.
- Đóng gói: Nuitka + Cython build, Inno Setup installer (EN/VI; desktopicon /
  fileassoc `.eduplay` / addtopath / firewall; gỡ sạch có chọn lọc thư mục
  `Documents\EduPlay`).

### Added
- **Nút "Đoạn chat mới" (✚) trên header chat**: bấm để bắt đầu phiên trò
  chuyện mới — app LƯU BỘ NHỚ cuộc trò chuyện trước trước (tóm tắt session vào
  bộ nhớ dài hạn, y hệt khi tắt app) rồi mới xoá hội thoại; đang bận thì báo
  chờ, không mất dữ liệu. Tooltip theo 5 ngôn ngữ.
- **Quyền hạn Edubot rõ ràng**: được cấp quyền đầy đủ để điều khiển app và đọc
  mọi dữ liệu trong app khi cần (câu hỏi, đáp án, giải thích, ảnh, cấu hình
  game, dự án, bộ nhớ) — không cần xin phép; chủ động dùng lệnh đọc trước
  (LIST_QUESTIONS / READ_PROJECT_DETAILS / GET_STATS) khi cần nội dung thực.
- **Phân tích trước khi làm**: Edubot tự phân tích yêu cầu (mục tiêu → đối
  tượng tác động → chuỗi lệnh cần dùng → hỏi lại nếu thiếu thông tin) trước
  khi thực thi, làm tuần tự, kết quả cuối tóm tắt rõ những gì đã làm.

### Fixed
- **Edubot "không phản hồi"** (nguyên nhân thật, chẩn đoán ngày 2026-11-29):
  (1) prompt hệ thống ~4.900 tokens + trả lời ~1.200 = sát trần 8.000 TPM của
  Groq LIGHT → 1-2 tin nhắn/phút là 429, xoay 5 key đều nóng; (2) chuỗi dự
  phòng client gồm Toàn provider đã chết (Qwen-UntUrF đóng beta, UncloseAI
  404, Empero 404, model Nvidia `gemma-4-31b-it` và `deepseek-v4-pro-0813`
  hết vòng đời 410) — mỗi lần chủ hỏng nhẹ là đốt ~60s im lặng. Đã sửa:
  nén prompt ~25% (4.900 → ~3.700 tokens, giữ nguyên toàn bộ 59 lệnh + kiến
  thức vị trí nút), sửa model Nvidia còn sống (`gemma-3-12b-it`,
  `nemotron-3-nano-omni-30b-a3b-reasoning`), thêm **circuit breaker** (provider
  chết bị bỏ qua 10 phút thay vì đốt thời gian mỗi lần), **warm-up ngầm** đánh
  thức server Render lúc mở app/lúc mở chat sau ≥9 phút nhàn rỗi, báo rõ
  trạng thái khi thử lại ("Kết nối chậm, đang thử lại 2/3…" thay vì im lặng)
  và **đồng hồ đợi (Xs)** trên bong trạng thái. Server gateway cũng cần deploy
  lại để sửa mapping model Nvidia phía server.
- **Edubot thao tác nhầm dự án**: `load_project()` của ProjectManager có tác
  dụng phụ tự gán "dự án hiện tại" — bất kỳ chỗ nào đọc một dự án khác (liệt
  kê, chi tiết, xuất bản…) đều kéo "dự án hiện tại" đi theo, nên AI thêm/sửa
  câu hỏi nhầm vào dự án trước đó hoặc dự án đầu tiên. Giờ `load_project` là
  đọc thuần tinh; "dự án hiện tại" chỉ thay đổi khi mở/lưu trong trình soạn
  (nguồn sự thật là gì đang hiển thị trên editor). Mọi lệnh thao tác nội dung
  áp lên dự án ĐANG MỞ; nếu chưa mở dự án nào, Edubot hỏi lại trước khi làm.
- **Lộ JSON thô trong chat Edubot**: regex dọn hiển thị `TOOL: {.*?}` dừng ở
  `}` đầu tiên — options chứa LaTeX có ngoặc (`x^{1/2}`, `e^{x}…`) làm lệnh bị
  cắt giữa chừng, phần đuôi (`correct_answer`, `explanation`…) leaked vào
  bong bóng chat. Thay bằng bộ cắt cân bằng ngoặc (tôn trọng chuỗi + escape).
- **Công thức nhỏ bị kéo giãn méo**: công thức tự nhiên nhỏ hơn 26×26 (x², 2³,
  mẫu chưa điền…) bị chốt cưỡng bức lên kích thước tối thiểu rồi Qt scale lên
  full ô → thành ô vuông méo/trống. Giờ dùng kích thước tự nhiên; ô giữ chỗ
  26×26 chỉ dành cho mẫu Σ vừa chèn.
- **Công thức, ngoặc () [] {} treo trên dòng**: khoảng dưới-baseline khi
  render tính theo `max(độ sâu cây, descent)` — chỉ trùng khớp ngẫu nhiên với
  phân số; giờ giải theo quy tắc căn AlignBottom của Qt:
  `reserve = max(độ sâu cây, ascent − 2×descent chữ)`.
- **Khung soạn công thức lệch 3 tầng**: (1) neo theo đáy ô thay vì baseline
  CHỮ trong ô (QLineEdit căn giữa); (2) node ngoặc/gạch/Σ không được nhận diện
  → rơi về canh giữa kiểu cũ; (3) cẩn trọng nét đứt ô rỗng lệch 2px. Giờ đo
  baseline THẬT từ layout mỗi lần đặt khung — đúng trên mọi máy/DPI.
- **Cỡ font người dùng bị theme QSS đè**: `QWidget { font-size: 14px }` thắng
  `setFont` → cỡ chọn trong Cài đặt không thật sự áp lên ô nội dung khi theme
  bật. Giờ tiêm font vào stylesheet của chính widget (ưu tiên cao nhất).
- **First-time flow bị che ở instance sau**: cache SettingsManager dùng chung
  giữ cờ "file tồn tại khi load" cũ — instance thứ hai thấy file ĐÃ được tạo
  bởi instance đầu nhưng vẫn báo chưa tồn tại. Giờ kiểm tra lại đĩa khi cache
  hit.
- Font cài đặt chưa bao giờ được áp dụng: khối cập nhật tiêu đề/ngôn ngữ bị dán
  lộn vào `_apply_global_accessibility_font` và luôn raise `NameError` (tách
  thành `_refresh_language_ui_after_settings()`).
- Bong trạng thái chat chưa bao giờ hiện: `set_status` dùng `_app_family` chưa
  định nghĩa → `NameError` mỗi lần.
- Ghost card không bị remove khỏi layout khi re-render lưới dự án.
- Cửa sổ 1000px giờ xếp ngang đủ 3 thẻ (ngưỡng responsive 820px); thẻ không còn
  chỉ cao dần (`_sync_card_heights`).
- Qt 6.11: stylesheet `QScrollArea` phải đặt trực tiếp lên viewport.
- Lỗi ô vuông font trong chat: chuẩn hóa ①②③/1️⃣ về `1.` ASCII.

### Notes
- PowerPoint add-ins có thể yêu cầu Office đã kích hoạt + khởi động lại PowerPoint.
- Link web hết hạn sau ~15 ngày; xuất lại từ cùng máy ghi đè link cũ.
- Xuất EXE/Native có code nhưng chưa bộc lộ trên UI (xem mục Xuất bản).
