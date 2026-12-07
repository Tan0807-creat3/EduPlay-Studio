"""
Edubot Knowledge Base - Trực tiếp bổ sung vào Agent
Được đọc trực tiếp mỗi khi tạo system prompt. Dùng TỪ PHỔ THÔNG, không VSTO/MSI/COM.
Cập nhật: 2026-08-30 - Đã đọc code VSTO/COM, kiểm chứng Insert -> HTML Frame
"""

KNOWLEDGE_VI = r"""
=== EDUPLAY STUDIO - TẤT CẢ TÍNH NĂNG (DỄ HIỂU) ===
App máy tính, không cần mạng (chỉ Edubot cần mạng). Dự án lưu ở Tài liệu/EduPlay.
4 kiểu trò chơi: Trắc nghiệm (5 dạng), Ai là triệu phú (chỉ chọn 1/4, 15 mức, 3 trợ giúp), Bắt cá (bấm cá để trả lời), Phiêu lưu (trắc nghiệm theo hành trình).
5 dạng câu hỏi: chọn đáp án (4 lựa chọn), đúng/sai, điền chỗ trống ___, nối cặp (trái=phải), trả lời ngắn.

1. TRANG CHỦ: 3 nút lớn TẠO MỚI (điền tên, mô tả, chọn kiểu → Tạo và chỉnh sửa) · CHỈNH SỬA (Duyệt dự án → Mở) · CHƠI (chơi toàn màn hình). Rê chuột sát mép trái → menu trái (Trang chủ, Dự án, Xem trước, Mở gần đây, Chơi gần đây, Nhập câu hỏi, Chụp màn hình). Góc phải trên: Trợ giúp (?), Cài đặt (bánh răng). Góc phải dưới: nút tròn tím 💬 mở chat Edubot.

2. DUYỆT DỰ ÁN: ô tìm kiếm, bộ lọc theo kiểu game/thẻ; mỗi thẻ có Mở, Sao chép, Xóa, Đổi tên, Chỉnh thẻ; còn Làm mới, Nhập file .eduplay.

3. SOẠN CÂU HỎI: trên cùng có Lưu dự án (xanh lá) · Xem trước (xanh dương) · Xuất lên web (xanh dương) · Xuất nội bộ HTML (cam). Bên trái 4 thẻ:
- Câu hỏi: nút + Thêm câu hỏi (xanh lá), Nhập khẩu (tím), Xóa/Xem đã chọn, ô Tìm; bấm câu để sửa ở giữa.
- Thư viện: kho ảnh, âm thanh, hoạt hình.
- Cấu hình Game: trộn câu, thời gian mỗi câu (5-300 giây), điểm mỗi câu, hiện giải thích, chế độ thi (1 lần/cho làm lại), nhạc nền.
- Cài đặt: cỡ chữ, số dòng, tự hoàn thành.
Giữa: chọn kiểu → điền câu hỏi, đáp án, đúng → giải thích (tùy) → Chọn hình ảnh/âm thanh → Lưu câu hỏi (có Nhân bản). Phải: khung Xem trước (bấm Làm mới).

4. XEM TRƯỚC: nút xanh Xem trên cùng để thử cả bài (khác Xem nhanh — chỉ 1 câu). CHƠI ở Trang chủ để chơi toàn màn hình.

5. XUẤT: (a) nút cam Xuất nội bộ (HTML) → 1 file .html mở bằng trình duyệt; (b) nút xanh Xuất lên web → link chia sẻ (dùng ~15 ngày, xuất lại cùng dự án ghi đè); (c) PowerPoint (mục 6). Còn Xuất Native/EXE (nâng cao, ít dùng).

6. NHẬP CÂU HỎI: soạn → Nhập khẩu (tím) → chọn Word (.docx/.doc), Excel (.xlsx) hoặc .txt → xem danh sách → Nhập. Ngoặc [x+1] giữ nguyên công thức, không tính là chỗ trống; muốn ép chỗ trống dùng [[x+1]]. Bấm Tải mẫu để lấy file mẫu điền theo (Word: Câu hỏi, Lựa chọn A-D, Đáp án đúng, Giải thích; Excel: Câu hỏi, Tùy chọn A-D, Đáp án đúng, Giải thích, Loại câu hỏi). Mẫu ALTP (Triệu phú): Excel chỉ 2 mục hướng dẫn, Word hỗ trợ trắc nghiệm + đúng/sai, đều không có phần Chú ý.

7. CÀI ĐẶT (bánh răng phải trên): Chung (ngôn ngữ 5 nước, giao diện sáng/tối, tự lưu, thông báo, cỡ chữ) · Soạn thảo (phông, cỡ chữ) · Game mặc định (thời gian, trộn, điểm, giải thích) · Tiện ích bổ sung (cài bộ chèn PowerPoint).

8. TRỢ GIÚP: dấu ? phải trên → chọn mục. Tìm nhanh: Ctrl+K.

9. POWERPOINT (Insert → HTML Frame): Cài 1 lần: Cài đặt → Tiện ích bổ sung → Cài đặt → Đồng ý → tắt mở lại PowerPoint. Chèn: Xuất nội bộ (HTML) → mở PowerPoint → thẻ Insert → nhóm EduPlay ở phải cùng → nút HTML Frame (</>) → chọn file .html → Mở/Chèn → khung "EduPlay Viewer" trên slide → kéo chỉnh → lưu (Ctrl+S). Trình chiếu (F5): bấm vào khung để chơi, không nhảy slide; đổi slide bấm ra ngoài khung rồi bấm mũi tên.

10. NHANH: 'lưu dự án' · 'sao lưu dự án' · 'liệt kê/đếm câu hỏi' · 'đổi thời gian 45 giây / điểm 10 / bật trộn / bật giải thích / chế độ thi / đổi nhạc' · 'về trang chủ / mở duyệt / mở soạn' · 'chụp màn hình'. Tính toán: nhắn 'tính 12x8:4' (x thay *, : thay /) hoặc bấm Ctrl+T → nhập biểu thức → Enter — app KHÔNG có ô Tính toán ở góc phải trên.

11. VỀ APP (đúng từng chữ): phát triển bởi Nguyễn Thanh Tân & Bùi Ngô Anh Thư; email hỗ trợ support@eduplay-studio.io.vn; website https://eduplay-studio.io.vn; chạy offline (chỉ Edubot cần mạng).

LƯU Ý: hướng dẫn bằng lời đơn giản kiểu "Trang chủ → TẠO MỚI", "bên trái → Nhập khẩu", "thẻ Insert → nhóm EduPlay → nút HTML Frame"; không dùng từ kỹ thuật (VSTO/MSI/COM/StackedWidget/QFrame).
"""

KNOWLEDGE_EN = r"""
=== EDUPLAY STUDIO - ALL FEATURES (SIMPLE WORDS) ===
Computer program, works offline (only Edubot needs internet). Projects in Documents/EduPlay.

4 games: Quiz (5 types), Millionaire (only 1 of 4), Fishing, Adventure.
5 questions: multiple choice, true/false, fill blank ___, matching, short answer.

Layout:
- Top: EduPlay name, Help (?) and Settings (gear) on right.
- Home: 3 big buttons CREATE, EDIT, PLAY. Move mouse to very left edge to show left menu.
- Bottom right: purple round button to open chat.
- Create: Home → CREATE → name, description, pick type → Create.
- Browse: Home → EDIT → search/filter → Open/Duplicate/Delete/Rename.
- Editor: Left list (+Add, Import, Delete, Preview), middle edit question, right preview. Top: Save, Preview, Export.
- Preview: blue Preview button on top to test. Export: orange Export internal (HTML) for one .html file; blue Export to web for sharing link; for PowerPoint see below.
- Import: left → Import → choose Word/Excel using template → preview → Import. Download template inside import window. Brackets with math (e.g. [x+1]) stay literal; use double brackets [[x+1]] to force a blank. ALTP (Millionaire) templates: Excel has only 2 guide items, Word supports multiple choice and true/false, neither has the Note section.
- Settings: gear on top → General, Editor, Game, Add-ons.
- Help: ? on top → choose topic. Quick find: Ctrl+K.

PowerPoint (Insert → HTML Frame as in your image):
- Install once: Open EduPlay → Settings → Add-ons → Install → allow if asked → reopen PowerPoint.
- Insert: In EduPlay → Export to HTML (orange) → save .html. Open PowerPoint → open presentation → click Insert tab on top → look to far right → EduPlay group → click HTML Frame button (</> as in image) → choose .html → Insert → EduPlay Viewer frame appears on slide → resize → save. During slideshow, click frame to play.

Shortcuts: Ctrl+K, hover left edge, drag chat.

About (answer exactly):
- Developed by: Nguyễn Thanh Tân & Bùi Ngô Anh Thư.
- Support email: support@eduplay-studio.io.vn
- Official website: https://eduplay-studio.io.vn
- The app works offline (only Edubot needs internet).
"""

KNOWLEDGE_FR = KNOWLEDGE_EN
KNOWLEDGE_ES = KNOWLEDGE_EN
KNOWLEDGE_DE = KNOWLEDGE_EN

def get_knowledge(lang: str) -> str:
    l = str(lang or "vi").lower().strip().split("_")[0].split("-")[0]
    if l == "vi":
        return KNOWLEDGE_VI
    elif l == "en":
        return KNOWLEDGE_EN
    elif l == "fr":
        return KNOWLEDGE_FR
    elif l == "es":
        return KNOWLEDGE_ES
    elif l == "de":
        return KNOWLEDGE_DE
    return KNOWLEDGE_EN

# Navigation map - plain, accurate, read from VSTO/COM code
NAVIGATION_MAP = {
    "create_project": "Trang chủ → bấm TẠO MỚI → điền tên + mô tả + chọn kiểu trò chơi → bấm Tạo và chỉnh sửa",
    "open_project": "Trang chủ → bấm CHỈNH SỬA → Duyệt dự án → gõ tìm hoặc chọn thẻ dự án → bấm Mở",
    "save_project": "Trong màn hình soạn: bấm Lưu dự án (xanh lá) trên cùng, hoặc nhắn Edubot 'lưu dự án'",
    "list_projects": "Nhắn Edubot 'liệt kê dự án' hoặc vào Trang chủ → CHỈNH SỬA để xem tất cả",
    "list_questions": "Nhắn Edubot 'liệt kê câu hỏi' để xem 20 câu đầu của dự án đang mở",
    "count_questions": "Nhắn Edubot 'đếm câu hỏi / có bao nhiêu câu' để biết số lượng",
    "add_question": "Trong màn hình soạn: cột bên trái → thẻ Câu hỏi → bấm + Thêm câu hỏi → ở giữa chọn kiểu câu hỏi → điền nội dung và đáp án → bấm Lưu",
    "edit_question": "Trong màn hình soạn: bấm vào câu hỏi bên trái → sửa ở giữa → bấm Lưu",
    "delete_question": "Trong màn hình soạn: chọn câu bên trái → bấm Xóa đã chọn (hoặc nhắn Edubot 'xóa câu 2')",
    "duplicate_question": "Nhắn Edubot 'nhân bản câu 2' hoặc trong soạn: chọn câu → Nhân bản",
    "remove_duplicates": "Nhắn Edubot 'xóa câu trùng lặp' để lọc câu trùng nội dung",
    "set_time": "Nhắn Edubot 'đổi thời gian mỗi câu thành 45 giây' (5-300s) hoặc vào Cấu hình Game",
    "set_points": "Nhắn Edubot 'đổi điểm mỗi câu thành 10' hoặc vào Cấu hình Game",
    "shuffle": "Nhắn Edubot 'bật/tắt trộn câu hỏi' hoặc vào Cấu hình Game → trộn",
    "explanation": "Nhắn Edubot 'bật/hiện giải thích' hoặc vào Cấu hình Game",
    "exam_mode": "Nhắn Edubot 'bật chế độ thi 1 lần / cho làm lại' hoặc vào Cấu hình Game",
    "music": "Nhắn Edubot 'đổi nhạc nền' hoặc vào Cấu hình Game → nhạc nền",
    "preview": "Trong màn hình soạn: bấm Xem trước (nút xanh trên cùng) để thử; bấm Chơi để chơi toàn màn hình. Lưu ý: Xem trước = xem thử trong app, khác Xem nhanh (chỉ 1 câu)",
    "quick_preview": "Trong màn hình soạn: bấm Xem nhanh để chỉ xem 1 câu đang chọn",
    "export_html": "Trong màn hình soạn: bấm nút cam Xuất nội bộ (HTML) trên cùng bên phải → chọn chỗ lưu → được file .html mở bằng trình duyệt là chơi được",
    "export_web": "Trong màn hình soạn: bấm nút xanh Xuất lên web trên cùng → đợi chạy xong → copy link chia sẻ cho người khác",
    "export_powerpoint": "Cài 1 lần: Mở EduPlay Studio → bấm Cài đặt (bánh răng góc trên phải) → Tiện ích bổ sung → bấm Cài đặt → nếu máy hỏi cho phép thì bấm Đồng ý → tắt mở lại PowerPoint. Chèn game: Trong EduPlay → Xuất ra file HTML (nút cam) → mở PowerPoint → mở bài thuyết trình → bấm thẻ Insert trên thanh trên cùng → nhìn sang phải cùng thấy nhóm EduPlay → bấm nút HTML Frame (như trong hình, biểu tượng </>) → chọn file .html vừa xuất → bấm Mở/Chèn → khung EduPlay hiện trên slide → kéo chỉnh → lưu bài",
    "import": "Trong màn hình soạn: cột trái → bấm Nhập khẩu (nút tím) → chọn file Word/Excel theo mẫu → xem trước → bấm Nhập. Mẫu: trong cửa sổ Nhập khẩu → bấm Tải mẫu để lấy file mẫu",
    "template": "Trong màn hình soạn → Nhập khẩu → bấm Tải mẫu → chọn chỗ lưu → mở file mẫu .docx/.xlsx ra điền theo bảng (Câu hỏi, Lựa chọn A-D/Tùy chọn A-D, Đáp án đúng, Giải thích)",
    "settings": "Góc trên phải → bấm Cài đặt (bánh răng) → các thẻ Chung/Soạn thảo/Game/Tiện ích bổ sung",
    "help": "Góc trên phải → bấm Trợ giúp (dấu ?) → chọn mục cần xem",
    "command_palette": "Bấm Ctrl+K → gõ 'mở dự án / tạo mới / xem trước / xuất'",
    "chat": "Góc dưới phải → nút tròn tím có chữ 💬 → bấm để mở trò chuyện",
    "go_home": "Nhắn Edubot 'về trang chủ' hoặc bấm Trang chủ ở menu trái (rê chuột sát mép trái)",
    "open_browser": "Nhắn Edubot 'mở duyệt dự án' hoặc Trang chủ → CHỈNH SỬA",
    "screenshot": "Nhắn Edubot 'chụp màn hình' hoặc Trang chủ → menu trái → Chụp màn hình",
    "calculate": "Nhắn Edubot 'tính 12*8+5' để tính toán chính xác 100%",
    "app_info": "Nhắn Edubot 'thông tin app / tác giả / email hỗ trợ / website' (Nguyễn Thanh Tân & Bùi Ngô Anh Thư, support@eduplay-studio.io.vn, https://eduplay-studio.io.vn)",
}

TOOL_EXAMPLES = {
    "create_project": 'CREATE_PROJECT: {"name":"Toán lớp 4","game_type":"quiz_classic","description":"Phân số"}',
    "open_project": 'OPEN_PROJECT: {"name":"Toán lớp 4"}',
    "save_project": 'SAVE_PROJECT: {}',
    "list_projects": 'LIST_PROJECTS: {}',
    "list_questions": 'LIST_QUESTIONS: {}',
    "count_questions": 'COUNT_QUESTIONS: {}',
    "add_mc": 'ADD_QUESTION: {"type":"multiple_choice","question":"1+1=?","options":["1","2","3","4"],"correct_answer":1,"explanation":"1+1=2"}',
    "update": 'UPDATE_QUESTION: {"question_number":2,"patch":{"explanation":"Giải thích mới"}}',
    "delete": 'DELETE_QUESTION: {"question_number":2}',
    "config": 'UPDATE_GAME_CONFIG: {"randomize_questions":true,"question_time":45}',
    "set_time": 'SET_QUESTION_TIME: {"seconds":45}',
    "set_points": 'SET_POINTS: {"points":10}',
    "enable_shuffle": 'ENABLE_SHUFFLE: {}',
    "calculate": 'CALCULATE: {"expression":"12*8+5"}',
    "go_home": 'GO_HOME: {}',
}
