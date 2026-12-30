import base64
import hashlib
import hmac
import json
import math
import os
import re
import secrets
import shutil
import sqlite3
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

from proyectos import safe_user_storage_dir


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("CLIPSBOT_DATA_DIR") or str(BASE_DIR)).resolve()
SAAS_DB_FILE = DATA_DIR / "clipsbot_saas.db"
OAUTH_CONFIG_FILE = DATA_DIR / "oauth_clients.json"
VODS_DOWNLOAD_DIR = DATA_DIR / "vods_descargados"

MAX_UPLOAD_MB_BY_PLAN = {
    "free": 2048,    # 2 GB
    "plus": 15360,   # 15 GB
    "pro": 40960,    # 40 GB
}
MAX_ACTIVE_JOBS_BY_PLAN = {
    "free": 1,
    "plus": 2,
    "pro": 4,
}


def is_headless_mode() -> bool:
    return str(os.environ.get("CLIPSBOT_HEADLESS", "")).strip().lower() in ("1", "true", "yes")


def is_billing_enforced() -> bool:
    return str(os.environ.get("CLIPSBOT_BILLING_ENFORCED", "")).strip().lower() in ("1", "true", "yes")


def _token_secret_key() -> bytes:
    raw = str(os.environ.get("CLIPSBOT_TOKEN_SECRET") or "clipsbot-local-dev-secret-change-in-prod")
    return hashlib.sha256(raw.encode("utf-8")).digest()


def _keystream(key: bytes, nonce: bytes, length: int) -> bytes:
    out = bytearray()
    counter = 0
    while len(out) < length:
        blk = hmac.new(key, nonce + counter.to_bytes(4, "big"), hashlib.sha256).digest()
        out.extend(blk)
        counter += 1
    return bytes(out[:length])


def _encrypt_secret(plaintext: str) -> str:
    txt = str(plaintext or "")
    if not txt:
        return ""
    if txt.startswith("enc1:"):
        return txt
    key = _token_secret_key()
    nonce = secrets.token_bytes(16)
    pt = txt.encode("utf-8")
    ks = _keystream(key, nonce, len(pt))
    ct = bytes(a ^ b for a, b in zip(pt, ks))
    mac = hmac.new(key, nonce + ct, hashlib.sha256).digest()[:16]
    blob = base64.urlsafe_b64encode(nonce + mac + ct).decode("ascii")
    return f"enc1:{blob}"


def _decrypt_secret(stored: str) -> str:
    txt = str(stored or "")
    if not txt:
        return ""
    if not txt.startswith("enc1:"):
        return txt
    try:
        raw = base64.urlsafe_b64decode(txt[5:].encode("ascii"))
        nonce, mac, ct = raw[:16], raw[16:32], raw[32:]
        key = _token_secret_key()
        expected_mac = hmac.new(key, nonce + ct, hashlib.sha256).digest()[:16]
        if not hmac.compare_digest(mac, expected_mac):
            return ""
        ks = _keystream(key, nonce, len(ct))
        return bytes(a ^ b for a, b in zip(ct, ks)).decode("utf-8")
    except Exception:
        return ""

PLANS: dict[str, dict[str, Any]] = {
    "free": {
        "id": "free",
        "name": "Plan Gratuito",
        "price_monthly_usd": 0,
        "monthly_minutes": 60,
        "max_social_accounts": 0,
        "max_resolution": "720p",
        "max_fps": 30,
        "watermark": True,
        "pro_edit_enabled": False,
        "text_behind_enabled": False,
        "allowed_framings": ["split", "gameplay"],
        "max_framings_count": 1,
        "allowed_sub_styles": ["dinamico", "limpio", "caja"],
        "recap_169_enabled": True,
        "summary": "60 min/mes · 1 encuadre · 3 estilos de subtítulos · máx 720p 30fps con marca de agua · sin redes vinculadas",
    },
    "plus": {
        "id": "plus",
        "name": "Plan Plus",
        "price_monthly_usd": 19,
        "monthly_minutes": 2880,
        "max_social_accounts": 3,
        "max_resolution": "1080p",
        "max_fps": 60,
        "watermark": False,
        "pro_edit_enabled": True,
        "text_behind_enabled": True,
        "allowed_framings": ["split", "gameplay", "gameplay_blur"],
        "max_framings_count": 3,
        "allowed_sub_styles": None,  # Todos
        "recap_169_enabled": True,
        "summary": "2,880 min/mes · Todas las funciones IA y Edición Dinámica · 1080p 60fps sin marca · hasta 3 redes vinculadas",
    },
    "pro": {
        "id": "pro",
        "name": "Plan Pro",
        "price_monthly_usd": 39,
        "monthly_minutes": 5760,
        "max_social_accounts": 6,
        "max_resolution": "2160p",
        "max_fps": 60,
        "watermark": False,
        "pro_edit_enabled": True,
        "text_behind_enabled": True,
        "allowed_framings": ["split", "gameplay", "gameplay_blur"],
        "max_framings_count": 3,
        "allowed_sub_styles": None,  # Todos
        "recap_169_enabled": True,
        "summary": "5,760 min/mes (doble de Plus) · Todas las funciones · hasta 4K 60fps sin marca · hasta 6 redes vinculadas",
    },
}

SOCIAL_PROVIDERS: dict[str, dict[str, Any]] = {
    "youtube": {
        "id": "youtube",
        "name": "YouTube",
        "supports_short": True,
        "supports_long_over_3m": True,
        "short_max_sec": 180,
        "api_max_sec": 43200,
        "notes": "Clips 9:16 <=3 min se clasifican como Short; >3 min o 16:9 se publican como Video estándar (videos.insert).",
    },
    "tiktok": {
        "id": "tiktok",
        "name": "TikTok",
        "supports_short": True,
        "supports_long_over_3m": True,
        "short_max_sec": 180,
        "api_max_sec": 600,
        "notes": "Content Posting API soporta hasta 3 min por defecto y 5-10 min en cuentas habilitadas; apps sin auditoría publican en SELF_ONLY.",
    },
    "instagram": {
        "id": "instagram",
        "name": "Instagram Reels",
        "supports_short": True,
        "supports_long_over_3m": True,
        "short_max_sec": 90,
        "api_max_sec": 900,
        "notes": "Requiere cuenta Business/Creator vinculada a Página de Facebook y URL HTTPS pública accesible por Meta.",
    },
    "facebook": {
        "id": "facebook",
        "name": "Facebook Reels / Video",
        "supports_short": True,
        "supports_long_over_3m": True,
        "short_max_sec": 90,
        "api_max_sec": 14400,
        "notes": "Vertical <=90s se envía como Facebook Reel; >90s o 16:9 como Video de Página.",
    },
    "twitch": {
        "id": "twitch",
        "name": "Twitch",
        "supports_short": True,
        "supports_long_over_3m": True,
        "short_max_sec": 60,
        "api_max_sec": 14400,
        "notes": "Permite importar VODs publicados públicos y gestionar clips/highlights del canal.",
    },
    "x": {
        "id": "x",
        "name": "X (Twitter)",
        "supports_short": True,
        "supports_long_over_3m": True,
        "short_max_sec": 140,
        "api_max_sec": 600,
        "notes": "Estándar hasta 140s; cuentas X Premium admiten videos largos (>3 min).",
    },
}

DEFAULT_OAUTH_CLIENTS = {
    "google_client_id": "",
    "google_client_secret": "",
    "google_api_key": "",
    "twitch_client_id": "",
    "twitch_client_secret": "",
    "microsoft_client_id": "",
    "tiktok_client_key": "",
    "tiktok_client_secret": "",
    "meta_app_id": "",
    "meta_app_secret": "",
    "x_client_id": "",
    "public_base_url": "http://127.0.0.1:8765",
    "stripe_checkout_base_url": "",
}


def _current_month() -> str:
    return datetime.utcnow().strftime("%Y-%m")


def _connect_db() -> sqlite3.Connection:
    SAAS_DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(SAAS_DB_FILE), check_same_thread=False, timeout=15.0)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        conn.execute("PRAGMA foreign_keys=ON;")
    except Exception:
        pass
    return conn


def init_saas_db() -> None:
    conn = _connect_db()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                email TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                avatar_url TEXT DEFAULT '',
                password_hash TEXT DEFAULT '',
                auth_provider TEXT DEFAULT 'email',
                plan_id TEXT DEFAULT 'free',
                minutes_used_month REAL DEFAULT 0.0,
                quota_month TEXT NOT NULL,
                twitch_login TEXT DEFAULT '',
                twitch_user_id TEXT DEFAULT '',
                download_prefs_json TEXT DEFAULT '{}',
                created_at REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                expires_at REAL NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS linked_accounts (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                provider TEXT NOT NULL,
                account_handle TEXT NOT NULL,
                account_name TEXT DEFAULT '',
                access_token TEXT DEFAULT '',
                refresh_token TEXT DEFAULT '',
                is_demo INTEGER DEFAULT 1,
                metadata_json TEXT DEFAULT '{}',
                linked_at REAL NOT NULL,
                UNIQUE(user_id, provider, account_handle),
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS publish_history (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                provider TEXT NOT NULL,
                media_path TEXT DEFAULT '',
                title TEXT NOT NULL,
                duration_sec REAL DEFAULT 0.0,
                format_type TEXT DEFAULT 'short',
                payload_json TEXT DEFAULT '{}',
                status TEXT DEFAULT 'published_demo',
                external_url TEXT DEFAULT '',
                created_at REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                user_id TEXT DEFAULT '',
                project_id TEXT DEFAULT '',
                job_type TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'queued',
                progress INTEGER DEFAULT 0,
                message TEXT DEFAULT '',
                payload_json TEXT DEFAULT '{}',
                result_json TEXT DEFAULT '{}',
                error_text TEXT DEFAULT '',
                created_at REAL NOT NULL,
                started_at REAL DEFAULT 0.0,
                finished_at REAL DEFAULT 0.0
            );

            CREATE INDEX IF NOT EXISTS idx_jobs_user_status ON jobs(user_id, status, created_at DESC);

            CREATE TABLE IF NOT EXISTS chunk_uploads (
                id TEXT PRIMARY KEY,
                user_id TEXT DEFAULT '',
                filename TEXT NOT NULL,
                total_size INTEGER NOT NULL,
                received_chunks INTEGER DEFAULT 0,
                temp_dir TEXT NOT NULL,
                status TEXT DEFAULT 'uploading',
                created_at REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS feedback_reports (
                id TEXT PRIMARY KEY,
                user_id TEXT DEFAULT '',
                contact_name TEXT DEFAULT '',
                contact_email TEXT DEFAULT '',
                category TEXT NOT NULL,
                module TEXT DEFAULT 'general',
                severity TEXT DEFAULT 'normal',
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                context_json TEXT DEFAULT '{}',
                status TEXT NOT NULL DEFAULT 'open',
                created_at REAL NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_feedback_user_created ON feedback_reports(user_id, created_at DESC);
            """
        )
        # Migraciones seguras de columnas en tabla users
        existing_cols = {str(r["name"]) for r in conn.execute("PRAGMA table_info(users)").fetchall()}
        migrations = [
            ("role", "TEXT DEFAULT 'user'"),
            ("stripe_customer_id", "TEXT DEFAULT ''"),
            ("stripe_subscription_id", "TEXT DEFAULT ''"),
            ("subscription_status", "TEXT DEFAULT 'inactive'"),
            ("current_period_end", "REAL DEFAULT 0.0"),
        ]
        for col_name, col_def in migrations:
            if col_name not in existing_cols:
                conn.execute(f"ALTER TABLE users ADD COLUMN {col_name} {col_def}")
        conn.commit()
    finally:
        conn.close()


init_saas_db()


def load_oauth_clients() -> dict[str, Any]:
    cfg = dict(DEFAULT_OAUTH_CLIENTS)
    if OAUTH_CONFIG_FILE.exists():
        try:
            loaded = json.loads(OAUTH_CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                cfg.update(loaded)
        except Exception:
            pass
    env_map = {
        "google_client_id": "OAUTH_GOOGLE_CLIENT_ID",
        "google_client_secret": "OAUTH_GOOGLE_CLIENT_SECRET",
        "google_api_key": "OAUTH_GOOGLE_API_KEY",
        "twitch_client_id": "OAUTH_TWITCH_CLIENT_ID",
        "twitch_client_secret": "OAUTH_TWITCH_CLIENT_SECRET",
        "microsoft_client_id": "OAUTH_MICROSOFT_CLIENT_ID",
        "tiktok_client_key": "OAUTH_TIKTOK_CLIENT_KEY",
        "tiktok_client_secret": "OAUTH_TIKTOK_CLIENT_SECRET",
        "meta_app_id": "OAUTH_META_APP_ID",
        "meta_app_secret": "OAUTH_META_APP_SECRET",
        "x_client_id": "OAUTH_X_CLIENT_ID",
        "public_base_url": "CLIPSBOT_PUBLIC_BASE_URL",
        "stripe_checkout_base_url": "STRIPE_CHECKOUT_BASE_URL",
    }
    for cfg_k, env_k in env_map.items():
        if os.environ.get(env_k):
            cfg[cfg_k] = str(os.environ[env_k]).strip()
    return cfg


def save_oauth_clients(updates: dict[str, Any]) -> dict[str, Any]:
    cfg = load_oauth_clients()
    for k in DEFAULT_OAUTH_CLIENTS:
        if k in updates:
            cfg[k] = str(updates[k] or "").strip()
    OAUTH_CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    OAUTH_CONFIG_FILE.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    return cfg


def _hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120000).hex()
    return f"{salt}${dk}"


def _verify_password(password: str, stored: str) -> bool:
    if "$" not in str(stored or ""):
        return False
    salt, expected = stored.split("$", 1)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120000).hex()
    return hmac.compare_digest(dk, expected)


def _format_user_row(row: sqlite3.Row, conn: sqlite3.Connection) -> dict[str, Any]:
    now_m = _current_month()
    uid = str(row["id"])
    mins_used = float(row["minutes_used_month"] or 0.0)
    if str(row["quota_month"]) != now_m:
        mins_used = 0.0
        conn.execute("UPDATE users SET minutes_used_month = 0.0, quota_month = ? WHERE id = ?", (now_m, uid))
        conn.commit()

    plan_id = str(row["plan_id"] or "free")
    if plan_id not in PLANS:
        plan_id = "free"
    plan = PLANS[plan_id]

    try:
        dl_prefs = json.loads(row["download_prefs_json"] or "{}")
        if not isinstance(dl_prefs, dict):
            dl_prefs = {}
    except Exception:
        dl_prefs = {}

    acc_rows = conn.execute(
        "SELECT id, provider, account_handle, account_name, is_demo, metadata_json, linked_at "
        "FROM linked_accounts WHERE user_id = ? ORDER BY linked_at DESC",
        (uid,),
    ).fetchall()
    linked = []
    social_count = 0
    for ar in acc_rows:
        prov = str(ar["provider"])
        is_social = prov in SOCIAL_PROVIDERS
        if is_social:
            social_count += 1
        try:
            meta = json.loads(ar["metadata_json"] or "{}")
        except Exception:
            meta = {}
        linked.append({
            "id": str(ar["id"]),
            "provider": prov,
            "account_handle": str(ar["account_handle"]),
            "account_name": str(ar["account_name"] or ar["account_handle"]),
            "is_demo": bool(ar["is_demo"]),
            "is_social": is_social,
            "metadata": meta,
            "linked_at": float(ar["linked_at"]),
        })

    return {
        "id": uid,
        "email": str(row["email"]),
        "name": str(row["name"]),
        "role": str(row["role"] if "role" in row.keys() and row["role"] else "user"),
        "avatar_url": str(row["avatar_url"] or ""),
        "auth_provider": str(row["auth_provider"] or "email"),
        "plan_id": plan_id,
        "stripe_customer_id": str(row["stripe_customer_id"] if "stripe_customer_id" in row.keys() and row["stripe_customer_id"] else ""),
        "subscription_status": str(row["subscription_status"] if "subscription_status" in row.keys() and row["subscription_status"] else "inactive"),
        "plan": plan,
        "minutes_used_month": round(mins_used, 2),
        "minutes_limit": int(plan["monthly_minutes"]),
        "minutes_remaining": max(0.0, round(float(plan["monthly_minutes"]) - mins_used, 2)),
        "quota_month": now_m,
        "twitch_login": str(row["twitch_login"] or ""),
        "twitch_user_id": str(row["twitch_user_id"] or ""),
        "download_prefs": {
            "resolution": str(dl_prefs.get("resolution") or plan["max_resolution"]),
            "fps": int(dl_prefs.get("fps") or plan["max_fps"]),
            "remember": bool(dl_prefs.get("remember", False)),
        },
        "linked_accounts": linked,
        "social_accounts_used": social_count,
        "social_accounts_limit": int(plan["max_social_accounts"]),
    }


def _create_session(conn: sqlite3.Connection, user_id: str, days: int = 30) -> str:
    token = secrets.token_urlsafe(32)
    exp = time.time() + days * 86400.0
    conn.execute("INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)", (token, user_id, exp))
    conn.commit()
    return token


def register_email_user(email: str, password: str, name: str = "", plan_id: str = "free") -> tuple[dict[str, Any], str]:
    clean_email = str(email or "").strip().lower()
    if "@" not in clean_email or len(clean_email) < 5:
        raise ValueError("Ingresa un correo electrónico válido.")
    if len(str(password or "")) < 6:
        raise ValueError("La contraseña debe tener al menos 6 caracteres.")
    if plan_id not in PLANS:
        plan_id = "free"
    disp_name = str(name or clean_email.split("@")[0]).strip()[:60]
    uid = f"usr_{secrets.token_hex(8)}"
    pw_hash = _hash_password(password)
    now_ts = time.time()

    init_saas_db()
    conn = _connect_db()
    try:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (clean_email,)).fetchone()
        if existing:
            raise ValueError("Ya existe una cuenta registrada con ese correo.")
        conn.execute(
            "INSERT INTO users (id, email, name, password_hash, auth_provider, plan_id, minutes_used_month, quota_month, created_at) "
            "VALUES (?, ?, ?, ?, 'email', ?, 0.0, ?, ?)",
            (uid, clean_email, disp_name, pw_hash, plan_id, _current_month(), now_ts),
        )
        token = _create_session(conn, uid)
        row = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
        return _format_user_row(row, conn), token
    finally:
        conn.close()


def login_email_user(email: str, password: str) -> tuple[dict[str, Any], str]:
    clean_email = str(email or "").strip().lower()
    init_saas_db()
    conn = _connect_db()
    try:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (clean_email,)).fetchone()
        if not row or not _verify_password(str(password or ""), str(row["password_hash"] or "")):
            raise ValueError("Correo o contraseña incorrectos.")
        token = _create_session(conn, str(row["id"]))
        return _format_user_row(row, conn), token
    finally:
        conn.close()


def login_or_create_oauth_user(
    provider: str,
    email: str,
    name: str,
    avatar_url: str = "",
    provider_user_id: str = "",
    handle: str = "",
    access_token: str = "",
    refresh_token: str = "",
    is_demo: bool = True,
    plan_id: str = "free",
) -> tuple[dict[str, Any], str]:
    prov = str(provider or "google").strip().lower()
    if prov not in ("google", "twitch"):
        raise ValueError("Proveedor de inicio de sesión no soportado.")
    clean_email = str(email or f"{handle or prov}@clipsbot.local").strip().lower()
    disp_name = str(name or handle or clean_email.split("@")[0]).strip()[:60]
    if plan_id not in PLANS:
        plan_id = "free"

    init_saas_db()
    conn = _connect_db()
    try:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (clean_email,)).fetchone()
        now_ts = time.time()
        if row:
            uid = str(row["id"])
            if prov == "twitch":
                conn.execute(
                    "UPDATE users SET twitch_login = ?, twitch_user_id = ?, avatar_url = COALESCE(NULLIF(?, ''), avatar_url) WHERE id = ?",
                    (handle or disp_name, provider_user_id, avatar_url, uid),
                )
        else:
            uid = f"usr_{secrets.token_hex(8)}"
            tw_login = (handle or disp_name) if prov == "twitch" else ""
            tw_uid = provider_user_id if prov == "twitch" else ""
            conn.execute(
                "INSERT INTO users (id, email, name, avatar_url, auth_provider, plan_id, minutes_used_month, quota_month, twitch_login, twitch_user_id, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, 0.0, ?, ?, ?, ?)",
                (uid, clean_email, disp_name, avatar_url, prov, plan_id, _current_month(), tw_login, tw_uid, now_ts),
            )
        # Si inicia sesión con Twitch, guardar automáticamente la conexión de VODs de Twitch sin consumir cupo social si es Free
        if prov == "twitch":
            tw_handle = (handle or disp_name).lstrip("@")
            conn.execute(
                "INSERT OR REPLACE INTO linked_accounts (id, user_id, provider, account_handle, account_name, access_token, refresh_token, is_demo, metadata_json, linked_at) "
                "VALUES (COALESCE((SELECT id FROM linked_accounts WHERE user_id=? AND provider='twitch_vod'), ?), ?, 'twitch_vod', ?, ?, ?, ?, ?, ?, ?)",
                (
                    uid,
                    f"acc_{secrets.token_hex(6)}",
                    uid,
                    tw_handle,
                    disp_name,
                    _encrypt_secret(access_token),
                    _encrypt_secret(refresh_token),
                    1 if is_demo else 0,
                    json.dumps({"twitch_user_id": provider_user_id, "role": "vod_source"}),
                    now_ts,
                ),
            )
        conn.commit()
        token = _create_session(conn, uid)
        row_out = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
        return _format_user_row(row_out, conn), token
    finally:
        conn.close()


def get_user_by_session(token: str | None) -> dict[str, Any] | None:
    tok = str(token or "").strip()
    if not tok:
        return None
    init_saas_db()
    conn = _connect_db()
    try:
        s_row = conn.execute("SELECT user_id, expires_at FROM sessions WHERE token = ?", (tok,)).fetchone()
        if not s_row:
            return None
        if float(s_row["expires_at"]) < time.time():
            conn.execute("DELETE FROM sessions WHERE token = ?", (tok,))
            conn.commit()
            return None
        u_row = conn.execute("SELECT * FROM users WHERE id = ?", (str(s_row["user_id"]),)).fetchone()
        if not u_row:
            return None
        return _format_user_row(u_row, conn)
    finally:
        conn.close()


def logout_session(token: str | None) -> None:
    tok = str(token or "").strip()
    if not tok:
        return
    conn = _connect_db()
    try:
        conn.execute("DELETE FROM sessions WHERE token = ?", (tok,))
        conn.commit()
    finally:
        conn.close()


def update_user_plan(user_id: str, new_plan_id: str) -> dict[str, Any]:
    if new_plan_id not in PLANS:
        raise ValueError("Plan inválido.")
    conn = _connect_db()
    try:
        conn.execute("UPDATE users SET plan_id = ? WHERE id = ?", (new_plan_id, user_id))
        conn.commit()
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row:
            raise ValueError("Usuario no encontrado.")
        return _format_user_row(row, conn)
    finally:
        conn.close()


def update_download_preferences(user_id: str, resolution: str, fps: int, remember: bool) -> dict[str, Any]:
    conn = _connect_db()
    try:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row:
            raise ValueError("Usuario no encontrado.")
        user = _format_user_row(row, conn)
        plan = user["plan"]
        res_clean = enforce_resolution_for_plan(resolution, plan)
        fps_clean = min(int(plan["max_fps"]), 60 if int(fps) >= 50 else 30)
        prefs = {"resolution": res_clean, "fps": fps_clean, "remember": bool(remember)}
        conn.execute("UPDATE users SET download_prefs_json = ? WHERE id = ?", (json.dumps(prefs), user_id))
        conn.commit()
        row2 = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return _format_user_row(row2, conn)
    finally:
        conn.close()


def link_user_account(
    user_id: str,
    provider: str,
    account_handle: str,
    account_name: str = "",
    access_token: str = "",
    refresh_token: str = "",
    is_demo: bool = True,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    prov = str(provider or "").strip().lower()
    valid_provs = set(SOCIAL_PROVIDERS.keys()) | {"twitch_vod", "google_drive", "onedrive"}
    if prov not in valid_provs:
        raise ValueError(f"Proveedor no soportado: {prov}")
    handle = str(account_handle or "").strip()
    if not handle:
        raise ValueError("Ingresa el usuario o nombre de canal/cuenta.")

    conn = _connect_db()
    try:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row:
            raise ValueError("Usuario no encontrado.")
        user = _format_user_row(row, conn)
        is_social = prov in SOCIAL_PROVIDERS
        if is_social:
            max_soc = int(user["plan"]["max_social_accounts"])
            existing_same = conn.execute(
                "SELECT id FROM linked_accounts WHERE user_id = ? AND provider = ? AND account_handle = ?",
                (user_id, prov, handle),
            ).fetchone()
            if not existing_same and int(user["social_accounts_used"]) >= max_soc:
                if max_soc <= 0:
                    raise ValueError("Tu Plan Gratuito no incluye vinculación de redes sociales. Sube a Plus (hasta 3) o Pro (hasta 6).")
                raise ValueError(f"Límite alcanzado: tu {user['plan']['name']} permite máximo {max_soc} cuentas de redes sociales.")

        acc_id = f"acc_{secrets.token_hex(6)}"
        now_ts = time.time()
        conn.execute(
            "INSERT OR REPLACE INTO linked_accounts (id, user_id, provider, account_handle, account_name, access_token, refresh_token, is_demo, metadata_json, linked_at) "
            "VALUES (COALESCE((SELECT id FROM linked_accounts WHERE user_id=? AND provider=? AND account_handle=?), ?), ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                user_id, prov, handle, acc_id,
                user_id, prov, handle, str(account_name or handle).strip(),
                _encrypt_secret(access_token), _encrypt_secret(refresh_token), 1 if is_demo else 0,
                json.dumps(metadata or {}, ensure_ascii=False), now_ts,
            ),
        )
        if prov in ("twitch", "twitch_vod"):
            conn.execute(
                "UPDATE users SET twitch_login = ?, twitch_user_id = COALESCE(NULLIF(?, ''), twitch_user_id) WHERE id = ?",
                (handle.lstrip("@"), str((metadata or {}).get("twitch_user_id") or ""), user_id),
            )
        conn.commit()
        row2 = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return _format_user_row(row2, conn)
    finally:
        conn.close()


def unlink_user_account(user_id: str, account_id: str) -> dict[str, Any]:
    conn = _connect_db()
    try:
        conn.execute("DELETE FROM linked_accounts WHERE id = ? AND user_id = ?", (account_id, user_id))
        conn.commit()
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row:
            raise ValueError("Usuario no encontrado.")
        return _format_user_row(row, conn)
    finally:
        conn.close()


def check_and_consume_minutes(user_id: str | None, duration_sec: float, dry_run: bool = False) -> dict[str, Any]:
    """Valida cuota mensual del usuario (60 / 2880 / 5760 min/mes) y descuenta minutos si procede."""
    if not user_id:
        return {"ok": True, "minutes_charged": 0.0, "unlimited_local": True}
    mins_needed = max(0.5, round(max(1.0, float(duration_sec or 60.0)) / 60.0, 2))
    conn = _connect_db()
    try:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row:
            return {"ok": True, "minutes_charged": 0.0}
        user = _format_user_row(row, conn)
        used = float(user["minutes_used_month"])
        limit = float(user["minutes_limit"])
        if used + mins_needed > limit + 0.01:
            raise PermissionError(
                f"Límite mensual alcanzado ({used:.1f} / {int(limit)} min en {user['plan']['name']}). "
                f"Este video requiere {mins_needed:.1f} min. Mejora tu plan a Plus (2,880 min) o Pro (5,760 min)."
            )
        if not dry_run:
            conn.execute(
                "UPDATE users SET minutes_used_month = ?, quota_month = ? WHERE id = ?",
                (round(used + mins_needed, 2), _current_month(), user_id),
            )
            conn.commit()
        return {
            "ok": True,
            "minutes_charged": mins_needed,
            "minutes_used": round(used + (0.0 if dry_run else mins_needed), 2),
            "minutes_limit": int(limit),
        }
    finally:
        conn.close()


def enforce_resolution_for_plan(requested_res: str, plan: dict[str, Any]) -> str:
    rank = {"720p": 720, "1080p": 1080, "1440p": 1440, "2160p": 2160}
    req_v = rank.get(str(requested_res or "1080p").lower(), 1080)
    max_v = rank.get(str(plan.get("max_resolution") or "1080p").lower(), 1080)
    if req_v <= max_v:
        return f"{req_v}p"
    return f"{max_v}p"


def validate_render_feature_gates(user: dict[str, Any] | None, payload: dict[str, Any]) -> dict[str, Any]:
    """Aplica restricciones reales de Plan Gratuito (720p, 30fps, marca de agua, 1 encuadre, 3 estilos, sin Edición Dinámica)."""
    if not user:
        return {
            "resolution": str(payload.get("resolution") or "1080p"),
            "fps": int(payload.get("fps") or 0) or None,
            "watermark_text": "",
        }
    plan = user["plan"]
    modo = str(payload.get("modo") or "split")
    estilo = str(payload.get("estilo") or "dinamico")
    mm = payload.get("multimedia") if isinstance(payload.get("multimedia"), dict) else {}

    if not plan.get("pro_edit_enabled", True):
        has_pro_layers = bool(
            (mm.get("hook_clip") or {}).get("enabled")
            or mm.get("smart_overlays")
            or mm.get("motion_graphics")
            or mm.get("text_behind")
            or mm.get("zooms")
        )
        if has_pro_layers:
            raise PermissionError("La Edición Dinámica IA (Smart Overlays, Text Behind, Zooms y Cold-Open) requiere Plan Plus o Pro.")
        if modo not in (plan.get("allowed_framings") or ["split", "gameplay"]):
            raise PermissionError("Tu Plan Gratuito solo permite 1 modo de encuadre (Split o Juego completo). Sube a Plus para usar Blur Pro.")
        allowed_st = plan.get("allowed_sub_styles")
        if allowed_st and estilo not in allowed_st:
            raise PermissionError(f"El estilo '{estilo}' está reservado para Plus/Pro. El Plan Gratuito incluye: {', '.join(allowed_st)}.")

    req_res = str(payload.get("resolution") or plan["max_resolution"])
    req_fps = int(payload.get("fps") or plan["max_fps"])
    eff_res = enforce_resolution_for_plan(req_res, plan)
    eff_fps = min(int(plan["max_fps"]), 60 if req_fps >= 50 else 30)
    wm = "ClipsBot Free" if plan.get("watermark") else ""
    return {
        "resolution": eff_res,
        "fps": eff_fps,
        "watermark_text": wm,
    }


def _http_get_json(url: str, headers: dict[str, str] | None = None, timeout: int = 10) -> dict[str, Any]:
    req = urllib.request.Request(url, headers=headers or {}, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="ignore"))


def _http_post_form_json(url: str, form_data: dict[str, str], headers: dict[str, str] | None = None, timeout: int = 12) -> dict[str, Any]:
    encoded = urllib.parse.urlencode(form_data).encode("utf-8")
    hdrs = {"Content-Type": "application/x-www-form-urlencoded", **(headers or {})}
    req = urllib.request.Request(url, data=encoded, headers=hdrs, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="ignore"))


def _http_post_json(url: str, body: dict[str, Any], headers: dict[str, str] | None = None, timeout: int = 15) -> dict[str, Any]:
    raw = json.dumps(body).encode("utf-8")
    hdrs = {"Content-Type": "application/json; charset=UTF-8", **(headers or {})}
    req = urllib.request.Request(url, data=raw, headers=hdrs, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="ignore"))


_TEMP_PUBLIC_MEDIA: dict[str, Path] = {}


def register_temp_public_media(path: Path) -> str:
    tok = secrets.token_urlsafe(16)
    _TEMP_PUBLIC_MEDIA[tok] = path
    return tok


def resolve_temp_public_media(tok: str) -> Path | None:
    return _TEMP_PUBLIC_MEDIA.get(str(tok or "").strip())


def _fmt_twitch_dur_human(sec_val: float | int) -> str:
    s = max(0, int(round(float(sec_val or 0))))
    h = s // 3600
    m = (s % 3600) // 60
    rem = s % 60
    if h > 0:
        return f"{h} h {m:02d} min"
    if m > 0:
        return f"{m} min"
    return f"{rem} s"


def fetch_twitch_published_vods(
    twitch_login: str,
    user_access_token: str = "",
    video_type: str = "videos",
) -> dict[str, Any]:
    """Obtiene los VODs o Clips públicos publicados del canal (Helix API o extracción directa en vivo vía yt-dlp)."""
    clean_login = str(twitch_login or "").strip().lstrip("@").lower()
    if not clean_login:
        raise ValueError("Especifica un usuario de Twitch para buscar sus VODs.")
    vtype = "clips" if str(video_type or "").lower() in ("clips", "clip") else "videos"
    oauth_cfg = load_oauth_clients()
    cid = str(oauth_cfg.get("twitch_client_id") or "").strip()
    csec = str(oauth_cfg.get("twitch_client_secret") or "").strip()

    # 1. Intentar primero vía Twitch Helix API oficial si hay credenciales configuradas
    if cid and (user_access_token or csec):
        try:
            bearer = user_access_token
            if not bearer and csec:
                tok_res = _http_post_form_json(
                    "https://id.twitch.tv/oauth2/token",
                    {"client_id": cid, "client_secret": csec, "grant_type": "client_credentials"},
                )
                bearer = str(tok_res.get("access_token") or "")
            if bearer:
                hdrs = {"Client-Id": cid, "Authorization": f"Bearer {bearer}"}
                u_data = _http_get_json(
                    f"https://api.twitch.tv/helix/users?login={urllib.parse.quote(clean_login)}",
                    headers=hdrs,
                )
                u_list = u_data.get("data") or []
                if u_list:
                    tw_uid = str(u_list[0]["id"])
                    if vtype == "clips":
                        c_data = _http_get_json(
                            f"https://api.twitch.tv/helix/clips?broadcaster_id={tw_uid}&first=18",
                            headers=hdrs,
                        )
                        out_c = []
                        for c in (c_data.get("data") or []):
                            d_sec = int(round(float(c.get("duration") or 30)))
                            out_c.append({
                                "id": str(c["id"]),
                                "embed_id": str(c["id"]),
                                "kind": "clip",
                                "channel": clean_login,
                                "title": str(c.get("title") or "Clip de Twitch"),
                                "duration_str": _fmt_twitch_dur_human(d_sec),
                                "duration_sec": d_sec,
                                "created_at": str(c.get("created_at") or "")[:10],
                                "view_count": int(c.get("view_count") or 0),
                                "thumbnail_url": str(c.get("thumbnail_url") or ""),
                                "url": str(c.get("url") or f"https://clips.twitch.tv/{c['id']}"),
                                "viewable": "public",
                                "is_demo": False,
                            })
                        return {"ok": True, "source": "twitch_helix", "login": clean_login, "video_type": vtype, "vods": out_c}

                    v_data = _http_get_json(
                        f"https://api.twitch.tv/helix/videos?user_id={tw_uid}&type=archive&first=18",
                        headers=hdrs,
                    )
                    vods_out = []
                    for v in (v_data.get("data") or []):
                        if str(v.get("viewable") or "public").lower() != "public":
                            continue
                        d_sec = _parse_twitch_duration(str(v.get("duration") or "0m"))
                        thumb = str(v.get("thumbnail_url") or "").replace("%{width}", "480").replace("%{height}", "270")
                        vods_out.append({
                            "id": str(v["id"]),
                            "embed_id": str(v["id"]),
                            "kind": "vod",
                            "channel": clean_login,
                            "title": str(v.get("title") or "VOD de Twitch"),
                            "duration_str": _fmt_twitch_dur_human(d_sec),
                            "duration_sec": d_sec,
                            "created_at": str(v.get("created_at") or "")[:10],
                            "view_count": int(v.get("view_count") or 0),
                            "thumbnail_url": thumb,
                            "url": str(v.get("url") or f"https://www.twitch.tv/videos/{v['id']}"),
                            "viewable": "public",
                            "is_demo": False,
                        })
                    return {"ok": True, "source": "twitch_helix", "login": clean_login, "video_type": vtype, "vods": vods_out}
        except Exception:
            pass

    # 2. Extracción real en vivo desde https://www.twitch.tv/<canal>/<videos|clips> usando yt-dlp (sin requerir Client ID)
    yt_exe = shutil.which("yt-dlp")
    if yt_exe and not os.environ.get("CLIPSBOT_OFFLINE_QA"):
        target_url = f"https://www.twitch.tv/{urllib.parse.quote(clean_login)}/{vtype}"
        try:
            proc = subprocess.run(
                [yt_exe, "--no-update", "--flat-playlist", "-J", "--playlist-end", "18", target_url],
                capture_output=True, text=True, errors="ignore", timeout=22,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                pl = json.loads(proc.stdout)
                entries = pl.get("entries") or []
                live_items: list[dict[str, Any]] = []
                for ent in entries:
                    if not isinstance(ent, dict):
                        continue
                    raw_id = str(ent.get("id") or "")
                    embed_id = raw_id[1:] if raw_id.startswith("v") and raw_id[1:].isdigit() else raw_id
                    if vtype == "clips":
                        u_str = str(ent.get("url") or "")
                        slug = u_str.rstrip("/").rsplit("/", 1)[-1] if "/clip/" in u_str else raw_id
                        embed_id = slug
                    d_sec = int(round(float(ent.get("duration") or 0)))
                    ts_val = ent.get("timestamp")
                    dt_str = datetime.utcfromtimestamp(float(ts_val)).strftime("%Y-%m-%d") if ts_val else ""
                    live_items.append({
                        "id": raw_id,
                        "embed_id": embed_id,
                        "kind": "clip" if vtype == "clips" else "vod",
                        "channel": clean_login,
                        "title": str(ent.get("title") or "Transmisión en Twitch"),
                        "duration_str": _fmt_twitch_dur_human(d_sec),
                        "duration_sec": d_sec,
                        "created_at": dt_str,
                        "view_count": int(ent.get("view_count") or 0),
                        "thumbnail_url": str(ent.get("thumbnail") or ""),
                        "url": str(ent.get("url") or f"https://www.twitch.tv/videos/{embed_id}"),
                        "viewable": "public",
                        "is_demo": False,
                    })
                return {
                    "ok": True,
                    "source": "twitch_live",
                    "login": clean_login,
                    "video_type": vtype,
                    "note": f"Mostrando {len(live_items)} {('clips' if vtype == 'clips' else 'directos')} públicos recientes de twitch.tv/{clean_login}/{vtype}.",
                    "vods": live_items,
                }
        except Exception:
            pass

    # 3. Fallback offline únicamente cuando no hay acceso de red o yt-dlp falla
    demo_vods = [
        {
            "id": f"demo_{clean_login}_1",
            "embed_id": f"demo_{clean_login}_1",
            "kind": "vod",
            "channel": clean_login,
            "title": f"[{clean_login}] Sin conexión a Twitch (Muestra local de prueba)",
            "duration_str": "1 h 41 min",
            "duration_sec": 6060,
            "created_at": datetime.utcnow().strftime("%Y-%m-%d"),
            "view_count": 0,
            "thumbnail_url": "",
            "url": f"https://www.twitch.tv/{clean_login}/videos",
            "viewable": "public",
            "is_demo": True,
        },
    ]
    return {
        "ok": True,
        "source": "offline_fallback",
        "login": clean_login,
        "video_type": vtype,
        "note": f"No se pudo conectar con twitch.tv/{clean_login}/{vtype}; mostrando muestra offline.",
        "vods": demo_vods,
    }


def _parse_twitch_duration(dur_str: str) -> int:
    h = sum(int(x) for x in re.findall(r"(\d+)h", dur_str))
    m = sum(int(x) for x in re.findall(r"(\d+)m", dur_str))
    s = sum(int(x) for x in re.findall(r"(\d+)s", dur_str))
    return h * 3600 + m * 60 + s


def import_twitch_vod_to_local(
    vod_id: str,
    vod_url: str,
    title: str = "twitch_vod",
    is_demo: bool = False,
    owner_user_id: str | None = None,
) -> Path:
    """Descarga un VOD público de Twitch con yt-dlp al espacio del usuario (o muestra en Sandbox)."""
    dest_dir = safe_user_storage_dir(owner_user_id, "uploads") if owner_user_id else VODS_DOWNLOAD_DIR
    dest_dir.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^a-zA-Z0-9_-]+", "_", f"{title[:28]}_{vod_id}").strip("_") or "twitch_vod"
    out_mp4 = dest_dir / f"{safe}.mp4"

    if is_demo or str(vod_id).startswith("demo_"):
        # Generar VOD demo reproducible localmente con gameplay sintético + pista de voz de prueba
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30:duration=28",
                "-f", "lavfi", "-i", "sine=frequency=330:duration=28",
                "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-shortest", str(out_mp4),
            ],
            capture_output=True, check=True, timeout=60,
        )
        return out_mp4

    yt_exe = shutil.which("yt-dlp")
    if not yt_exe:
        raise RuntimeError(
            "Para descargar VODs reales de Twitch necesitas instalar 'yt-dlp' en tu Python o PATH (pip install yt-dlp)."
        )
    subprocess.run(
        [
            yt_exe, "--no-update", "--no-playlist",
            "-f", "best[height<=1080]/best",
            "--merge-output-format", "mp4",
            "-o", str(out_mp4),
            vod_url,
        ],
        capture_output=True, text=True, check=True, timeout=1800,
    )
    if not out_mp4.exists():
        raise RuntimeError("No se pudo guardar el VOD descargado desde Twitch.")
    return out_mp4


def import_cloud_video_url(
    provider: str,
    file_url: str,
    file_name: str = "cloud_video.mp4",
    access_token: str = "",
    owner_user_id: str | None = None,
) -> Path:
    """Importa un archivo de video desde Google Drive, OneDrive o URL HTTPS al espacio del usuario."""
    dest_dir = safe_user_storage_dir(owner_user_id, "uploads") if owner_user_id else VODS_DOWNLOAD_DIR
    dest_dir.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^a-zA-Z0-9_.-]+", "_", file_name or "cloud_video.mp4")
    if not safe_name.lower().endswith((".mp4", ".mov", ".mkv", ".webm", ".avi")):
        safe_name += ".mp4"
    out_path = dest_dir / f"{provider}_{int(time.time())}_{safe_name}"

    url = str(file_url or "").strip()
    if url.startswith("demo://"):
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30:duration=20",
                "-f", "lavfi", "-i", "sine=frequency=440:duration=20",
                "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-shortest", str(out_path),
            ],
            capture_output=True, check=True, timeout=60,
        )
        return out_path

    # Normalizar enlaces compartidos de Google Drive si el usuario pegó un link /file/d/<ID>/view
    m_gd = re.search(r"drive\.google\.com/file/d/([a-zA-Z0-9_-]+)", url)
    if m_gd and not access_token:
        url = f"https://drive.google.com/uc?export=download&id={m_gd.group(1)}"

    tok_to_use = str(access_token or "").strip()
    if not tok_to_use and owner_user_id and "googleapis.com/drive/v3/files/" in url:
        conn = _connect_db()
        try:
            row = conn.execute(
                "SELECT id FROM linked_accounts WHERE user_id = ? AND provider IN ('google_drive', 'google') ORDER BY created_at DESC LIMIT 1",
                (str(owner_user_id),),
            ).fetchone()
            if row:
                toks = _get_linked_account_tokens(str(owner_user_id), str(row["id"]))
                tok_to_use = str(toks.get("access_token") or "")
                if not tok_to_use and toks.get("refresh_token"):
                    tok_to_use = _refresh_google_access_token(str(toks["refresh_token"]), str(owner_user_id), str(row["id"]))
        finally:
            conn.close()

    hdrs = {"User-Agent": "ClipsBotStudio/2.5"}
    if tok_to_use:
        hdrs["Authorization"] = f"Bearer {tok_to_use}"
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=180) as resp, out_path.open("wb") as fout:
        shutil.copyfileobj(resp, fout)
    if not out_path.exists() or out_path.stat().st_size < 1024:
        raise RuntimeError("El enlace proporcionado no devolvió un archivo de video válido.")
    return out_path


def _get_linked_account_tokens(user_id: str, account_id: str) -> dict[str, Any]:
    conn = _connect_db()
    try:
        row = conn.execute(
            "SELECT * FROM linked_accounts WHERE id = ? AND user_id = ?",
            (account_id, user_id),
        ).fetchone()
        if not row:
            return {}
        out = dict(row)
        out["access_token"] = _decrypt_secret(str(out.get("access_token") or ""))
        out["refresh_token"] = _decrypt_secret(str(out.get("refresh_token") or ""))
        return out
    finally:
        conn.close()


def _refresh_google_access_token(refresh_token: str, user_id: str, account_id: str) -> str:
    cfg = load_oauth_clients()
    cid = str(cfg.get("google_client_id") or "").strip()
    csec = str(cfg.get("google_client_secret") or "").strip()
    if not (cid and csec and refresh_token):
        return ""
    res = _http_post_form_json(
        "https://oauth2.googleapis.com/token",
        {
            "client_id": cid,
            "client_secret": csec,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        },
    )
    new_tok = str(res.get("access_token") or "")
    if new_tok:
        conn = _connect_db()
        try:
            conn.execute("UPDATE linked_accounts SET access_token = ? WHERE id = ? AND user_id = ?", (_encrypt_secret(new_tok), account_id, user_id))
            conn.commit()
        finally:
            conn.close()
    return new_tok


def _upload_youtube_video(
    access_token: str,
    refresh_token: str,
    user_id: str,
    account_id: str,
    media_path: Path,
    payload: dict[str, Any],
) -> tuple[str, str]:
    """Sube video real a YouTube (Shorts o Video largo >3 min) vía YouTube Data API v3 Resumable Upload."""
    tok = access_token
    if not tok and refresh_token:
        tok = _refresh_google_access_token(refresh_token, user_id, account_id)
    if not tok:
        raise ValueError("Falta access_token de YouTube. Reconecta tu cuenta mediante OAuth Real.")

    meta_body = {
        "snippet": {
            "title": str(payload.get("title") or "Gameplay Clip")[:100],
            "description": str(payload.get("description") or "")[:4900],
            "tags": [t.strip() for t in str(payload.get("tags") or "").split(",") if t.strip()][:15],
            "categoryId": str(payload.get("category_id") or "20"),
        },
        "status": {
            "privacyStatus": str(payload.get("privacy") or "private"),
            "selfDeclaredMadeForKids": bool(payload.get("made_for_kids", False)),
        },
    }
    file_bytes = media_path.read_bytes()
    init_url = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status"
    init_req = urllib.request.Request(
        init_url,
        data=json.dumps(meta_body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {tok}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(len(file_bytes)),
            "X-Upload-Content-Type": "video/mp4",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(init_req, timeout=25) as r_init:
            upload_url = r_init.headers.get("Location")
    except urllib.error.HTTPError as he:
        if he.code == 401 and refresh_token:
            tok = _refresh_google_access_token(refresh_token, user_id, account_id)
            init_req.remove_header("Authorization")
            init_req.add_header("Authorization", f"Bearer {tok}")
            with urllib.request.urlopen(init_req, timeout=25) as r_init:
                upload_url = r_init.headers.get("Location")
        else:
            err_b = he.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"YouTube API rechazó el inicio de subida ({he.code}): {err_b[:220]}")

    if not upload_url:
        raise RuntimeError("YouTube API no devolvió Location para la subida resumable.")

    put_req = urllib.request.Request(
        upload_url,
        data=file_bytes,
        headers={
            "Authorization": f"Bearer {tok}",
            "Content-Type": "video/mp4",
            "Content-Length": str(len(file_bytes)),
        },
        method="PUT",
    )
    with urllib.request.urlopen(put_req, timeout=300) as r_put:
        res_yt = json.loads(r_put.read().decode("utf-8", errors="ignore"))
    vid_id = str(res_yt.get("id") or "")
    if not vid_id:
        raise RuntimeError(f"Respuesta inesperada de YouTube: {res_yt}")
    return vid_id, f"https://youtu.be/{vid_id}"


def get_google_picker_session(user: dict[str, Any]) -> dict[str, Any]:
    """Devuelve credenciales públicas de Google Picker + token efímero (scope drive.file, sin CASA)."""
    cfg = load_oauth_clients()
    cid = str(cfg.get("google_client_id") or "").strip()
    api_key = str(cfg.get("google_api_key") or "").strip()
    uid = str(user.get("id") or "")
    tok = ""
    if uid:
        conn = _connect_db()
        try:
            row = conn.execute(
                "SELECT id FROM linked_accounts WHERE user_id = ? AND provider IN ('google_drive', 'google') AND is_demo = 0 ORDER BY created_at DESC LIMIT 1",
                (uid,),
            ).fetchone()
            if row:
                toks = _get_linked_account_tokens(uid, str(row["id"]))
                tok = str(toks.get("access_token") or "")
                if not tok and toks.get("refresh_token"):
                    tok = _refresh_google_access_token(str(toks["refresh_token"]), uid, str(row["id"]))
        finally:
            conn.close()
    return {
        "ok": True,
        "picker_ready": bool(cid and api_key and tok),
        "client_id": cid,
        "api_key": api_key,
        "access_token": tok,
        "scope": "https://www.googleapis.com/auth/drive.file",
    }


def get_tiktok_creator_info(user: dict[str, Any]) -> dict[str, Any]:
    """Consulta capacidades reales del creador en TikTok Content Posting API (o fallback Sandbox)."""
    linked = [a for a in (user.get("linked_accounts") or []) if a.get("provider") == "tiktok"]
    if not linked:
        return {
            "ok": False,
            "error": "No tienes una cuenta de TikTok vinculada en tu perfil.",
        }
    acc = linked[0]
    acc_db = _get_linked_account_tokens(str(user["id"]), str(acc["id"]))
    is_demo = bool(acc.get("is_demo", True)) or not bool(acc_db.get("access_token"))
    fallback_nick = str(acc.get("account_name") or acc.get("account_handle") or "TikTok Creator")
    if is_demo:
        return {
            "ok": True,
            "is_sandbox": True,
            "creator_nickname": fallback_nick,
            "creator_username": str(acc.get("account_handle") or ""),
            "creator_avatar_url": "",
            "privacy_level_options": [
                "PUBLIC_TO_EVERYONE",
                "MUTUAL_FOLLOW_FRIENDS",
                "FOLLOWER_OF_CREATOR",
                "SELF_ONLY",
            ],
            "comment_disabled": False,
            "duet_disabled": False,
            "stitch_disabled": False,
            "max_video_post_duration_sec": 600,
        }
    hdrs = {"Authorization": f"Bearer {acc_db['access_token']}"}
    c_info = _http_post_json("https://open.tiktokapis.com/v2/post/publish/creator_info/query/", {}, headers=hdrs)
    err_obj = c_info.get("error") or {}
    if err_obj.get("code") and err_obj.get("code") != "ok":
        raise RuntimeError(f"TikTok creator_info ({err_obj.get('code')}): {err_obj.get('message')}")
    c_data = c_info.get("data") or {}
    return {
        "ok": True,
        "is_sandbox": False,
        "creator_nickname": str(c_data.get("creator_nickname") or fallback_nick),
        "creator_username": str(c_data.get("creator_username") or acc.get("account_handle") or ""),
        "creator_avatar_url": str(c_data.get("creator_avatar_url") or ""),
        "privacy_level_options": list(c_data.get("privacy_level_options") or ["SELF_ONLY"]),
        "comment_disabled": bool(c_data.get("comment_disabled", False)),
        "duet_disabled": bool(c_data.get("duet_disabled", False)),
        "stitch_disabled": bool(c_data.get("stitch_disabled", False)),
        "max_video_post_duration_sec": int(c_data.get("max_video_post_duration_sec") or 600),
    }


def _upload_tiktok_video(
    access_token: str,
    media_path: Path,
    payload: dict[str, Any],
) -> tuple[str, str]:
    """Sube video real a TikTok mediante Content Posting API v2 (creator_info -> init -> PUT)."""
    if not access_token:
        raise ValueError("Falta access_token OAuth de TikTok. Vincula tu cuenta mediante OAuth Real.")
    hdrs = {"Authorization": f"Bearer {access_token}"}

    # 1. Verificar capacidades y privacidad permitida de la cuenta
    c_info = _http_post_json("https://open.tiktokapis.com/v2/post/publish/creator_info/query/", {}, headers=hdrs)
    c_data = (c_info.get("data") or {})
    allowed_priv = c_data.get("privacy_level_options") or ["SELF_ONLY"]
    req_priv = str(payload.get("privacy") or "").strip()
    if not req_priv:
        raise ValueError("Debes elegir manualmente la privacidad de TikTok antes de publicar.")
    if req_priv not in allowed_priv:
        raise ValueError(f"La privacidad '{req_priv}' no está habilitada para esta cuenta TikTok ({', '.join(allowed_priv)}).")

    brand_content = bool(payload.get("brand_content_toggle", False))
    brand_organic = bool(payload.get("brand_organic_toggle", False))
    if bool(payload.get("commercial_disclosure", False)) and not (brand_content or brand_organic):
        raise ValueError("Selecciona 'Tu propia marca' o 'Contenido patrocinado' al activar divulgación comercial.")
    if brand_content and req_priv == "SELF_ONLY":
        raise ValueError("El contenido patrocinado (Branded Content) no puede publicarse como 'Solo yo' en TikTok.")

    disable_comment = bool(c_data.get("comment_disabled", False)) or (not bool(payload.get("allow_comment", False)))
    disable_duet = bool(c_data.get("duet_disabled", False)) or (not bool(payload.get("allow_duet", False)))
    disable_stitch = bool(c_data.get("stitch_disabled", False)) or (not bool(payload.get("allow_stitch", False)))

    file_size = media_path.stat().st_size
    chunk_size = min(file_size, 10 * 1024 * 1024)
    total_chunks = max(1, int(math.ceil(file_size / float(chunk_size))))

    init_body = {
        "post_info": {
            "title": str(payload.get("description") or payload.get("title") or "")[:2200],
            "privacy_level": req_priv,
            "disable_comment": disable_comment,
            "disable_duet": disable_duet,
            "disable_stitch": disable_stitch,
            "brand_content_toggle": brand_content,
            "brand_organic_toggle": brand_organic,
        },
        "source_info": {
            "source": "FILE_UPLOAD",
            "video_size": file_size,
            "chunk_size": chunk_size,
            "total_chunk_count": total_chunks,
        },
    }
    init_res = _http_post_json("https://open.tiktokapis.com/v2/post/publish/video/init/", init_body, headers=hdrs, timeout=25)
    err_obj = init_res.get("error") or {}
    if err_obj.get("code") and err_obj.get("code") != "ok":
        raise RuntimeError(f"TikTok API ({err_obj.get('code')}): {err_obj.get('message')}")
    d_init = init_res.get("data") or {}
    pub_id = str(d_init.get("publish_id") or "")
    up_url = str(d_init.get("upload_url") or "")
    if not (pub_id and up_url):
        raise RuntimeError(f"TikTok no devolvió upload_url: {init_res}")

    with media_path.open("rb") as f_in:
        offset = 0
        while offset < file_size:
            chunk = f_in.read(chunk_size)
            if not chunk:
                break
            end_b = offset + len(chunk) - 1
            put_req = urllib.request.Request(
                up_url,
                data=chunk,
                headers={
                    "Content-Type": "video/mp4",
                    "Content-Length": str(len(chunk)),
                    "Content-Range": f"bytes {offset}-{end_b}/{file_size}",
                },
                method="PUT",
            )
            with urllib.request.urlopen(put_req, timeout=180):
                pass
            offset += len(chunk)

    return pub_id, f"https://www.tiktok.com/@{payload.get('handle', '')}"


def _upload_instagram_reel(
    access_token: str,
    ig_user_id: str,
    media_path: Path,
    payload: dict[str, Any],
) -> tuple[str, str]:
    """Publica Reel real en Instagram Business/Creator vía Meta Graph API (requiere URL HTTPS pública)."""
    if not (access_token and ig_user_id):
        raise ValueError("Falta token OAuth de Meta o Instagram Business Account ID vinculado.")
    cfg = load_oauth_clients()
    pub_base = str(cfg.get("public_base_url") or "http://127.0.0.1:8765").rstrip("/")
    if not pub_base.startswith("https://") or "127.0.0.1" in pub_base or "localhost" in pub_base:
        raise ValueError(
            "Instagram Graph API exige una URL HTTPS pública para descargar el MP4 (no acepta 127.0.0.1/localhost). "
            "Configura un dominio o túnel HTTPS en 'Public Base URL' dentro de Ajustes -> Credenciales OAuth."
        )

    tok_media = register_temp_public_media(media_path)
    video_url = f"{pub_base}/api/media-public/{tok_media}"
    caption = str(payload.get("description") or payload.get("title") or "")[:2200]
    share_feed = "true" if payload.get("share_to_feed", True) else "false"
    create_res = _http_post_form_json(
        f"https://graph.facebook.com/v20.0/{ig_user_id}/media",
        {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "share_to_feed": share_feed,
            "access_token": access_token,
        },
    )
    creation_id = str(create_res.get("id") or "")
    if not creation_id:
        raise RuntimeError(f"Meta Graph API no creó el contenedor Reel: {create_res}")

    for _ in range(24):
        st = _http_get_json(f"https://graph.facebook.com/v20.0/{creation_id}?fields=status_code&access_token={urllib.parse.quote(access_token)}")
        code = str(st.get("status_code") or "")
        if code == "FINISHED":
            break
        if code == "ERROR":
            raise RuntimeError(f"Meta falló procesando el Reel: {st}")
        time.sleep(2.5)

    pub_res = _http_post_form_json(
        f"https://graph.facebook.com/v20.0/{ig_user_id}/media_publish",
        {"creation_id": creation_id, "access_token": access_token},
    )
    ig_media_id = str(pub_res.get("id") or "")
    return ig_media_id, f"https://www.instagram.com/reels/"


def exchange_oauth_code_and_link(
    provider: str,
    code: str,
    user_id: str,
    purpose: str = "link",
) -> dict[str, Any]:
    """Intercambia el código OAuth 2.0 real por tokens y vincula el canal real al usuario."""
    prov = str(provider or "").strip().lower()
    cfg = load_oauth_clients()
    base_url = str(cfg.get("public_base_url") or "http://127.0.0.1:8765").rstrip("/")
    redirect_uri = f"{base_url}/api/oauth/callback/{prov}"

    if prov in ("google", "youtube", "google_drive"):
        tok = _http_post_form_json(
            "https://oauth2.googleapis.com/token",
            {
                "code": code,
                "client_id": cfg.get("google_client_id", ""),
                "client_secret": cfg.get("google_client_secret", ""),
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
        )
        at = str(tok.get("access_token") or "")
        rt = str(tok.get("refresh_token") or "")
        uinfo = _http_get_json("https://openidconnect.googleapis.com/v1/userinfo", headers={"Authorization": f"Bearer {at}"})
        email = str(uinfo.get("email") or "")
        name = str(uinfo.get("name") or email.split("@")[0])
        handle = email
        if prov == "youtube":
            try:
                yt = _http_get_json(
                    "https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true",
                    headers={"Authorization": f"Bearer {at}"},
                )
                ch = (yt.get("items") or [{}])[0].get("snippet") or {}
                handle = str(ch.get("customUrl") or ch.get("title") or name).lstrip("@")
                name = str(ch.get("title") or name)
            except Exception:
                pass
        if purpose == "login" and not user_id:
            usr, s_tok = login_or_create_oauth_user("google", email, name, avatar_url=str(uinfo.get("picture") or ""), access_token=at, refresh_token=rt, is_demo=False)
            return {"user": usr, "token": s_tok, "handle": handle}
        usr = link_user_account(user_id, prov, handle, account_name=name, access_token=at, refresh_token=rt, is_demo=False)
        return {"user": usr, "handle": handle}

    if prov == "tiktok":
        tok = _http_post_form_json(
            "https://open.tiktokapis.com/v2/oauth/token/",
            {
                "client_key": cfg.get("tiktok_client_key", ""),
                "client_secret": cfg.get("tiktok_client_secret", ""),
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": redirect_uri,
            },
        )
        at = str(tok.get("access_token") or "")
        rt = str(tok.get("refresh_token") or "")
        uinfo = _http_get_json(
            "https://open.tiktokapis.com/v2/user/info/?fields=open_id,display_name,username",
            headers={"Authorization": f"Bearer {at}"},
        )
        uobj = (uinfo.get("data") or {}).get("user") or {}
        handle = str(uobj.get("username") or uobj.get("display_name") or "tiktok_user").lstrip("@")
        usr = link_user_account(user_id, "tiktok", handle, account_name=str(uobj.get("display_name") or handle), access_token=at, refresh_token=rt, is_demo=False, metadata={"open_id": uobj.get("open_id")})
        return {"user": usr, "handle": handle}

    if prov in ("instagram", "facebook"):
        qs = urllib.parse.urlencode({
            "client_id": cfg.get("meta_app_id", ""),
            "client_secret": cfg.get("meta_app_secret", ""),
            "redirect_uri": redirect_uri,
            "code": code,
        })
        tok = _http_get_json(f"https://graph.facebook.com/v20.0/oauth/access_token?{qs}")
        at = str(tok.get("access_token") or "")
        pages = _http_get_json(f"https://graph.facebook.com/v20.0/me/accounts?fields=id,name,access_token,instagram_business_account{{id,username}}&access_token={urllib.parse.quote(at)}")
        pg = (pages.get("data") or [{}])[0]
        ig_obj = pg.get("instagram_business_account") or {}
        if prov == "instagram":
            if not ig_obj.get("id"):
                raise ValueError("Tu cuenta de Instagram debe ser Profesional (Business/Creator) y estar vinculada a una Página de Facebook.")
            handle = str(ig_obj.get("username") or "instagram_creator").lstrip("@")
            usr = link_user_account(user_id, "instagram", handle, account_name=handle, access_token=str(pg.get("access_token") or at), is_demo=False, metadata={"ig_user_id": str(ig_obj["id"])})
        else:
            handle = str(pg.get("name") or "facebook_page")
            usr = link_user_account(user_id, "facebook", handle, account_name=handle, access_token=str(pg.get("access_token") or at), is_demo=False, metadata={"page_id": str(pg.get("id") or "")})
        return {"user": usr, "handle": handle}

    if prov in ("twitch", "twitch_vod"):
        tok = _http_post_form_json(
            "https://id.twitch.tv/oauth2/token",
            {
                "client_id": cfg.get("twitch_client_id", ""),
                "client_secret": cfg.get("twitch_client_secret", ""),
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": redirect_uri,
            },
        )
        at = str(tok.get("access_token") or "")
        rt = str(tok.get("refresh_token") or "")
        uinfo = _http_get_json("https://api.twitch.tv/helix/users", headers={"Client-Id": cfg.get("twitch_client_id", ""), "Authorization": f"Bearer {at}"})
        uobj = (uinfo.get("data") or [{}])[0]
        login = str(uobj.get("login") or "twitch_user")
        if purpose == "login" and not user_id:
            usr, s_tok = login_or_create_oauth_user("twitch", str(uobj.get("email") or f"{login}@twitch.tv"), str(uobj.get("display_name") or login), avatar_url=str(uobj.get("profile_image_url") or ""), provider_user_id=str(uobj.get("id") or ""), handle=login, access_token=at, refresh_token=rt, is_demo=False)
            return {"user": usr, "token": s_tok, "handle": login}
        usr = link_user_account(user_id, prov, login, account_name=str(uobj.get("display_name") or login), access_token=at, refresh_token=rt, is_demo=False, metadata={"twitch_user_id": str(uobj.get("id") or "")})
        return {"user": usr, "handle": login}

    raise ValueError(f"Intercambio OAuth no implementado para {prov}")


def publish_to_social_network(
    user: dict[str, Any],
    provider: str,
    media_path: Path,
    duration_sec: float,
    aspect_mode: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Valida reglas de duración (>3 min YouTube/TikTok) y publica en red social real (si OAuth conectado) o indica Sandbox."""
    prov = str(provider or "").strip().lower()
    if prov not in SOCIAL_PROVIDERS:
        raise ValueError(f"Red social no soportada: {prov}")
    if int(user["plan"]["max_social_accounts"]) <= 0:
        raise PermissionError("Tu Plan Gratuito no permite publicar en redes sociales. Actualiza a Plus o Pro.")

    linked = [a for a in (user.get("linked_accounts") or []) if a.get("provider") == prov]
    if not linked:
        raise ValueError(f"No tienes ninguna cuenta de {SOCIAL_PROVIDERS[prov]['name']} vinculada en tu perfil.")

    dur = max(1.0, float(duration_sec or 30.0))
    is_over_3m = dur > 180.0
    spec = SOCIAL_PROVIDERS[prov]
    if prov == "tiktok" and dur > spec["api_max_sec"]:
        raise ValueError(
            f"Este video dura {int(dur)}s ({dur/60:.1f} min). La API oficial de TikTok permite máximo 10 minutos (600s); "
            "descárgalo para subirlo directamente desde TikTok Web/App."
        )

    title = str(payload.get("title") or "").strip()
    if prov in ("youtube", "twitch", "facebook") and not title:
        raise ValueError("El título es obligatorio para publicar en esta red.")
    caption = str(payload.get("description") or payload.get("caption") or "").strip()
    if prov in ("tiktok", "instagram", "x") and not (caption or title):
        raise ValueError("La descripción / caption es obligatoria para esta red.")
    if prov == "tiktok":
        tt_priv = str(payload.get("privacy") or "").strip()
        if not tt_priv:
            raise ValueError("Debes seleccionar la privacidad del video en TikTok antes de publicar.")
        tt_bc = bool(payload.get("brand_content_toggle", False))
        tt_bo = bool(payload.get("brand_organic_toggle", False))
        if bool(payload.get("commercial_disclosure", False)) and not (tt_bc or tt_bo):
            raise ValueError("Selecciona 'Tu propia marca' o 'Contenido patrocinado' al divulgar contenido comercial.")
        if tt_bc and tt_priv == "SELF_ONLY":
            raise ValueError("El contenido patrocinado (Branded Content) en TikTok no puede publicarse como Privado (Solo yo).")
        if "music_usage_confirmed" in payload and not bool(payload.get("music_usage_confirmed")):
            raise ValueError("Debes aceptar la Confirmación de Uso de Música de TikTok.")

    format_type = "long_video" if (is_over_3m or aspect_mode == "16:9") else ("reel" if prov in ("instagram", "facebook") else "short")
    if prov == "youtube":
        format_type = "youtube_video_long" if (is_over_3m or aspect_mode == "16:9") else "youtube_short"
    elif prov == "tiktok":
        format_type = "tiktok_long_3_10m" if is_over_3m else "tiktok_short_<=3m"

    pub_id = f"pub_{secrets.token_hex(6)}"
    acc = linked[0]
    acc_db = _get_linked_account_tokens(str(user["id"]), str(acc["id"]))
    is_demo = bool(acc.get("is_demo", True)) or not bool(acc_db.get("access_token"))
    ext_url = ""
    status = "sandbox_not_published"
    published_live = False

    if not is_demo:
        at = str(acc_db.get("access_token") or "")
        rt = str(acc_db.get("refresh_token") or "")
        meta = acc.get("metadata") or {}
        if prov == "youtube":
            pub_id, ext_url = _upload_youtube_video(at, rt, str(user["id"]), str(acc["id"]), media_path, payload)
        elif prov == "tiktok":
            pub_id, ext_url = _upload_tiktok_video(at, media_path, {**payload, "handle": acc["account_handle"]})
        elif prov == "instagram":
            pub_id, ext_url = _upload_instagram_reel(at, str(meta.get("ig_user_id") or ""), media_path, payload)
        else:
            raise ValueError(f"La subida directa por API para {spec['name']} requiere configurar su cliente OAuth 2.0 en Ajustes.")
        status = "published_live"
        published_live = True

    conn = _connect_db()
    try:
        conn.execute(
            "INSERT INTO publish_history (id, user_id, provider, media_path, title, duration_sec, format_type, payload_json, status, external_url, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                pub_id,
                str(user["id"]),
                prov,
                str(media_path),
                (title or caption)[:120],
                round(dur, 2),
                format_type,
                json.dumps(payload, ensure_ascii=False),
                status,
                ext_url,
                time.time(),
            ),
        )
        conn.commit()
    finally:
        conn.close()

    return {
        "ok": True,
        "publish_id": pub_id,
        "provider": prov,
        "provider_name": spec["name"],
        "account_handle": acc["account_handle"],
        "format_type": format_type,
        "is_over_3m": is_over_3m,
        "status": status,
        "published_live": published_live,
        "external_url": ext_url,
        "message": (
            f"Publicado realmente en {spec['name']} (@{acc['account_handle']}) como {format_type}."
            if published_live else
            f"Simulación Sandbox: NO se subió a {spec['name']} (@{acc['account_handle']}) porque falta conectar OAuth Real con credenciales de desarrollador."
        ),
    }



def build_oauth_start_url(provider: str, purpose: str = "login", state_token: str = "") -> dict[str, Any]:
    """Construye la URL OAuth 2.0 real si hay Client ID configurado; si no, indica Modo Sandbox/Demo."""
    prov = str(provider or "").strip().lower()
    cfg = load_oauth_clients()
    base_url = str(cfg.get("public_base_url") or "http://127.0.0.1:8765").rstrip("/")
    redirect_uri = f"{base_url}/api/oauth/callback/{prov}"
    st = state_token or f"{purpose}:{secrets.token_hex(6)}"

    if prov in ("google", "youtube", "google_drive"):
        cid = str(cfg.get("google_client_id") or "").strip()
        if not cid:
            return {"real_oauth": False, "provider": prov, "redirect_uri": redirect_uri}
        scopes = ["openid", "email", "profile"]
        if prov == "youtube" or (prov == "google" and purpose == "link"):
            scopes.append("https://www.googleapis.com/auth/youtube.upload")
        if prov == "google_drive" or (prov == "google" and purpose == "link"):
            # Usar drive.file (no restringido) en lugar de drive.readonly para evitar auditoría CASA
            scopes.append("https://www.googleapis.com/auth/drive.file")
        qs = urllib.parse.urlencode({
            "client_id": cid,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": " ".join(scopes),
            "access_type": "offline",
            "prompt": "consent",
            "state": st,
        })
        return {"real_oauth": True, "provider": prov, "auth_url": f"https://accounts.google.com/o/oauth2/v2/auth?{qs}"}

    if prov in ("twitch", "twitch_vod"):
        cid = str(cfg.get("twitch_client_id") or "").strip()
        if not cid:
            return {"real_oauth": False, "provider": prov, "redirect_uri": redirect_uri}
        qs = urllib.parse.urlencode({
            "client_id": cid,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "user:read:email",
            "state": st,
        })
        return {"real_oauth": True, "provider": prov, "auth_url": f"https://id.twitch.tv/oauth2/authorize?{qs}"}

    if prov == "tiktok":
        ckey = str(cfg.get("tiktok_client_key") or "").strip()
        if not ckey:
            return {"real_oauth": False, "provider": prov, "redirect_uri": redirect_uri}
        qs = urllib.parse.urlencode({
            "client_key": ckey,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "user.info.basic,video.publish,video.upload",
            "state": st,
        })
        return {"real_oauth": True, "provider": prov, "auth_url": f"https://www.tiktok.com/v2/auth/authorize/?{qs}"}

    if prov in ("instagram", "facebook"):
        mid = str(cfg.get("meta_app_id") or "").strip()
        if not mid:
            return {"real_oauth": False, "provider": prov, "redirect_uri": redirect_uri}
        scopes = (
            "instagram_business_basic,instagram_business_content_publish"
            if prov == "instagram" else
            "pages_show_list,pages_read_engagement,publish_video"
        )
        qs = urllib.parse.urlencode({
            "client_id": mid,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": scopes,
            "state": st,
        })
        return {"real_oauth": True, "provider": prov, "auth_url": f"https://www.facebook.com/v20.0/dialog/oauth?{qs}"}

    if prov == "onedrive":
        mcid = str(cfg.get("microsoft_client_id") or "").strip()
        if not mcid:
            return {"real_oauth": False, "provider": prov, "redirect_uri": redirect_uri}
        qs = urllib.parse.urlencode({
            "client_id": mcid,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "Files.Read User.Read offline_access",
            "state": st,
        })
        return {"real_oauth": True, "provider": prov, "auth_url": f"https://login.microsoftonline.com/common/oauth2/v2.0/authorize?{qs}"}

    return {"real_oauth": False, "provider": prov, "redirect_uri": redirect_uri}


def list_publish_history(user_id: str, limit: int = 20) -> list[dict[str, Any]]:
    conn = _connect_db()
    try:
        rows = conn.execute(
            "SELECT id, provider, media_path, title, duration_sec, format_type, status, external_url, created_at "
            "FROM publish_history WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# ==================== COLA DE JOBS PERSISTENTE (MULTI-USUARIO) ====================

def _format_job_row(row: sqlite3.Row) -> dict[str, Any]:
    try:
        payload = json.loads(row["payload_json"] or "{}")
    except Exception:
        payload = {}
    try:
        result = json.loads(row["result_json"] or "{}")
    except Exception:
        result = {}
    return {
        "id": str(row["id"]),
        "user_id": str(row["user_id"] or ""),
        "project_id": str(row["project_id"] or ""),
        "job_type": str(row["job_type"]),
        "status": str(row["status"]),
        "running": str(row["status"]) in ("queued", "running"),
        "progress": int(row["progress"] or 0),
        "message": str(row["message"] or ""),
        "payload": payload,
        "result": result,
        "error": str(row["error_text"] or ""),
        "created_at": float(row["created_at"] or 0.0),
        "started_at": float(row["started_at"] or 0.0),
        "finished_at": float(row["finished_at"] or 0.0),
    }


def count_active_user_jobs(user_id: str | None) -> int:
    uid = str(user_id or "")
    conn = _connect_db()
    try:
        row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM jobs WHERE user_id = ? AND status IN ('queued', 'running')",
            (uid,),
        ).fetchone()
        return int(row["cnt"] if row else 0)
    finally:
        conn.close()


def create_job(
    job_type: str,
    user_id: str | None = None,
    project_id: str = "",
    payload: dict[str, Any] | None = None,
    initial_message: str = "En cola de procesamiento...",
    plan_id: str = "pro",
) -> dict[str, Any]:
    uid = str(user_id or "")
    if uid:
        max_q = int(MAX_ACTIVE_JOBS_BY_PLAN.get(plan_id, 1))
        if count_active_user_jobs(uid) >= max_q:
            raise PermissionError(
                f"Ya tienes {max_q} trabajo(s) en cola/proceso en tu plan {plan_id.upper()}. Espera a que termine o actualiza tu plan."
            )
    jid = f"job_{secrets.token_hex(8)}"
    now_ts = time.time()
    conn = _connect_db()
    try:
        conn.execute(
            "INSERT INTO jobs (id, user_id, project_id, job_type, status, progress, message, payload_json, created_at) "
            "VALUES (?, ?, ?, ?, 'queued', 2, ?, ?, ?)",
            (jid, uid, str(project_id or ""), str(job_type), str(initial_message), json.dumps(payload or {}, ensure_ascii=False), now_ts),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (jid,)).fetchone()
        return _format_job_row(row)
    finally:
        conn.close()


def update_job(
    job_id: str,
    status: str | None = None,
    progress: int | None = None,
    message: str | None = None,
    result: dict[str, Any] | None = None,
    error: str | None = None,
    project_id: str | None = None,
) -> dict[str, Any] | None:
    conn = _connect_db()
    try:
        sets: list[str] = []
        vals: list[Any] = []
        if status is not None:
            sets.append("status = ?")
            vals.append(status)
            if status == "running":
                sets.append("started_at = CASE WHEN started_at = 0 THEN ? ELSE started_at END")
                vals.append(time.time())
            elif status in ("done", "error", "cancelled"):
                sets.append("finished_at = ?")
                vals.append(time.time())
        if progress is not None:
            sets.append("progress = ?")
            vals.append(max(0, min(100, int(progress))))
        if message is not None:
            sets.append("message = ?")
            vals.append(str(message)[:300])
        if result is not None:
            sets.append("result_json = ?")
            vals.append(json.dumps(result, ensure_ascii=False))
        if error is not None:
            sets.append("error_text = ?")
            vals.append(str(error)[:1000])
        if project_id is not None:
            sets.append("project_id = ?")
            vals.append(str(project_id))
        if not sets:
            row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
            return _format_job_row(row) if row else None
        vals.append(job_id)
        conn.execute(f"UPDATE jobs SET {', '.join(sets)} WHERE id = ?", vals)
        conn.commit()
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return _format_job_row(row) if row else None
    finally:
        conn.close()


def get_job(job_id: str, user_id: str | None = None) -> dict[str, Any] | None:
    conn = _connect_db()
    try:
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if not row:
            return None
        if user_id and str(row["user_id"] or "") and str(row["user_id"]) != str(user_id):
            raise PermissionError("No tienes acceso a este trabajo.")
        return _format_job_row(row)
    finally:
        conn.close()


def latest_user_job_by_type(job_type: str, user_id: str | None = None) -> dict[str, Any] | None:
    uid = str(user_id or "")
    conn = _connect_db()
    try:
        row = conn.execute(
            "SELECT * FROM jobs WHERE user_id = ? AND job_type = ? ORDER BY created_at DESC LIMIT 1",
            (uid, job_type),
        ).fetchone()
        return _format_job_row(row) if row else None
    finally:
        conn.close()


def list_user_jobs(user_id: str | None = None, limit: int = 20) -> list[dict[str, Any]]:
    uid = str(user_id or "")
    conn = _connect_db()
    try:
        rows = conn.execute(
            "SELECT * FROM jobs WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (uid, limit),
        ).fetchall()
        return [_format_job_row(r) for r in rows]
    finally:
        conn.close()


def claim_next_queued_job() -> dict[str, Any] | None:
    """Reclama atómicamente el siguiente job pendiente para el worker."""
    conn = _connect_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT * FROM jobs WHERE status = 'queued' ORDER BY created_at ASC LIMIT 1"
        ).fetchone()
        if not row:
            conn.commit()
            return None
        now_ts = time.time()
        cur = conn.execute(
            "UPDATE jobs SET status = 'running', started_at = ? WHERE id = ? AND status = 'queued'",
            (now_ts, row["id"]),
        )
        conn.commit()
        if cur.rowcount == 0:
            return None
        row2 = conn.execute("SELECT * FROM jobs WHERE id = ?", (row["id"],)).fetchone()
        return _format_job_row(row2) if row2 else None
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        return None
    finally:
        conn.close()


# ==================== UPLOAD POR CHUNKS (NAVEGADOR -> SERVIDOR) ====================

def init_chunked_upload(
    user_id: str | None,
    filename: str,
    total_size: int,
    plan_id: str = "free",
) -> dict[str, Any]:
    clean_name = re.sub(r"[^a-zA-Z0-9._-]+", "_", Path(str(filename or "video.mp4")).name).strip("._") or "video.mp4"
    ext = Path(clean_name).suffix.lower()
    if ext not in (".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"):
        raise ValueError(f"Formato no soportado ({ext}). Usa MP4, MOV, MKV, WebM o AVI.")
    max_mb = int(MAX_UPLOAD_MB_BY_PLAN.get(plan_id, 2048))
    if int(total_size) <= 0 or int(total_size) > max_mb * 1024 * 1024:
        raise ValueError(f"Tamaño inválido ({total_size / (1024*1024):.1f} MB). Límite para tu plan: {max_mb} MB.")

    up_id = f"up_{secrets.token_hex(8)}"
    tmp_dir = safe_user_storage_dir(user_id, f"temp/uploads/{up_id}")
    tmp_dir.mkdir(parents=True, exist_ok=True)
    init_saas_db()
    conn = _connect_db()
    try:
        conn.execute(
            "INSERT INTO chunk_uploads (id, user_id, filename, total_size, received_chunks, temp_dir, status, created_at) "
            "VALUES (?, ?, ?, ?, 0, ?, 'uploading', ?)",
            (up_id, str(user_id or ""), clean_name, int(total_size), str(tmp_dir), time.time()),
        )
        conn.commit()
    finally:
        conn.close()
    return {"upload_id": up_id, "filename": clean_name, "chunk_size": 8 * 1024 * 1024}


def write_upload_chunk(upload_id: str, index: int, chunk_bytes: bytes, user_id: str | None = None) -> dict[str, Any]:
    conn = _connect_db()
    try:
        row = conn.execute("SELECT * FROM chunk_uploads WHERE id = ?", (upload_id,)).fetchone()
        if not row:
            raise ValueError("Sesión de subida no encontrada.")
        if user_id and str(row["user_id"] or "") != str(user_id):
            raise PermissionError("Esta subida pertenece a otro usuario.")
        tmp_dir = Path(str(row["temp_dir"]))
        tmp_dir.mkdir(parents=True, exist_ok=True)
        part_path = tmp_dir / f"part_{int(index):06d}.bin"
        part_path.write_bytes(chunk_bytes)
        parts_count = len(list(tmp_dir.glob("part_*.bin")))
        conn.execute("UPDATE chunk_uploads SET received_chunks = ? WHERE id = ?", (parts_count, upload_id))
        conn.commit()
        return {"upload_id": upload_id, "index": int(index), "received_chunks": parts_count, "bytes": len(chunk_bytes)}
    finally:
        conn.close()


def complete_chunked_upload(upload_id: str, user_id: str | None = None) -> Path:
    conn = _connect_db()
    try:
        row = conn.execute("SELECT * FROM chunk_uploads WHERE id = ?", (upload_id,)).fetchone()
        if not row:
            raise ValueError("Sesión de subida no encontrada.")
        if user_id and str(row["user_id"] or "") != str(user_id):
            raise PermissionError("Esta subida pertenece a otro usuario.")
        tmp_dir = Path(str(row["temp_dir"]))
        parts = sorted(tmp_dir.glob("part_*.bin"))
        if not parts:
            raise ValueError("No se recibieron fragmentos del video.")
        up_dir = safe_user_storage_dir(user_id, "uploads")
        out_path = up_dir / f"{int(time.time())}_{row['filename']}"
        total_written = 0
        with out_path.open("wb") as fout:
            for p in parts:
                data = p.read_bytes()
                fout.write(data)
                total_written += len(data)
        expected = int(row["total_size"])
        if total_written != expected:
            out_path.unlink(missing_ok=True)
            raise ValueError(f"Archivo incompleto: recibidos {total_written} bytes de {expected} esperados.")
        shutil.rmtree(tmp_dir, ignore_errors=True)
        conn.execute("UPDATE chunk_uploads SET status = 'completed' WHERE id = ?", (upload_id,))
        conn.commit()
        return out_path
    finally:
        conn.close()


def cleanup_expired_storage() -> dict[str, int]:
    """Limpia chunks huérfanos (>24h) y temporales (>6h) para cuidar el NVMe del VPS."""
    now = time.time()
    removed_uploads = 0
    removed_temps = 0
    conn = _connect_db()
    try:
        stale = conn.execute("SELECT id, temp_dir FROM chunk_uploads WHERE status = 'uploading' AND created_at < ?", (now - 86400,)).fetchall()
        for r in stale:
            shutil.rmtree(str(r["temp_dir"]), ignore_errors=True)
            conn.execute("DELETE FROM chunk_uploads WHERE id = ?", (r["id"],))
            removed_uploads += 1
        conn.commit()
    finally:
        conn.close()
    users_root = DATA_DIR / "users"
    if users_root.exists():
        for tdir in users_root.glob("*/temp/*"):
            try:
                if tdir.stat().st_mtime < (now - 21600):
                    if tdir.is_dir():
                        shutil.rmtree(tdir, ignore_errors=True)
                    else:
                        tdir.unlink(missing_ok=True)
                    removed_temps += 1
            except Exception:
                pass
    return {"removed_uploads": removed_uploads, "removed_temps": removed_temps}


# ==================== STRIPE CHECKOUT, PORTAL Y WEBHOOKS ====================

def create_stripe_checkout_session(user: dict[str, Any], plan_id: str) -> dict[str, Any]:
    if plan_id not in ("plus", "pro"):
        raise ValueError("Solo los planes Plus o Pro requieren suscripción de pago.")
    secret_key = str(os.environ.get("STRIPE_SECRET_KEY") or "").strip()
    price_id = str(os.environ.get("STRIPE_PRICE_PLUS" if plan_id == "plus" else "STRIPE_PRICE_PRO") or "").strip()
    cfg = load_oauth_clients()
    base_url = str(cfg.get("public_base_url") or "http://127.0.0.1:8765").rstrip("/")
    if not (secret_key and price_id):
        if not is_billing_enforced():
            upd = update_user_plan(str(user["id"]), plan_id)
            return {"ok": True, "mode": "sandbox_instant", "user": upd, "message": f"Plan actualizado a {upd['plan']['name']} (Stripe en modo prueba)."}
        raise ValueError("Faltan variables STRIPE_SECRET_KEY y STRIPE_PRICE_PLUS/PRO en el servidor.")

    form = {
        "mode": "subscription",
        "success_url": f"{base_url}/?billing=success&plan={plan_id}",
        "cancel_url": f"{base_url}/?billing=cancel",
        "line_items[0][price]": price_id,
        "line_items[0][quantity]": "1",
        "client_reference_id": str(user["id"]),
        "customer_email": str(user["email"]),
        "metadata[user_id]": str(user["id"]),
        "metadata[plan_id]": plan_id,
    }
    encoded = urllib.parse.urlencode(form).encode("utf-8")
    req = urllib.request.Request(
        "https://api.stripe.com/v1/checkout/sessions",
        data=encoded,
        headers={"Authorization": f"Bearer {secret_key}", "Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        res = json.loads(resp.read().decode("utf-8"))
    return {"ok": True, "mode": "stripe_checkout", "checkout_url": str(res.get("url") or ""), "session_id": str(res.get("id") or "")}


def create_stripe_portal_session(user: dict[str, Any]) -> dict[str, Any]:
    secret_key = str(os.environ.get("STRIPE_SECRET_KEY") or "").strip()
    cust_id = str(user.get("stripe_customer_id") or "").strip()
    if not (secret_key and cust_id):
        raise ValueError("No hay suscripción Stripe activa asociada a esta cuenta.")
    cfg = load_oauth_clients()
    base_url = str(cfg.get("public_base_url") or "http://127.0.0.1:8765").rstrip("/")
    encoded = urllib.parse.urlencode({"customer": cust_id, "return_url": base_url}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.stripe.com/v1/billing_portal/sessions",
        data=encoded,
        headers={"Authorization": f"Bearer {secret_key}", "Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        res = json.loads(resp.read().decode("utf-8"))
    return {"ok": True, "portal_url": str(res.get("url") or "")}


def verify_stripe_signature(raw_body: bytes, sig_header: str, webhook_secret: str) -> bool:
    if not (sig_header and webhook_secret):
        return False
    parts = {}
    for item in sig_header.split(","):
        if "=" in item:
            k, v = item.strip().split("=", 1)
            parts.setdefault(k, []).append(v)
    t_vals = parts.get("t") or []
    v1_vals = parts.get("v1") or []
    if not (t_vals and v1_vals):
        return False
    signed_payload = f"{t_vals[0]}.".encode("utf-8") + raw_body
    expected = hmac.new(webhook_secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    return any(hmac.compare_digest(expected, sig) for sig in v1_vals)


def handle_stripe_webhook(raw_body: bytes, sig_header: str) -> dict[str, Any]:
    wh_sec = str(os.environ.get("STRIPE_WEBHOOK_SECRET") or "").strip()
    if wh_sec and not verify_stripe_signature(raw_body, sig_header, wh_sec):
        raise PermissionError("Firma Stripe-Signature inválida.")
    event = json.loads(raw_body.decode("utf-8"))
    etype = str(event.get("type") or "")
    obj = ((event.get("data") or {}).get("object") or {})
    conn = _connect_db()
    try:
        if etype == "checkout.session.completed":
            uid = str(obj.get("client_reference_id") or (obj.get("metadata") or {}).get("user_id") or "")
            plan_id = str((obj.get("metadata") or {}).get("plan_id") or "plus")
            if plan_id not in PLANS:
                plan_id = "plus"
            cust_id = str(obj.get("customer") or "")
            sub_id = str(obj.get("subscription") or "")
            if uid:
                conn.execute(
                    "UPDATE users SET plan_id = ?, stripe_customer_id = ?, stripe_subscription_id = ?, subscription_status = 'active' WHERE id = ?",
                    (plan_id, cust_id, sub_id, uid),
                )
                conn.commit()
        elif etype == "customer.subscription.deleted":
            cust_id = str(obj.get("customer") or "")
            sub_id = str(obj.get("id") or "")
            conn.execute(
                "UPDATE users SET plan_id = 'free', subscription_status = 'cancelled' WHERE stripe_subscription_id = ? OR stripe_customer_id = ?",
                (sub_id, cust_id),
            )
            conn.commit()
        return {"ok": True, "event": etype}
    finally:
        conn.close()


# ==================== FEEDBACK PÚBLICO (SUGERENCIAS, MEJORAS Y BUGS) ====================

VALID_FEEDBACK_CATEGORIES = {"bug", "improvement", "suggestion", "question"}
VALID_FEEDBACK_SEVERITIES = {"low", "normal", "high", "blocking"}


def submit_feedback_report(payload: dict[str, Any], user: dict[str, Any] | None = None) -> dict[str, Any]:
    """Registra sugerencias, propuestas de mejora o reportes de bugs (público o usuario autenticado)."""
    init_saas_db()
    cat = str(payload.get("category") or "suggestion").strip().lower()
    if cat not in VALID_FEEDBACK_CATEGORIES:
        cat = "suggestion"
    severity = str(payload.get("severity") or "normal").strip().lower()
    if severity not in VALID_FEEDBACK_SEVERITIES:
        severity = "normal"
    module = re.sub(r"[^a-zA-Z0-9_.-]+", "_", str(payload.get("module") or "general").strip().lower())[:40] or "general"

    title = str(payload.get("title") or "").strip()
    description = str(payload.get("description") or "").strip()
    if len(title) < 4:
        raise ValueError("El asunto debe tener al menos 4 caracteres.")
    if len(description) < 10:
        raise ValueError("Describe con más detalle tu sugerencia o bug (mínimo 10 caracteres).")

    uid = str((user or {}).get("id") or "")
    contact_name = str(payload.get("contact_name") or (user or {}).get("name") or "").strip()[:100]
    contact_email = str(payload.get("contact_email") or (user or {}).get("email") or "").strip()[:160]
    if contact_email and "@" not in contact_email:
        raise ValueError("Ingresa un correo electrónico válido para poder darte seguimiento.")

    ctx = payload.get("context")
    if not isinstance(ctx, dict):
        ctx = {}
    safe_ctx = {str(k)[:40]: str(v)[:300] for k, v in ctx.items()}

    report_id = f"fb_{secrets.token_hex(6)}"
    now = time.time()
    conn = _connect_db()
    try:
        conn.execute(
            "INSERT INTO feedback_reports (id, user_id, contact_name, contact_email, category, module, severity, title, description, context_json, status, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'open', ?)",
            (
                report_id,
                uid,
                contact_name,
                contact_email,
                cat,
                module,
                severity,
                title[:160],
                description[:4000],
                json.dumps(safe_ctx, ensure_ascii=False),
                now,
            ),
        )
        conn.commit()
    finally:
        conn.close()

    return {
        "ok": True,
        "ticket_id": report_id,
        "status": "open",
        "category": cat,
        "message": f"¡Gracias! Recibimos tu reporte/sugerencia con folio #{report_id}.",
    }


def list_user_feedback_reports(user_id: str, limit: int = 25) -> list[dict[str, Any]]:
    """Lista únicamente los reportes enviados por el usuario autenticado."""
    uid = str(user_id or "").strip()
    if not uid:
        return []
    init_saas_db()
    conn = _connect_db()
    try:
        rows = conn.execute(
            "SELECT id, category, module, severity, title, status, created_at FROM feedback_reports WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (uid, max(1, min(100, int(limit)))),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
