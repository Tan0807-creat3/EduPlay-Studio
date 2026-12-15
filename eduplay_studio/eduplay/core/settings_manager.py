"""
Settings Manager - Handles application settings and API keys
"""

import os
import sys
import json
import base64
import copy
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

from eduplay.core.path_resolver import PathResolver


def _resolve_documents_directory() -> Path:
    """Return the user's Documents directory (OneDrive-aware, handles all Windows cases)."""
    try:
        return PathResolver.resolve_documents()
    except Exception:
        pass
    # Fallback - should not happen, but keep for safety
    try:
        return PathResolver._resolve_documents_with_fallback()
    except Exception:
        pass
    if os.name == "nt":
        try:
            import ctypes
            import uuid

            guid_bytes = uuid.UUID("{FDD39AD0-238F-46AF-ADB4-6C85480369C7}").bytes_le
            guid_buf = (ctypes.c_ubyte * 16).from_buffer_copy(guid_bytes)
            path_ptr = ctypes.c_void_p()
            hr = ctypes.windll.shell32.SHGetKnownFolderPath(
                ctypes.cast(guid_buf, ctypes.c_void_p), 0, None, ctypes.byref(path_ptr)
            )
            if hr == 0 and path_ptr.value:
                result = ctypes.wstring_at(path_ptr.value)
                try:
                    ctypes.windll.ole32.CoTaskMemFree(path_ptr)
                except Exception:
                    pass
                if result:
                    return Path(result)
        except Exception:
            pass
        user_profile = os.environ.get("USERPROFILE") or ""
        if user_profile:
            return Path(user_profile) / "Documents"
    home = os.environ.get("HOME") or ""
    if home:
        return Path(home) / "Documents"
    return Path.home() / "Documents"


class SettingsManager:
    """Manages application settings and API keys"""

    SECRET_PREFIX = "enc_v1:"
    RC2_HEADER_TOKEN = "v1.0.0 RC2"
    RC2_HEADER_LINE = "// v1.0.0 RC2\n"

    # File state is shared between the (potentially thousands of) short-lived
    # instances the UI creates while building screens: reading + parsing +
    # DPAPI-decrypting settings.json once per widget cost ~8ms apiece and
    # dominated app startup.  Instances reuse a deepcopy of the last loaded
    # state while the file (mtime+size) is unchanged; the cache is refreshed
    # on every save_settings().
    _shared_state: dict = {}

    def _cache_stamp(self):
        try:
            st = self.settings_file.stat()
            return (st.st_mtime_ns, st.st_size)
        except Exception:
            return None

    def _cache_store(self):
        try:
            SettingsManager._shared_state[str(self.settings_dir)] = (
                self._cache_stamp(),
                copy.deepcopy(self.settings),
                list(self._settings_file_header_lines or []),
                bool(self._has_rc2_header),
                bool(self._needs_rc2_whats_new),
                bool(self._settings_file_existed_on_load),
            )
        except Exception:
            pass

    def __init__(self, settings_dir: Path | None = None):
        """Initialize settings manager"""
        self.settings_dir = settings_dir or self._get_settings_directory()
        self._explicit_settings_dir = settings_dir is not None
        self.settings_file = self.settings_dir / "settings.json"
        self.settings = {}
        self._settings_file_header_lines: list[str] = []
        self._has_rc2_header = False
        self._needs_rc2_whats_new = False
        self._settings_file_existed_on_load = False  # RC2 WhatsNew removed
        cached = SettingsManager._shared_state.get(str(self.settings_dir))
        if cached is not None and cached[0] is not None and cached[0] == self._cache_stamp():
            try:
                self.settings = copy.deepcopy(cached[1])
                self._settings_file_header_lines = list(cached[2])
                self._has_rc2_header = cached[3]
                self._needs_rc2_whats_new = cached[4]
                self._settings_file_existed_on_load = bool(cached[5])
                # Instance trước có thể đã TỰ TẠO file (lần đầu chạy) — file
                # giờ có thật trên đĩa nên instance này phải thấy "đã tồn
                # tại khi load", nếu không luồng first-time sẽ bị che mất.
                if not self._settings_file_existed_on_load:
                    try:
                        self._settings_file_existed_on_load = bool(
                            self.settings_file.exists()
                        )
                    except Exception:
                        pass
                return
            except Exception:
                pass
        self.load_settings()
        # Ensure settings.json file exists with default structure if it was just created
        # (happens when the file didn't exist before launch on a fresh install or after reset)
        if not self.settings_file.exists():
            try:
                self.settings_file.parent.mkdir(parents=True, exist_ok=True)
                # Write default settings structure
                default_settings = self._get_default_settings()
                self._atomic_write_json(self.settings_file, default_settings)
                self._settings_file_existed_on_load = False
                # Reload settings from the newly created file, but preserve first-run flag
                self.load_settings()
                self._settings_file_existed_on_load = False
                # Write to all candidate locations (OneDrive + local) so settings
                # are available regardless of which path resolves on this machine.
                try:
                    self.save_settings()
                except Exception:
                    pass
            except Exception:
                # Fallback: try current directory
                try:
                    fallback = Path(os.getcwd()) / ".eduplay_settings" / "settings.json"
                    fallback.parent.mkdir(parents=True, exist_ok=True)
                    default_settings = self._get_default_settings()
                    self._atomic_write_json(fallback, default_settings)
                    self.settings_file = fallback
                    self.settings_dir = fallback.parent
                    self._settings_file_existed_on_load = False
                    # Reload from fallback
                    self.load_settings()
                    self._settings_file_existed_on_load = False
                    try:
                        self.save_settings()
                    except Exception:
                        pass
                except Exception:
                    pass
        self._cache_store()
    
    def _get_settings_directory(self) -> Path:
        """Get the settings directory path"""
        try:
            settings_dir = _resolve_documents_directory() / "EduPlay" / "Settings"
        except Exception:
            try:
                settings_dir = PathResolver.resolve_settings_dir()
            except Exception:
                try:
                    user_profile = os.environ.get('USERPROFILE') or os.environ.get('HOME')
                    base = Path(user_profile) if user_profile else Path(os.getcwd())
                    settings_dir = base / "EduPlay" / "Settings"
                except Exception:
                    settings_dir = Path(os.getcwd()) / ".eduplay_settings"
        try:
            settings_dir.mkdir(parents=True, exist_ok=True)
        except Exception:
            settings_dir = Path(os.getcwd()) / ".eduplay_settings"
            settings_dir.mkdir(parents=True, exist_ok=True)
        return settings_dir

    def _is_sensitive_path(self, key: str) -> bool:
        return (
            key == "ai_settings.proxy_token"
            or key == "device_auth.device_key"
            or key == "puter_ai.api_key"
            or key.startswith("api_keys.")
            or key.startswith("api_keys_pool.")
        )

    def _protect_secret_text(self, value: Any) -> str:
        text = str(value or "").strip()
        if not text:
            return ""
        if text.startswith(self.SECRET_PREFIX):
            return text
        try:
            from eduplay.core.dpapi import protect as _dpapi_protect
        except Exception:
            _dpapi_protect = None  # type: ignore
        if _dpapi_protect is None or sys.platform != "win32":
            return text
        try:
            blob = _dpapi_protect(text.encode("utf-8"))
            return self.SECRET_PREFIX + base64.b64encode(blob).decode("ascii")
        except Exception:
            return text

    def _unprotect_secret_text(self, value: Any) -> str:
        text = str(value or "").strip()
        if not text or not text.startswith(self.SECRET_PREFIX):
            return text
        payload = text[len(self.SECRET_PREFIX) :].strip()
        if not payload:
            return ""
        try:
            from eduplay.core.dpapi import unprotect as _dpapi_unprotect
        except Exception:
            _dpapi_unprotect = None  # type: ignore
        if _dpapi_unprotect is None or sys.platform != "win32":
            return ""
        try:
            blob = base64.b64decode(payload)
            plain = _dpapi_unprotect(blob)
            return plain.decode("utf-8", errors="ignore").strip()
        except Exception:
            return ""

    def _encrypt_sensitive_value(self, key: str, value: Any) -> Any:
        if not self._is_sensitive_path(key):
            return value
        if key.startswith("api_keys_pool."):
            if not isinstance(value, list):
                return []
            return [self._protect_secret_text(item) for item in value if str(item or "").strip()]
        return self._protect_secret_text(value)

    def _decrypt_sensitive_value(self, key: str, value: Any) -> Any:
        if not self._is_sensitive_path(key):
            return value
        if key.startswith("api_keys_pool."):
            if not isinstance(value, list):
                return []
            out = []
            for item in value:
                plain = self._unprotect_secret_text(item)
                if plain:
                    out.append(plain)
                elif str(item or "").strip() and not str(item).startswith(self.SECRET_PREFIX):
                    out.append(str(item).strip())
            return out
        plain = self._unprotect_secret_text(value)
        if plain:
            return plain
        return str(value or "").strip() if not str(value or "").startswith(self.SECRET_PREFIX) else ""

    def _public_value_for_key(self, key: str, value: Any) -> Any:
        if key == "ai_settings" and isinstance(value, dict):
            out = copy.deepcopy(value)
            if "proxy_token" in out:
                out["proxy_token"] = self._decrypt_sensitive_value("ai_settings.proxy_token", out.get("proxy_token", ""))
            return out
        if key == "device_auth" and isinstance(value, dict):
            out = copy.deepcopy(value)
            if "device_key" in out:
                out["device_key"] = self._decrypt_sensitive_value("device_auth.device_key", out.get("device_key", ""))
            return out
        if key == "puter_ai" and isinstance(value, dict):
            out = copy.deepcopy(value)
            if "api_key" in out:
                out["api_key"] = self._decrypt_sensitive_value("puter_ai.api_key", out.get("api_key", ""))
            return out
        if key == "api_keys" and isinstance(value, dict):
            out = {}
            for service, secret in value.items():
                out[service] = self._decrypt_sensitive_value(f"api_keys.{service}", secret)
            return out
        if key == "api_keys_pool" and isinstance(value, dict):
            out = {}
            for service, secret_list in value.items():
                out[service] = self._decrypt_sensitive_value(f"api_keys_pool.{service}", secret_list)
            return out
        return value

    def _migrate_sensitive_settings(self) -> bool:
        changed = False

        api_keys = self.settings.get("api_keys")
        if isinstance(api_keys, dict):
            for service, secret in list(api_keys.items()):
                encrypted = self._encrypt_sensitive_value(f"api_keys.{service}", secret)
                if encrypted != secret:
                    api_keys[service] = encrypted
                    changed = True

        api_key_pools = self.settings.get("api_keys_pool")
        if isinstance(api_key_pools, dict):
            for service, secrets in list(api_key_pools.items()):
                encrypted = self._encrypt_sensitive_value(f"api_keys_pool.{service}", secrets)
                if encrypted != secrets:
                    api_key_pools[service] = encrypted
                    changed = True

        ai_settings = self.settings.get("ai_settings")
        if isinstance(ai_settings, dict) and "proxy_token" in ai_settings:
            secret = ai_settings.get("proxy_token", "")
            encrypted = self._encrypt_sensitive_value("ai_settings.proxy_token", secret)
            if encrypted != secret:
                ai_settings["proxy_token"] = encrypted
                changed = True

        device_auth = self.settings.get("device_auth")
        if isinstance(device_auth, dict) and "device_key" in device_auth:
            secret = device_auth.get("device_key", "")
            encrypted = self._encrypt_sensitive_value("device_auth.device_key", secret)
            if encrypted != secret:
                device_auth["device_key"] = encrypted
                changed = True

        puter_ai = self.settings.get("puter_ai")
        if isinstance(puter_ai, dict) and "api_key" in puter_ai:
            secret = puter_ai.get("api_key", "")
            encrypted = self._encrypt_sensitive_value("puter_ai.api_key", secret)
            if encrypted != secret:
                puter_ai["api_key"] = encrypted
                changed = True

        return changed
    
    def load_settings(self):
        """Load settings from file - OneDrive-aware with Files On-Demand hydration."""
        migrated = False
        try:
            # Ensure file is hydrated if on OneDrive (resolve via PathResolver)
            try:
                rp = PathResolver.resolve_user_file(str(self.settings_file))
                if rp and rp.exists():
                    self.settings_file = rp
                else:
                    rp2 = PathResolver.resolve_user_file_any(str(self.settings_file))
                    if rp2 and rp2.exists():
                        self.settings_file = rp2
            except Exception:
                pass
            # Resolve to an existing settings file (primary or fallback candidates)
            _resolved_settings_file = None
            if self.settings_file.exists():
                _resolved_settings_file = self.settings_file
            elif not getattr(self, "_explicit_settings_dir", False):
                for _cand in self._candidate_settings_files():
                    try:
                        if _cand.exists():
                            _resolved_settings_file = _cand
                            break
                    except Exception:
                        pass
            if _resolved_settings_file is not None:
                if _resolved_settings_file != self.settings_file:
                    self.settings_file = _resolved_settings_file
                    self.settings_dir = _resolved_settings_file.parent
                self._settings_file_existed_on_load = True
                raw_text = ""
                try:
                    # Try resolver-aware open first (handles cloud hydration, long path)
                    try:
                        raw_text = PathResolver.read_text_with_resolution(
                            str(self.settings_file),
                            encoding="utf-8",
                        )
                        if raw_text is None:
                            raise ValueError("resolver read returned None")
                    except Exception:
                        with open(self.settings_file, "r", encoding="utf-8") as f:
                            raw_text = f.read()
                except Exception:
                    # OneDrive may still be syncing; try again with a small backoff
                    import time
                    hydrated = False
                    for _ in range(3):
                        try:
                            time.sleep(0.1)
                            raw_text = PathResolver.read_text_with_resolution(
                                str(self.settings_file),
                                encoding="utf-8",
                            )
                            if raw_text is None:
                                raise ValueError("resolver read returned None")
                            hydrated = True
                            break
                        except Exception:
                            try:
                                with open(self.settings_file, "r", encoding="utf-8") as f:
                                    raw_text = f.read()
                                hydrated = True
                                break
                            except Exception:
                                continue
                    if not hydrated:
                        raise
                header, body = self._split_settings_text(raw_text)
                self._settings_file_header_lines = header
                self._has_rc2_header = self._has_header_token(header, self.RC2_HEADER_TOKEN) if hasattr(self, "_has_header_token") else False
                data = json.loads(body or "{}")
                if not isinstance(data, dict):
                    data = {}
                self.settings = data
                migrated = self._migrate_sensitive_settings()
                self._needs_rc2_whats_new = (not self._has_rc2_header)
            else:
                # Create default settings
                self._settings_file_existed_on_load = False
                self.settings = self._get_default_settings()
                try:
                    self.settings_dir.mkdir(parents=True, exist_ok=True)
                except Exception:
                    pass
                self.save_settings()
                self._needs_rc2_whats_new = False
        except Exception as e:
            print(f"Error loading settings: {e}")
            self.settings = self._get_default_settings()
            self._settings_file_existed_on_load = False
            self._needs_rc2_whats_new = False

        try:
            changed = False
            ai_settings = self.settings.get("ai_settings", {}) if isinstance(self.settings, dict) else {}
            if not isinstance(ai_settings, dict):
                ai_settings = {}
                changed = True
            if "allow_internet" not in ai_settings:
                ai_settings["allow_internet"] = True
                changed = True
            if "allow_image_download" not in ai_settings:
                ai_settings["allow_image_download"] = True
                changed = True
            if "request_timeout_sec" not in ai_settings:
                ai_settings["request_timeout_sec"] = 600
                changed = True
            if not bool(ai_settings.get("_user_set", False)):
                if bool(ai_settings.get("allow_internet", False)) is not True:
                    ai_settings["allow_internet"] = True
                    changed = True
                if bool(ai_settings.get("allow_image_download", False)) is not True:
                    ai_settings["allow_image_download"] = True
                    changed = True
            self.settings["ai_settings"] = ai_settings
            if changed or migrated:
                try:
                    self.settings["modified_at"] = datetime.now().isoformat()
                except Exception:
                    pass
                self.save_settings()
        except Exception:
            pass
    
    def _candidate_settings_files(self) -> list[Path]:
        """Return primary + fallback settings paths for robust read/write."""
        candidates: list[Path] = []
        seen: set[str] = set()

        def _add(p: Any) -> None:
            try:
                pp = Path(p)
                key = str(pp).strip().lower()
                if not key or key in seen:
                    return
                seen.add(key)
                candidates.append(pp)
            except Exception:
                pass

        _add(self.settings_file)
        try:
            _add(PathResolver.resolve_settings_dir() / "settings.json")
        except Exception:
            pass
        # Local fallbacks for machines where Documents/OneDrive is unavailable
        try:
            local_app = os.environ.get("LOCALAPPDATA") or ""
            if local_app:
                _add(Path(local_app) / "EduPlay" / "Settings" / "settings.json")
        except Exception:
            pass
        try:
            user_profile = os.environ.get("USERPROFILE") or os.environ.get("HOME") or ""
            if user_profile:
                _add(Path(user_profile) / "Documents" / "EduPlay" / "Settings" / "settings.json")
        except Exception:
            pass
        try:
            _add(Path(os.getcwd()) / ".eduplay_settings" / "settings.json")
        except Exception:
            pass
        return candidates

    def _atomic_write_json(self, target: Path, payload: dict) -> bool:
        """Write JSON atomically; returns True on success."""
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
        tmp = target.with_name(target.name + ".tmp")
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                try:
                    self._rewrite_secret_refs_in_memory()
                except Exception:
                    pass
                for ln in (self._settings_file_header_lines or []):
                    if ln is None:
                        continue
                    try:
                        s = str(ln)
                    except Exception:
                        s = ""
                    if not s.endswith("\n"):
                        s += "\n"
                    f.write(s)
                json.dump(payload, f, indent=2, ensure_ascii=False)
            try:
                os.replace(str(tmp), str(target))
            except Exception:
                import shutil
                shutil.copy2(str(tmp), str(target))
                try:
                    tmp.unlink(missing_ok=True)
                except Exception:
                    pass
            return True
        except Exception as e:
            try:
                if tmp.exists():
                    tmp.unlink(missing_ok=True)
            except Exception:
                pass
            print(f"Error saving settings to {target}: {e}")
            return False

    def save_settings(self):
        """Save settings to file - robust across OneDrive/non-OneDrive machines."""
        try:
            public_settings = self._public_settings_for_disk(self.settings)
        except Exception:
            public_settings = self.settings if isinstance(self.settings, dict) else {}

        saved_any = False
        primary = self.settings_file
        candidates = [] if getattr(self, "_explicit_settings_dir", False) else self._candidate_settings_files()

        # Always try primary first
        if self._atomic_write_json(primary, public_settings):
            saved_any = True

        # Also write to other candidates to keep them in sync (best-effort).
        for cand in candidates:
            try:
                if cand == primary:
                    continue
                if self._atomic_write_json(cand, public_settings):
                    saved_any = True
            except Exception:
                pass

        if not saved_any and not getattr(self, "_explicit_settings_dir", False):
            try:
                fallback = Path(os.getcwd()) / ".eduplay_settings" / "settings.json"
                if self._atomic_write_json(fallback, public_settings):
                    self.settings_file = fallback
                    self.settings_dir = fallback.parent
                    saved_any = True
            except Exception:
                pass

        if saved_any:
            try:
                self._cache_store()
            except Exception:
                pass
        else:
            print("Error saving settings: all candidate locations failed")

    def _split_settings_text(self, raw_text: str) -> tuple[list[str], str]:
        lines = (raw_text or "").splitlines(True)
        header: list[str] = []
        i = 0
        while i < len(lines):
            ln = lines[i]
            s = str(ln or "")
            stripped = s.strip()
            if not stripped:
                header.append(s)
                i += 1
                continue
            if stripped.startswith("//") or stripped.startswith("#"):
                header.append(s)
                i += 1
                continue
            break
        json_text = "".join(lines[i:]).strip()
        return header, json_text

    def _header_has_token(self, header_lines: list[str], token: str) -> bool:
        t = str(token or "").strip().lower()
        if not t:
            return False
        for ln in header_lines or []:
            if t in str(ln or "").lower():
                return True
        return False

    def needs_rc2_whats_new(self) -> bool:
        return False  # Removed What's New RC2 feature

    @property
    def settings_file_existed(self) -> bool:
        """True if settings.json already existed when SettingsManager was initialized."""
        return bool(getattr(self, "_settings_file_existed_on_load", False))

    def should_run_first_time_flow(self) -> bool:
        """True while the user has never completed first-run onboarding.

        The `first_run` flag (cleared on onboarding completion) is the
        source of truth - NOT file existence. A settings file may exist
        with first_run still true when a previous launch crashed (or was
        closed) before onboarding finished; those users must still be
        prompted (e.g. language choice) instead of silently booting
        defaults.
        """
        try:
            return bool(self.get("first_run", True))
        except Exception:
            return True

    def ensure_rc2_header(self):
        return  # Removed What's New RC2 feature
    
    def _get_default_settings(self) -> Dict[str, Any]:
        """Get default settings"""
        return {
            "app_language": "en",
            "theme": "light",
            "brand_color": "#10B981",
            "first_run": True,
            "intro_credits_shown": False,
            "auto_save": True,
            "auto_save_interval": 300,  # 5 minutes
            "notifications": {
                "system_enabled": True,
                "only_when_background": False
            },
            "accessibility": {
                "ui_scale": 100,
                "high_contrast": False,
                "reduce_motion": False
            },
            "recent_projects": [],
            "max_recent_projects": 10,
            "ai_settings": {
                "allow_internet": True,
                "allow_image_download": True,
                "request_timeout_sec": 600,
                "server_base_url": "https://eduplay-ai.onrender.com/openai/v1",
                "_user_set": False
            },
            "device_auth": {
                "device_key": "",
                "device_id": "",
                "machine_fingerprint": "",
                "last_bound_at": ""
            },
            "puter_ai": {
                "api_key": "",
                "enabled": True
            },
            "ppt_addin": {
                "auto_install_on_new_machine": True,
                "vsto_display_name": "EduPlay PowerPoint Add-in",
                "vsto_msi_filename": "EduPlayPowerPointAddin.msi",
                "installed_once": False,
                "version": "",
                "auto_seed_trusted_slides": True,
                "trusted_seed_done": False,
                "auto_seed_from_powerpoint_mru": True,
                "powerpoint_mru_poll_sec": 30,
                "last_mru_source": "",
                "mru_open_set_limit": 3,
                "trusted_cache_max_files": 3,
                "trusted_cache_max_file_mb": 0,
                "trusted_cache_use_hardlink": True,
                "trusted_cache_cleanup_mode": "mru_only"
            },
            "editor_settings": {
                "font_size": 12,
                "font_family": "Times New Roman",
                "show_line_numbers": True,
                "auto_complete": True,
                "spell_check": True
            },
            "auto_update": {
                "enable": True,
                "check_interval_hours": 24
            },
            "game_defaults": {
                "quiz_time_per_question": 30,
                "fishing_speed": 5,
                "memory_flip_delay": 1000,
                "show_explanations": True,
                "randomize_questions": True,
                "points_per_question": 10,
                "auto_points_enabled": False,
                "time_limit_enabled": True,
                "cute_effects": True
            },
            "created_at": datetime.now().isoformat(),
            "modified_at": datetime.now().isoformat()
        }
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get setting value by key (supports dot notation)"""
        keys = key.split('.')
        value = self.settings
        
        try:
            for k in keys:
                value = value[k]
            if self._is_sensitive_path(key):
                return self._decrypt_sensitive_value(key, value)
            return self._public_value_for_key(key, value)
        except (KeyError, TypeError):
            return default
    
    def set(self, key: str, value: Any):
        """Set setting value by key (supports dot notation)"""
        keys = key.split('.')
        settings = self.settings
        
        # Navigate to the parent of the target key
        for k in keys[:-1]:
            if k not in settings:
                settings[k] = {}
            settings = settings[k]
        
        # Set the value
        if self._is_sensitive_path(key):
            value = self._encrypt_sensitive_value(key, value)
        settings[keys[-1]] = value
        self._migrate_sensitive_settings()
        self.settings["modified_at"] = datetime.now().isoformat()
        self.save_settings()
    
    def get_api_key(self, service: str) -> str:
        """Get API key for a service"""
        val = self.get(f"api_keys.{service}", "")
        if val:
            # Strict sanitization
            import re
            return re.sub(r'[^a-zA-Z0-9_\-\.]', '', str(val))
        return ""
    
    def get_api_key_pool(self, service: str) -> list[str]:
        try:
            raw = self.get(f"api_keys_pool.{service}", [])
        except Exception:
            raw = []
        if not isinstance(raw, list):
            return []
        out: list[str] = []
        try:
            import re
            for v in raw:
                s = re.sub(r'[^a-zA-Z0-9_\-\.]', '', str(v or ""))
                if s.strip():
                    out.append(s.strip())
        except Exception:
            for v in raw:
                try:
                    s2 = str(v or "").strip()
                except Exception:
                    s2 = ""
                if s2:
                    out.append(s2)
        return out

    def set_api_key(self, service: str, api_key: str):
        """Set API key for a service"""
        if api_key:
            # Strict sanitization
            import re
            api_key = re.sub(r'[^a-zA-Z0-9_\-\.]', '', str(api_key))
        self.set(f"api_keys.{service}", api_key)

    def set_api_key_pool(self, service: str, api_keys: list[str]):
        items: list[str] = []
        try:
            import re
            for k in api_keys or []:
                s = re.sub(r'[^a-zA-Z0-9_\-\.]', '', str(k or ""))
                if s.strip():
                    items.append(s.strip())
        except Exception:
            for k in api_keys or []:
                try:
                    s2 = str(k or "").strip()
                except Exception:
                    s2 = ""
                if s2:
                    items.append(s2)
        self.set(f"api_keys_pool.{service}", items)
    
    def has_api_key(self, service: str) -> bool:
        """Check if API key exists for a service"""
        key = self.get_api_key(service)
        if key and key.strip():
            return True
        try:
            pool = self.get_api_key_pool(service)
            if pool:
                return True
        except Exception:
            pass
        try:
            env_map = {
                "google_gemini": ["EDUPLAY_GEMINI_API_KEY", "EDUPLAY_GEMINI_FREE_KEY"],
                "openai": ["OPENAI_API_KEY"],
                "groq": ["GROQ_API_KEY", "EDUPLAY_GROQ_API_KEY", "GROQ_API_KEYS", "EDUPLAY_GROQ_API_KEYS"],
            }
            candidates = env_map.get(service, [])
            for var in candidates:
                val = os.getenv(var, '')
                if val and val.strip():
                    return True
        except Exception:
            pass
        return False
    
    def get_ai_settings(self) -> Dict[str, Any]:
        """Get AI settings"""
        return self.get("ai_settings", {})
    
    def set_ai_settings(self, settings: Dict[str, Any]):
        """Set AI settings"""
        self.set("ai_settings", settings)
    
    def get_language(self) -> str:
        """Get application language"""
        return self.get("app_language", "en")
    
    def set_language(self, language: str):
        """Set application language"""
        self.set("app_language", language)
        try:
            from eduplay.core.i18n import I18n
            I18n.set_locale(language)
        except Exception:
            pass

    def get_device_name(self) -> str:
        """Ten than thien cua may (user tu dat, mac dinh = ten may Windows)."""
        try:
            saved = str(self.get("device_name", "") or "").strip()
        except Exception:
            saved = ""
        if saved:
            return saved[:60]
        try:
            import platform as _platform

            node = str(_platform.node() or "").strip()
            if node:
                return node[:60]
        except Exception:
            pass
        return ""

    def set_device_name(self, name: str):
        """Set device friendly name"""
        try:
            self.set("device_name", str(name or "").strip()[:60])
        except Exception:
            pass
    
    def get_theme(self) -> str:
        """Get application theme"""
        return self.get("theme", "light")
    
    def set_theme(self, theme: str):
        """Set application theme"""
        self.set("theme", theme)
    
    def add_recent_project(self, project_id: str, project_name: str):
        """Add project to recent projects list"""
        recent = self.get("recent_projects", [])
        
        # Remove if already exists
        recent = [p for p in recent if p.get("id") != project_id]
        
        # Add to beginning
        recent.insert(0, {
            "id": project_id,
            "name": project_name,
            "opened_at": datetime.now().isoformat()
        })
        
        # Keep only max items
        max_recent = self.get("max_recent_projects", 10)
        recent = recent[:max_recent]
        
        self.set("recent_projects", recent)
    
    def get_recent_projects(self) -> list:
        """Get recent projects list"""
        return self.get("recent_projects", [])
    
    def get_editor_settings(self) -> Dict[str, Any]:
        """Get editor settings"""
        return self.get("editor_settings", {})
    
    def set_editor_settings(self, settings: Dict[str, Any]):
        """Set editor settings"""
        self.set("editor_settings", settings)

    def get_accessibility_settings(self) -> Dict[str, Any]:
        raw = self.get("accessibility", {}) or {}
        if not isinstance(raw, dict):
            raw = {}
        return {
            "ui_scale": int(raw.get("ui_scale", 100) or 100),
            "high_contrast": bool(raw.get("high_contrast", False)),
            "reduce_motion": bool(raw.get("reduce_motion", False)),
        }

    def set_accessibility_settings(self, settings: Dict[str, Any]):
        current = self.get_accessibility_settings()
        if isinstance(settings, dict):
            current.update(settings)
        try:
            current["ui_scale"] = max(90, min(150, int(current.get("ui_scale", 100) or 100)))
        except Exception:
            current["ui_scale"] = 100
        current["high_contrast"] = bool(current.get("high_contrast", False))
        current["reduce_motion"] = bool(current.get("reduce_motion", False))
        self.set("accessibility", current)
    
    def get_game_defaults(self) -> Dict[str, Any]:
        """Get game default settings"""
        return self.get("game_defaults", {})
    
    def set_game_defaults(self, settings: Dict[str, Any]):
        """Set game default settings"""
        self.set("game_defaults", settings)
    
    def reset_to_defaults(self):
        """Reset all settings to defaults"""
        self.settings = self._get_default_settings()
        self.save_settings()
    
    def export_settings(self, file_path: str):
        """Export settings to file"""
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error exporting settings: {e}")
    
    def import_settings(self, file_path: str):
        """Import settings from file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                imported_settings = json.load(f)
            
            # Merge with current settings
            self.settings.update(imported_settings)
            self._migrate_sensitive_settings()
            self.settings["modified_at"] = datetime.now().isoformat()
            self.save_settings()
            
        except Exception as e:
            print(f"Error importing settings: {e}")
    
    def get_all_settings(self) -> Dict[str, Any]:
        """Get all settings"""
        return self.settings.copy()
    
    def validate_api_key(self, service: str, api_key: str) -> bool:
        """Validate API key format (basic validation)"""
        if not api_key or not api_key.strip():
            return False
        
        # Basic validation for different services
        if service == "google_gemini":
            # Google Gemini API keys typically start with "AIza"
            return api_key.startswith("AIza") and len(api_key) > 30
        elif service == "openai":
            # OpenAI API keys typically start with "sk-"
            return api_key.startswith("sk-") and len(api_key) > 20
        elif service == "groq":
            return api_key.startswith("gsk_") and len(api_key) > 20
        else:
            # Generic validation - non-empty and reasonable length
            return len(api_key.strip()) > 10
"""
Nguyen-Thanh-Tan ¬_¬
"""
