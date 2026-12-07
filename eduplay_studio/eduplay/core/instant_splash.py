"""Instant splash screen - hien NGAY LAP TUC khi bam mo app.

Module nay CHI duoc dung stdlib (tkinter/threading/os/sys/time) de cua so
hien len trong <1s, truoc moi import nang (PySide6/WebEngine). Tuyet doi
KHONG import bat ky module eduplay nao o day de tranh keo theo import nang.

Lifecyle:
    app.py -> instant_splash.show()      # dau tien, truoc PySide6
           -> ... import nang, tao MainWindow ...
           -> main_window.showMaximized()
           -> instant_splash.finish()    # tat NGAY khi cua so chinh da hien

Splash chay tren daemon thread rieng nen main thread co block khi import
thi cua so van hien. Moi thao tac tu main thread deu qua queue + after().

HAI LUOI AN TOAN DA THEM (giu nguyen giao dien goc):
1. _play_finish() KHONG goi root.quit() nua. Tk_Quit() goi ben trong
   after-callback tren thread KHONG phai main lam Tcl mat rang async handler,
   nen khi process tat Tk in "Tcl_AsyncDelete: async handler deleted by the
   wrong thread" roi abort (0x80000003). Bay gi chi return: pump het len
   reschedule, Tk mainloop tu thoat binh thuong roi finally cua thread
   splash moi destroy root tren DUNG thread do.
2. _abort_and_join() + atexit: neu app ket thuc khong di qua finish(), ap
   dung viec dung vong lap cua splash va join thread truoc khi interpreter
   tat, de root luon duoc huy tren thread tao ra no.
Moi ham deu try/except, khong bao gio lam crash app.
"""
import os
import sys
import threading
import time

try:
    import queue as _queue
except Exception:  # pragma: no cover
    import Queue as _queue  # type: ignore

BRAND = "#7F56D9"
BG = "#FFFFFF"
TEXT_DARK = "#0F172A"
TEXT_MUTED = "#64748B"

# i18n noi bo (stdlib-only nen khong dung duoc eduplay i18n o day;
# cac chuoi nay duoc mirror sang eduplay/resources/i18n/*.json khoa splash.*).
STRINGS = {
    "vi": {
        "starting": "Đang khởi động…",
        "loading_ui": "Đang tải giao diện…",
        "opening": "Đang mở EduPlay Studio…",
        "done": "Hoàn tất!",
    },
    "en": {
        "starting": "Starting…",
        "loading_ui": "Loading interface…",
        "opening": "Opening EduPlay Studio…",
        "done": "Done!",
    },
    "fr": {
        "starting": "Démarrage…",
        "loading_ui": "Chargement de l’interface…",
        "opening": "Ouverture d’EduPlay Studio…",
        "done": "Terminé !",
    },
    "es": {
        "starting": "Iniciando…",
        "loading_ui": "Cargando la interfaz…",
        "opening": "Abriendo EduPlay Studio…",
        "done": "¡Listo!",
    },
    "de": {
        "starting": "Wird gestartet…",
        "loading_ui": "Oberfläche wird geladen…",
        "opening": "EduPlay Studio wird geöffnet…",
        "done": "Fertig!",
    },
}
SUPPORTED_LANGS = ("vi", "en", "fr", "es", "de")

_lock = threading.RLock()
_state = {
    "thread": None,
    "queue": None,
    "ready": False,
    "shown": False,
    "finished": False,
    "abort": False,
}


def _disabled() -> bool:
    try:
        if str(os.environ.get("EDUPLAY_NO_SPLASH") or "").strip() in ("1", "true", "yes"):
            return True
    except Exception:
        pass
    try:
        if "--preview-runner" in (sys.argv or []):
            return True
    except Exception:
        pass
    return False


def _normalize_lang(code) -> str:
    try:
        s = str(code or "").strip().lower().replace("_", "-")
    except Exception:
        s = ""
    head = s.split("-")[0]
    if head in SUPPORTED_LANGS:
        return head
    return "en"


def _read_saved_language():
    """Doc app_language trong settings.json (nguoi dung da chon tu lan truoc).

    Chi dung stdlib + plain open, khong import eduplay.* de giu khoi dong nhanh.
    Tra ve ma ngon ngu hoac "" neu chua co."""
    try:
        home = os.path.expanduser("~") or ""
    except Exception:
        home = ""
    doc_bases = []
    try:
        for _k in ("OneDriveCommercial", "OneDrive", "OneDriveConsumer"):
            try:
                _v = os.environ.get(_k) or ""
            except Exception:
                _v = ""
            if _v and str(_v).strip():
                doc_bases.append(os.path.join(str(_v).strip(), "Documents"))
    except Exception:
        pass
    if home:
        doc_bases.append(os.path.join(home, "OneDrive", "Documents"))
        doc_bases.append(os.path.join(home, "Documents"))
    seen = set()
    for base in doc_bases:
        try:
            cand = os.path.join(base, "EduPlay", "Settings", "settings.json")
        except Exception:
            continue
        if cand in seen:
            continue
        seen.add(cand)
        try:
            if not os.path.exists(cand):
                continue
        except Exception:
            continue
        try:
            with open(cand, "r", encoding="utf-8", errors="ignore") as f:
                import json as _json
                data = _json.loads(f.read() or "{}")
        except Exception:
            continue
        try:
            lang = str((data or {}).get("app_language") or "").strip()
        except Exception:
            lang = ""
        if lang:
            return _normalize_lang(lang)
    return ""


def _system_lang() -> str:
    """Ngon ngu cua may (dung cho lan chay dau tien)."""
    try:
        import locale as _locale
        loc = (_locale.getdefaultlocale()[0] or "")
        if loc:
            return _normalize_lang(loc)
    except Exception:
        pass
    try:
        import ctypes as _ctypes
        buf = _ctypes.create_unicode_buffer(85)
        if _ctypes.windll.kernel32.GetUserDefaultLocaleName(buf, 85):
            return _normalize_lang(buf.value)
    except Exception:
        pass
    return "en"


def _resolve_lang() -> str:
    """Uu tien: ngon ngu nguoi dung da chon > ngon ngu may."""
    try:
        saved = _read_saved_language()
        if saved:
            return saved
    except Exception:
        pass
    try:
        return _system_lang()
    except Exception:
        return "en"


def tr(key: str, lang=None) -> str:
    try:
        l = _normalize_lang(lang) if lang else get_lang()
        return STRINGS.get(l, STRINGS["en"]).get(str(key or ""), STRINGS["en"].get(str(key or ""), ""))
    except Exception:
        return ""


def get_lang() -> str:
    try:
        with _lock:
            l = str(_state.get("lang") or "")
        if l in SUPPORTED_LANGS:
            return l
    except Exception:
        pass
    return "en"


def _resource_path(*parts: str) -> str:
    """Tim file resource ca khi chay dev lan Nuitka frozen (khong raise)."""
    try:
        cands = []
        try:
            exe_base = os.path.basename(str(sys.executable or "")).lower()
            frozen = bool(getattr(sys, "frozen", False) or (exe_base and "python" not in exe_base))
        except Exception:
            frozen = False
        if frozen:
            try:
                cands.append(os.path.join(os.path.dirname(os.path.abspath(sys.executable)), *parts))
            except Exception:
                pass
        try:
            here = os.path.dirname(os.path.abspath(__file__))
            # eduplay/core/instant_splash.py -> eduplay/...
            cands.append(os.path.join(os.path.dirname(os.path.dirname(here)), *parts))
        except Exception:
            pass
        for c in cands:
            try:
                if c and os.path.exists(c):
                    return c
            except Exception:
                continue
    except Exception:
        pass
    return ""


def _pixel_scale(root) -> float:
    """He so DPI thuc te cua man hinh (1.0 tuong ung 96 DPI).

    Process da bat Per-Monitor V2 DPI awareness tu app.py truoc khi tao Tk
    root (xem _enable_windows_dpi_awareness), nen winfo_fpixels('1i') tra ve
    DPI that (vd 120 tai 125%). Dung he so nay de giu cung kich thuoc vat ly
    tren moi do phan giai thay vi de Windows tu scale cua so.
    """
    try:
        s = float(root.winfo_fpixels("1i")) / 96.0
    except Exception:
        s = 1.0
    try:
        return max(1.0, min(3.0, s))
    except Exception:
        return 1.0


def _splash_thread_entry(q, logo_path: str, lang: str) -> None:
    """Chay _splash_thread_main roi gom rac NGAY tren thread splash.

    Khi _splash_thread_main return, frame cua no da bi huy nen day la luc duy
    nhat giai phong duoc cac vong tham chieu con giu Tk/Tcl (CallWrapper cua
    after, widget <-> master). Neu de CPython gom o main thread luc thoat
    process, Tcl in 'Tcl_AsyncDelete: async handler deleted by the wrong
    thread' va abort. Gom tai day la dung thread da tao Tcl nen an toan.
    """
    try:
        _splash_thread_main(q, logo_path, lang)
    except Exception:
        pass
    try:
        import gc as _gc
        _gc.collect()
    except Exception:
        pass


def _splash_thread_main(q, logo_path: str, lang: str) -> None:
    try:
        import tkinter as tk
        from tkinter import ttk
    except Exception:
        return
    try:
        lang = _normalize_lang(lang)
    except Exception:
        lang = "en"
    try:
        _t = STRINGS.get(lang, STRINGS["en"])
    except Exception:
        _t = STRINGS["en"]
    root = None
    try:
        root = tk.Tk()
    except Exception:
        return
    try:
        root.withdraw()
        try:
            root.title("EduPlay Studio")
        except Exception:
            pass
        # Cùng logo/app icon với mọi cửa sổ còn lại (Windows dùng iconphoto cho
        # taskbar/Alt-Tab; không có thì Windows hiện icon mặc định của Python).
        try:
            if logo_path:
                _icon_img = tk.PhotoImage(file=logo_path)
                root.iconphoto(True, _icon_img)
                _state["icon_ref"] = _icon_img  # chống GC
        except Exception:
            pass
        # Cửa sổ không viền: ẩn thanh tiêu đề hệ thống (ẩn/kích thước/đóng),
        # chỉ giữ một nút ✕ tự vẽ ở góc trên bên phải để tắt splash.
        try:
            root.overrideredirect(True)
        except Exception:
            pass
        try:
            root.attributes("-topmost", False)
        except Exception:
            pass
        try:
            root.configure(bg=BG)
        except Exception:
            pass
        _scale = _pixel_scale(root)

        def _px(value):
            return int(round(float(value) * _scale))

        W, H = _px(460), _px(320)
        _bar_w = max(200, _px(340))
        _bar_h = max(6, _px(8))
        _pad = max(2, _px(2))
        _logo_max = max(64, _px(112))
        try:
            with _lock:
                _state["size"] = (W, H)
                _state["scale"] = _scale
        except Exception:
            pass
        try:
            sw = root.winfo_screenwidth()
            sh = root.winfo_screenheight()
            x = max(0, int((sw - W) / 2))
            y = max(0, int((sh - H) / 2))
            root.geometry(f"{W}x{H}+{x}+{y}")
        except Exception:
            x, y = 0, 0
        # KHOA CUNG kich thuoc: noi dung doi (chu dai/ngan, bar doi mode)
        # khong duoc lam cua so co gian giua chung.
        try:
            root.minsize(W, H)
            root.maxsize(W, H)
            root.resizable(False, False)
        except Exception:
            pass
        try:
            root.update_idletasks()
        except Exception:
            pass

        try:
            outer = tk.Frame(root, bg=BRAND, padx=_pad, pady=_pad)
            # Tat co gian theo noi dung: noi dung doi (chu dai/ngan, bar doi
            # mode) khong duoc lam cua so co gian giua chung.
            try:
                outer.pack_propagate(False)
                outer.configure(width=W, height=H)
            except Exception:
                pass
            outer.pack(fill="both", expand=True)
            body = tk.Frame(outer, bg=BG)
            try:
                body.pack_propagate(False)
                # Dung relwidth/relheight cong offset am de body luon cach deu
                # _pad moi phia -> vien tim bao quanh DU 4 canh ( truoc day chi
                # co top/left hien vi lam tron DPI lam tran canh phai/duoi).
                body.place(x=_pad, y=_pad, relwidth=1.0, relheight=1.0,
                           width=-2 * _pad, height=-2 * _pad)
            except Exception:
                body.pack(fill="both", expand=True)
        except Exception:
            body = root

        # Nut dong goc phai - cua so khong co thanh tieu de he thong.
        _pump_id = [None]

        def _close_splash(*_a):
            # Destroy truc tiep tren cung thread Tk de dam bao dong ngay,
            # ke ca khi pump dang bi block trong finish fade.
            try:
                with _lock:
                    _state["finished"] = True
                    _state["abort"] = True
            except Exception:
                pass
            try:
                if bar is not None:
                    try:
                        bar.stop()
                    except Exception:
                        pass
            except Exception:
                pass
            try:
                try:
                    if _pump_id[0] is not None:
                        root.after_cancel(_pump_id[0])
                    _pump_id[0] = None
                except Exception:
                    pass
                # Withdraw truoc khi destroy: unmap cua so khong qua layer alpha,
                # tranh mot vang den khi window bi pha huy.
                try:
                    root.withdraw()
                except Exception:
                    pass
                root.destroy()
            except Exception:
                pass

        # Không có thanh tiêu đề hệ thống -> tự vẽ nút đóng ✕ ở góc trên phải.
        try:
            root.protocol("WM_DELETE_WINDOW", _close_splash)
        except Exception:
            pass
        try:
            close_btn = tk.Label(body, text="✕", font=("Segoe UI", 12, "bold"),
                    fg="#64748B", bg=BG, cursor="hand2", bd=0, padx=_px(8), pady=_px(4))
            close_btn.place(relx=1.0, x=-_px(6), y=_px(4), anchor="ne")
            close_btn.bind("<Button-1>", _close_splash)
            try:
                close_btn.bind("<Enter>", lambda _e: close_btn.config(fg=BRAND))
                close_btn.bind("<Leave>", lambda _e: close_btn.config(fg="#64748B"))
                close_btn.bind("<ButtonRelease-1>", _close_splash)
            except Exception:
                pass
        except Exception:
            pass

        # Logo
        logo_img = None
        logo_src = None
        logo_label = None
        try:
            if logo_path:
                logo_src = tk.PhotoImage(file=logo_path)
                logo_img = logo_src
                try:
                    w, h = int(logo_src.width()), int(logo_src.height())
                    if w > _logo_max or h > _logo_max:
                        fx = max(1, w // _logo_max)
                        fy = max(1, h // _logo_max)
                        f = max(fx, fy)
                        if f > 1:
                            logo_img = logo_src.subsample(f, f)
                except Exception:
                    logo_img = logo_src
        except Exception:
            logo_img = None
            logo_src = None
        try:
            if logo_img is not None:
                _state["logo_ref"] = logo_img  # chong GC
                logo_label = tk.Label(body, image=logo_img, bg=BG)
                logo_label.pack(pady=(_px(14), _px(4)))
            else:
                tk.Label(body, text="E", font=("Segoe UI", 64, "bold"), fg=BRAND, bg=BG).pack(pady=(_px(10), 0))
        except Exception:
            logo_label = None

        try:
            tk.Label(body, text="EDUPLAY STUDIO", font=("Segoe UI", 20, "bold"), fg=TEXT_DARK, bg=BG).pack()
            tk.Label(body, text="Học. Tạo. Chơi.", font=("Segoe UI", 11), fg=TEXT_MUTED, bg=BG).pack(pady=(0, _px(10)))
        except Exception:
            pass
        try:
            class _SplashBar:
                def __init__(self, parent):
                    self._w = float(_bar_w)
                    self._h = float(_bar_h)
                    self._r = self._h / 2.0
                    self._canvas = tk.Canvas(parent, width=int(_bar_w), height=int(_bar_h), bg=BG,
                                             highlightthickness=0, bd=0)
                    self._value = 0
                    self._mode = "indeterminate"
                    self._running = True
                    self._after_id = None
                    self._phase = 0.0
                    self._dir = 1.0
                    # Than pill dai ~30% track, keo theo duoi mo dan (comet).
                    self._pill_w = max(self._h * 2.4, self._w * 0.30)
                    self._tail_gap = max(6.0, _px(18))
                    _track_pts = self._rrect(0.0, 0.0, self._w, self._h)
                    self._track = self._canvas.create_polygon(
                        *_track_pts, fill="#EDE9FE", outline="", smooth=True)
                    self._tail = self._canvas.create_polygon(
                        *_track_pts, fill="#D8CBF8", outline="", smooth=True, state="hidden")
                    self._pill = self._canvas.create_polygon(
                        *_track_pts, fill=BRAND, outline="", smooth=True, state="hidden")

                def _rrect(self, x0, y0, x1, y1):
                    """Diem polygon cho hinh pill bo goc tron (smooth=True)."""
                    r = max(0.0, min(self._r, (x1 - x0) / 2.0, (y1 - y0) / 2.0))
                    return [
                        x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r,
                        x1, y1 - r, x1, y1, x1 - r, y1, x0 + r, y1,
                        x0, y1, x0, y1 - r, x0, y0 + r, x0, y0,
                    ]

                def _draw_pill(self, item, pos, width):
                    try:
                        self._canvas.coords(item, *self._rrect(float(pos), 0.0,
                                                               float(pos) + float(width), self._h))
                        self._canvas.itemconfigure(item, state="normal")
                    except Exception:
                        pass

                def pack(self, **kw):
                    self._canvas.pack(**kw)

                def place(self, **kw):
                    self._canvas.place(**kw)

                def start(self, _ms=12):
                    self._running = True
                    self._animate()

                def stop(self):
                    self._running = False
                    aid = self._after_id
                    self._after_id = None
                    if aid is not None:
                        try:
                            self._canvas.after_cancel(aid)
                        except Exception:
                            pass

                def _animate(self):
                    if not self._running or self._mode != "indeterminate":
                        return
                    try:
                        if not self._canvas.winfo_exists():
                            return
                    except Exception:
                        return
                    _limit = max(1.0, self._w - self._pill_w)
                    # Phase ping-pong 0 <-> 1 qua smoothstep: pill cham o hai dau,
                    # nhanh o giua -> nhay nhtruoc so voi di thang deu.
                    self._phase += 0.05 * self._dir
                    if self._phase >= 1.0:
                        self._phase = 1.0
                        self._dir = -1.0
                    elif self._phase <= 0.0:
                        self._phase = 0.0
                        self._dir = 1.0
                    _p = self._phase
                    _eased = _p * _p * (3.0 - 2.0 * _p)
                    _pos = _limit * _eased
                    self._draw_pill(self._pill, _pos, self._pill_w)
                    self._draw_pill(self._tail, max(0.0, _pos - self._tail_gap),
                                    self._pill_w * 0.72)
                    try:
                        self._after_id = self._canvas.after(16, self._animate)
                    except Exception:
                        self._after_id = None

                def configure(self, **kw):
                    self.config(**kw)

                def config(self, **kw):
                    if "mode" in kw:
                        self._mode = str(kw.get("mode") or self._mode)
                        if self._mode == "determinate":
                            self.stop()
                            try:
                                self._canvas.itemconfigure(self._tail, state="hidden")
                            except Exception:
                                pass
                    if "value" in kw:
                        try:
                            self._value = float(kw.get("value") or 0)
                        except Exception:
                            self._value = 0
                        try:
                            w = self._w
                            mx = float(kw.get("maximum", 100) or 100)
                            frac = max(0.0, min(1.0, self._value / mx if mx else 0.0))
                            self._draw_pill(self._pill, 0.0, max(self._h * 0.6, w * frac))
                        except Exception:
                            pass
                    if "maximum" in kw and "value" not in kw and self._mode == "determinate":
                        try:
                            w = self._w
                            mx = float(kw.get("maximum") or 100)
                            frac = max(0.0, min(1.0, self._value / mx if mx else 0.0))
                            self._draw_pill(self._pill, 0.0, max(self._h * 0.6, w * frac))
                        except Exception:
                            pass

                def __getitem__(self, key):
                    if key == "value":
                        return self._value
                    raise KeyError(key)

                def __setitem__(self, key, value):
                    if key == "value":
                        self.config(value=value)
                    else:
                        raise KeyError(key)

                def winfo_exists(self):
                    try:
                        return bool(self._canvas.winfo_exists())
                    except Exception:
                        return False

            bar = _SplashBar(body)
            bar.pack(pady=(_px(2), _px(4)))
            try:
                bar.start(12)
            except Exception:
                pass
        except Exception:
            bar = None
        try:
            # Chieu cao du 2 dong ngay tu dau: status doi text (starting -> done)
            # khong lam cua so cao them va khong cat chu.
            status = tk.Label(body, text=_t.get("starting", "Starting…"), font=("Segoe UI", 10), fg=TEXT_MUTED, bg=BG,
                              wraplength=max(200, _px(400)), justify="center", width=52,
            height=2)
            status.pack(pady=(0, _px(2)))

        except Exception:
            status = None

        # Animation ba cham cho dong trang thai: cat dau "…" co san trong chuoi
        # goc de so cham animation la DUY NHAT, nhu vay so cham ve duoc 0 sau
        # moi vong (truoc day chuoi goc da co "…" nen luc nao cung con cham).
        _status_base = [str(_t.get("starting", "Starting…"))]
        _dot_n = [0]
        _dots_running = [True]

        def _apply_status_text():
            try:
                if status is not None and status.winfo_exists():
                    # Cat het dau cham / “…” / space o cuoi chuoi goc.
                    _core = str(_status_base[0] or "").rstrip(".\u2026 ")
                    status.config(text=(_core + "." * _dot_n[0]) if _core else "")
            except Exception:
                pass

        def _dots_tick():
            if not _dots_running[0]:
                return
            try:
                _dead = True
                try:
                    _dead = not (status is not None and bool(status.winfo_exists()))
                except Exception:
                    _dead = True
                if not _dead:
                    _dot_n[0] = (_dot_n[0] + 1) % 4
                    _apply_status_text()
            except Exception:
                pass
            try:
                # Luon tu dat lai lich ke ca khi co loi rieng le; neu khong
                # vong lap chet dung mot lat va de lai so cham treo man hinh.
                if _dots_running[0] and bool(root.winfo_exists()):
                    root.after(430, _dots_tick)
                else:
                    _dots_running[0] = False
            except Exception:
                _dots_running[0] = False

        try:
            root.after(700, _dots_tick)
            # Chuan hoa text ban dau ngay (bo "…" goc, chua co cham).
            _apply_status_text()
        except Exception:
            pass

        # Noi dung co the cao hon khung vai pixel do lam tron DPI (font diem
        # vs pixel) -> thu nho logo de dong trang thai khong bi cat o day.
        try:
            body.update_idletasks()
            _avail = H - 2 * _pad

            def _content_bottom():
                _b = 0
                for _ch in body.winfo_children():
                    try:
                        _b = max(_b, int(_ch.winfo_y()) + int(_ch.winfo_reqheight()))
                    except Exception:
                        pass
                return _b

            _over = _content_bottom() + _px(8) - _avail
            _lf = 2
            while _over > 0 and _lf <= 12 and logo_src is not None and logo_label is not None:
                if int(logo_src.width()) // _lf < 32 or int(logo_src.height()) // _lf < 32:
                    break
                try:
                    _small = logo_src.subsample(_lf, _lf)
                except Exception:
                    break
                logo_label.configure(image=_small)
                logo_label.image = _small
                try:
                    _state["logo_ref"] = _small
                except Exception:
                    pass
                body.update_idletasks()
                _over = _content_bottom() + _px(8) - _avail
                _lf += 1
        except Exception:
            pass


        box = {"root": root, "bar": bar, "status": status, "W": W, "H": H,
               "x": x, "y": y, "scale": _scale}
        with _lock:
            _state["box"] = box
            _state["ready"] = True

        # Hien cua so voi alpha 0 roi fade in: neu Windows con chinh lai vi tri/
        # kich thuoc luc map cua so thi nguoi dung khong nhin thay cu nhay do.
        try:
            root.attributes("-alpha", 0.0)
        except Exception:
            pass
        try:
            root.deiconify()
            try:
                root.update_idletasks()
                # Ep lai geometry SAU khi window da map: mot so WM chi ap dung
                # kich thuoc khi cua so da hien len lan dau.
                root.geometry(f"{W}x{H}+{x}+{y}")
                root.update_idletasks()
            except Exception:
                pass
            try:
                root.lift()
            except Exception:
                pass
            _fade_steps = 10

            def _fade_in(step=0):
                try:
                    if not root.winfo_exists():
                        return
                    if step >= _fade_steps:
                        root.attributes("-alpha", 1.0)
                        return
                    root.attributes("-alpha", step / float(_fade_steps))
                    root.after(18, lambda: _fade_in(step + 1))
                except Exception:
                    pass

            root.after(40, _fade_in)
        except Exception:
            pass

        def _pump():
            try:
                while True:
                    try:
                        job = q.get_nowait()
                    except Exception:
                        break
                    try:
                        kind = job[0]
                        if kind == "status" and status is not None:
                            try:
                                _status_base[0] = str(job[1] or "")
                                _apply_status_text()
                            except Exception:
                                pass
                        elif kind == "abort":
                            # Nguoi dung bam nut X: destroy tren cung thread Tk.
                            _close_splash()
                            return
                        elif kind == "hide":
                            # An tam khi co cua so EduPlay khac hien (vd hop
                            # chon ngon ngu lan dau mo app).
                            try:
                                root.withdraw()
                            except Exception:
                                pass
                        elif kind == "reshow":
                            try:
                                root.deiconify()
                                root.lift()
                            except Exception:
                                pass
                        elif kind == "finish":
                            try:
                                _play_finish(root, bar, status, str(job[1] or ""))
                                root.destroy()
                            except Exception:
                                pass
                            return
                    except Exception:
                        continue
            except Exception:
                pass
            try:
                _pump_id[0] = root.after(30, _pump)
            except Exception:
                pass

        # Khoi dong pump MOT lan, chay ben trong mainloop.
        try:
            root.after(0, _pump)
        except Exception:
            pass

        try:
            root.mainloop()
        except Exception:
            pass
    finally:
        try:
            # Giai phong anh logo ngay tren thread splash de __del__
            # chay dung thread Tcl (tranh warning luc tat process).
            with _lock:
                _logo = _state.pop("logo_ref", None)
                _state.pop("icon_ref", None)
            if _logo is not None:
                try:
                    del _logo
                except Exception:
                    pass
        except Exception:
            pass
        try:
            # Xa het callback/timer dang cho tren dung thread truoc khi huy.
            if root is not None:
                try:
                    root.update_idletasks()
                except Exception:
                    pass
                try:
                    root.update()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            if root is not None:
                root.destroy()
        except Exception:
            pass

        with _lock:
            _state["ready"] = False
            _state["box"] = None


def _play_finish(root, bar, status, done_text: str) -> None:
    """Tat splash NGAY LAP TUC khi cua so chinh da hien.

    Truoc day ham nay giu man hinh them ~0.5s (sleep + fade-out theo alpha).
    Alpha-fade cua cua so Tk lam no pha tron voi nen toi phia sau va tao mot
    vang den gay kho chiu; ngoai ra nguoi dung phai cho them nua giay sau khi
    app da hien. Bay gi: dung animation, withdraw (unmap khong qua layer
    alpha) roi destroy ngay. KHONG duoc goi root.quit() o day ( xem docstring
    module ve loi Tcl_AsyncDelete tren thread khong phai main)."""
    try:
        try:
            if bar is not None:
                bar.stop()
        except Exception:
            pass
        try:
            # Dam bao cua so khong bi ket o alpha nua trai truoc khi dong.
            root.attributes("-alpha", 1.0)
        except Exception:
            pass
        try:
            root.withdraw()
        except Exception:
            pass
    except Exception:
        pass
    # Dong cua so tren cung thread Tk (an toan vi dang chay trong after-callback
    # cua chinh thread splash). Dam bao mainloop thoat thay vi treo vo han.
    try:
        root.destroy()
    except Exception:
        pass


def show() -> bool:
    """Hien splash ngay lap tuc. Tra ve True neu da bat dau hien."""
    try:
        if _disabled():
            return False
        with _lock:
            if _state.get("shown"):
                return True
            try:
                lang = _resolve_lang()
            except Exception:
                lang = "en"
            _state["lang"] = lang
            _state["shown"] = True
            _state["finished"] = False
            _state["abort"] = False
            q = _queue.Queue()
            _state["queue"] = q
        try:
            logo = _resource_path("eduplay", "resources", "icons", "icon.png")
        except Exception:
            logo = ""
        t = threading.Thread(
            target=_splash_thread_entry, args=(q, logo, lang),
            name="eduplay-instant-splash", daemon=True,
        )
        with _lock:
            _state["thread"] = t
        try:
            t.start()
        except Exception:
            with _lock:
                _state["shown"] = False
            return False
        return True
    except Exception:
        return False


def set_status(text: str) -> None:
    try:
        with _lock:
            q = _state.get("queue")
            shown = bool(_state.get("shown"))
            finished = bool(_state.get("finished"))
        if not shown or finished or q is None:
            return
        try:
            q.put_nowait(("status", str(text or "")))
        except Exception:
            pass
    except Exception:
        pass


def set_status_key(key: str) -> None:
    """Dat trang thai theo khoa i18n (starting/loading_ui/opening/done)."""
    try:
        set_status(tr(key))
    except Exception:
        pass


def _post_job(kind: str) -> None:
    try:
        with _lock:
            q = _state.get("queue")
            shown = bool(_state.get("shown"))
            finished = bool(_state.get("finished"))
        if not shown or finished or q is None:
            return
        try:
            q.put_nowait((kind, ""))
        except Exception:
            pass
    except Exception:
        pass


def hide() -> None:
    """An tam splash khi co cua so EduPlay khac hien (vd hop chon ngon ngu).
    Thread van song; goi reshow() de hien lai, finish() de ket thuc."""
    _post_job("hide")


def reshow() -> None:
    """Hien lai splash sau khi cua so khac dong."""
    _post_job("reshow")


def set_progress(value) -> None:  # giu API, hien tai dung indeterminate
    try:
        set_status("")
    except Exception:
        pass


def finish(done_text=None) -> None:
    """Chay hieu ung ket thuc roi tat splash. Khong bao gio raise/block lau."""
    try:
        if done_text is None:
            try:
                done_text = tr("done")
            except Exception:
                done_text = "Done!"
    except Exception:
        done_text = "Done!"
    try:
        with _lock:
            q = _state.get("queue")
            shown = bool(_state.get("shown"))
            if not shown or _state.get("finished"):
                return
            _state["finished"] = True
        if q is None:
            return
        try:
            q.put_nowait(("finish", str(done_text or "")))
        except Exception:
            pass
        # cho hieu ung fade xong (toi da ~1.5s), khong block app
        try:
            t = None
            with _lock:
                t = _state.get("thread")
            if t is not None and t.is_alive():
                t.join(timeout=1.5)
        except Exception:
            pass
    except Exception:
        pass


def _abort_and_join(timeout: float = 4.0) -> bool:
    """Buoc splash Tk huy root tren DUNG thread tao no, roi join.

    Bat buoc khi app ket thuc khong qua finish(): interpreter thi giai phong
    Tk root o main thread, Tk in 'Tcl_AsyncDelete: async handler deleted by
    the wrong thread' va co the lam crash process ngay luc thoat.
    """
    try:
        with _lock:
            q = _state.get("queue")
            t = _state.get("thread")
            _state["abort"] = True
        if t is None:
            return True
        try:
            if t.is_alive() and q is not None:
                q.put_nowait(("abort", ""))
        except Exception:
            pass
        try:
            t.join(timeout=timeout)
        except Exception:
            pass
        try:
            return not t.is_alive()
        except Exception:
            return True
    except Exception:
        return False


try:
    import atexit as _atexit

    _atexit.register(_abort_and_join)
except Exception:
    pass