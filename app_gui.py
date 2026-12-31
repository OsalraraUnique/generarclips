import argparse
import json
import mimetypes
import os
import random
import re
import socket
import subprocess
import sys
import threading
import traceback
import webbrowser
from functools import partial
from http.cookies import SimpleCookie
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

try:
    import tkinter as tk
    from tkinter import filedialog
except Exception:
    tk = None
    filedialog = None

from detector_viral import (
    _compute_audio_energy,
    _transcribe_full_video,
    analyze_video_for_viral_clips,
    build_youtube_recap_plan,
    diarizar_segmentos_por_voz,
    test_llm_connection,
    trim_internal_silences,
)
from game_profiles import detect_game_profile, load_game_profiles, save_game_profile
from resumen_169 import render_resumen_169
from saas_platform import (
    PLANS,
    SOCIAL_PROVIDERS,
    build_oauth_start_url,
    check_and_consume_minutes,
    complete_chunked_upload,
    create_job,
    create_stripe_checkout_session,
    create_stripe_portal_session,
    exchange_oauth_code_and_link,
    fetch_twitch_published_vods,
    get_google_picker_session,
    get_job,
    get_tiktok_creator_info,
    get_user_by_session,
    handle_stripe_webhook,
    import_cloud_video_url,
    import_twitch_vod_to_local,
    init_chunked_upload,
    is_billing_enforced,
    is_headless_mode,
    latest_user_job_by_type,
    link_user_account,
    list_publish_history,
    list_user_feedback_reports,
    list_user_jobs,
    load_oauth_clients,
    login_email_user,
    login_or_create_oauth_user,
    logout_session,
    publish_to_social_network,
    register_email_user,
    resolve_temp_public_media,
    save_oauth_clients,
    submit_feedback_report,
    unlink_user_account,
    update_download_preferences,
    update_job,
    update_user_plan,
    validate_render_feature_gates,
    write_upload_chunk,
)
from viro_effects import build_viro_auto_edit_plan, ensure_builtin_sfx_presets
from worker import process_job
from proyectos import (
    DATA_DIR,
    delete_project,
    is_path_within_user_scope,
    list_projects,
    load_app_config,
    load_or_init_project,
    load_project,
    probe_video_metadata,
    prune_expired_projects,
    safe_user_storage_dir,
    save_app_config,
    save_project,
)

BASE_DIR = Path(__file__).resolve().parent
PERFILES_FILE = DATA_DIR / "perfiles.json"
if not PERFILES_FILE.exists() and (BASE_DIR / "perfiles.json").exists():
    PERFILES_FILE = BASE_DIR / "perfiles.json"
FRAME_PREVIEW = BASE_DIR / "_temp_clip" / "preview_frame.png"
SCRIPT_CLIP = BASE_DIR / "hacer_clip.py"
SALIDA_DIR = DATA_DIR / "clips_salida"
TEMP_DIR = DATA_DIR / "_temp_clip"
LOG_FILE = DATA_DIR / "clipsbot_error.log"

_INLINE_WORKERS = max(1, min(4, int(os.environ.get("CONCURRENT_HEAVY_JOBS") or "1")))
_INLINE_SEM = threading.Semaphore(_INLINE_WORKERS)


def _dispatch_job_if_inline(job: dict) -> None:
    if str(os.environ.get("CLIPSBOT_EXTERNAL_WORKER") or "").strip().lower() in ("1", "true", "yes"):
        return

    def _runner() -> None:
        with _INLINE_SEM:
            update_job(job["id"], status="running")
            process_job(job)

    threading.Thread(target=_runner, daemon=True).start()

ESTADO_JOB = {
    "running": False,
    "log": "Listo para generar clips.\n",
    "ultima_salida": "",
    "error": "",
    "clip_id": "",
}

ESTADO_ANALISIS = {
    "running": False,
    "progress": 0,
    "message": "",
    "error": "",
    "project_id": "",
}

ESTADO_RESUMEN = {
    "running": False,
    "progress": 0,
    "message": "",
    "error": "",
    "ultima_salida": "",
    "project_id": "",
}

ESTADO_RESUMEN_PLAN = {
    "running": False,
    "progress": 0,
    "message": "",
    "error": "",
    "project_id": "",
}

MIME_OVERRIDES = {
    ".mp4": "video/mp4",
    ".m4v": "video/mp4",
    ".webm": "video/webm",
    ".mov": "video/quicktime",
    ".mkv": "video/x-matroska",
    ".avi": "video/x-msvideo",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".ogg": "audio/ogg",
    ".m4a": "audio/mp4",
    ".aac": "audio/aac",
    ".flac": "audio/flac",
}


def escribir_log(mensaje: str, es_error: bool = False) -> None:
    linea = mensaje if mensaje.endswith("\n") else mensaje + "\n"
    ESTADO_JOB["log"] += linea
    if len(ESTADO_JOB["log"]) > 24000:
        ESTADO_JOB["log"] = ESTADO_JOB["log"][-18000:]
    try:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with LOG_FILE.open("a", encoding="utf-8", errors="ignore") as f:
            f.write(linea)
    except Exception:
        pass
    if es_error:
        sys.stderr.write(linea)
    else:
        sys.stdout.write(linea)


def seleccionar_archivo_dialogo(tipo: str = "video") -> str:
    if is_headless_mode() or tk is None or filedialog is None:
        raise RuntimeError("El diálogo de archivos local está deshabilitado en modo servidor web; sube tu archivo desde el navegador.")
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    initial_dir = None
    if tipo == "imagen":
        title = "Seleccionar imagen o sticker"
        filetypes = [("Imágenes", "*.png *.jpg *.jpeg *.webp *.gif"), ("Todos los archivos", "*.*")]
    elif tipo == "audio":
        title = "Seleccionar música o efecto de sonido"
        filetypes = [("Audio", "*.mp3 *.wav *.ogg *.m4a *.aac *.flac"), ("Todos los archivos", "*.*")]
    elif tipo == "clip":
        title = "Seleccionar clip ya recortado"
        filetypes = [("Clips de video", "*.mp4 *.mov *.mkv *.webm *.avi"), ("Todos los archivos", "*.*")]
        if SALIDA_DIR.exists():
            initial_dir = str(SALIDA_DIR)
    else:
        title = "Seleccionar archivo de video"
        filetypes = [
            ("Videos compatibles", "*.mp4 *.avi *.mkv *.mov *.webm *.m4v"),
            ("MP4", "*.mp4"),
            ("AVI", "*.avi"),
            ("Todos los archivos", "*.*"),
        ]

    kwargs = {"title": title, "filetypes": filetypes}
    if initial_dir:
        kwargs["initialdir"] = initial_dir
    ruta = filedialog.askopenfilename(**kwargs)
    root.destroy()
    return ruta or ""


def extraer_frame(video_path: Path, tiempo: str, salida_png: Path) -> None:
    salida_png.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y",
        "-ss", tiempo,
        "-i", str(video_path),
        "-frames:v", "1",
        "-compression_level", "2",
        str(salida_png),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, errors="ignore")
    if proc.returncode != 0:
        escribir_log(f"[extraer_frame stderr]\n{proc.stderr}\n", es_error=True)
        raise RuntimeError(f"FFmpeg falló al extraer frame (código {proc.returncode})")


def construir_ruta_salida(video_path: Path, titulo: str = "") -> Path:
    SALIDA_DIR.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r'[\\/:*?"<>|]+', "_", (titulo or video_path.stem)).strip(" ._") or "clip"
    base_corto = slug[:54]
    for _ in range(50):
        codigo = f"{random.randint(0, 999):03d}"
        candidata = SALIDA_DIR / f"{base_corto}_{codigo}.mp4"
        if not candidata.exists():
            return candidata
    return SALIDA_DIR / f"{base_corto}_{random.randint(100, 999)}.mp4"


def cargar_config_perfiles() -> tuple[dict, str, dict]:
    base_default = {
        "modo": "split",
        "cam_pos": "top",
        "split_ratio": 0.333,
        "blur_sigma": 24,
        "blur_zoom": 1.0,
        "blur_dim": -0.18,
        "cam_crop": "600:410:12:632",
        "game_crop": "1920:1080:0:0",
        "estilo": "dinamico",
        "sub_margin_v": 280,
        "sub_margin_l": 60,
        "sub_margin_r": 60,
    }
    perfiles: dict = {}
    estilo_defecto = "dinamico"
    estilos_custom: dict = {}

    if PERFILES_FILE.exists():
        try:
            loaded = json.loads(PERFILES_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                if "_perfiles" in loaded and isinstance(loaded["_perfiles"], dict):
                    perfiles = dict(loaded["_perfiles"])
                    estilo_defecto = loaded.get("_estilo_defecto", "dinamico")
                    if isinstance(loaded.get("_estilos_custom"), dict):
                        estilos_custom = dict(loaded["_estilos_custom"])
                else:
                    perfiles = {k: v for k, v in loaded.items() if not k.startswith("_") and isinstance(v, dict)}
                    estilo_defecto = loaded.get("_estilo_defecto", "dinamico")
                    if isinstance(loaded.get("_estilos_custom"), dict):
                        estilos_custom = dict(loaded["_estilos_custom"])
        except Exception as e:
            escribir_log(f"[cargar_config_perfiles] Error leyendo perfiles.json: {e}\n", es_error=True)
            perfiles = {}

    if "Default" not in perfiles or not isinstance(perfiles["Default"], dict):
        perfiles = {"Default": base_default, **perfiles}

    return perfiles, estilo_defecto, estilos_custom


def guardar_config_perfiles(perfiles: dict, estilo_defecto: str, estilos_custom: dict | None = None) -> None:
    PERFILES_FILE.parent.mkdir(parents=True, exist_ok=True)
    if estilos_custom is None:
        _, _, estilos_custom = cargar_config_perfiles()
    payload = {
        "_estilo_defecto": estilo_defecto,
        "_estilos_custom": estilos_custom,
        "_perfiles": perfiles,
    }
    PERFILES_FILE.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def ejecutar_job_analisis(payload: dict) -> None:
    ESTADO_ANALISIS["running"] = True
    ESTADO_ANALISIS["progress"] = 2
    ESTADO_ANALISIS["message"] = "Preparando análisis..."
    ESTADO_ANALISIS["error"] = ""
    ESTADO_ANALISIS["project_id"] = str(payload.get("project_id", ""))

    def on_prog(msg: str, pct: int) -> None:
        ESTADO_ANALISIS["message"] = msg
        ESTADO_ANALISIS["progress"] = pct

    try:
        video_path = Path(str(payload["video"]).strip('"'))
        project = load_or_init_project(video_path)
        ESTADO_ANALISIS["project_id"] = project["id"]

        cfg = load_app_config()
        if isinstance(payload.get("llm_enabled"), bool):
            cfg["enabled"] = payload["llm_enabled"]

        perfiles, estilo_defecto, _ = cargar_config_perfiles()
        default_perfil = perfiles.get("Default", {})
        default_clip_settings = {
            "modo": payload.get("modo") or default_perfil.get("modo", "split"),
            "cam_pos": default_perfil.get("cam_pos", "top"),
            "split_ratio": default_perfil.get("split_ratio", 0.333),
            "blur_sigma": default_perfil.get("blur_sigma", 24),
            "blur_zoom": default_perfil.get("blur_zoom", 1.0),
            "blur_dim": default_perfil.get("blur_dim", -0.18),
            "cam_crop": payload.get("cam_crop") or default_perfil.get("cam_crop", "600:410:12:632"),
            "game_crop": payload.get("game_crop") or default_perfil.get("game_crop", "1920:1080:0:0"),
            "estilo": payload.get("estilo") or estilo_defecto,
            "subtitulos": True,
            "sub_margin_v": int(default_perfil.get("sub_margin_v", 280)),
            "sub_margin_l": int(default_perfil.get("sub_margin_l", 60)),
            "sub_margin_r": int(default_perfil.get("sub_margin_r", 60)),
        }

        pista_juego_raw = payload.get("pista_juego")
        pista_juego_val = int(pista_juego_raw) if (pista_juego_raw not in (None, "", "auto")) else None
        res = analyze_video_for_viral_clips(
            video_path=video_path,
            temp_dir=TEMP_DIR / f"analysis_{project['id']}",
            idioma=str(payload.get("idioma", "es")),
            whisper_size=str(payload.get("whisper_model", "small")),
            num_clips=int(payload.get("num_clips", 15)),
            min_dur=int(payload.get("min_dur", 30)),
            target_dur=int(payload.get("target_dur", 70)),
            max_dur=int(payload.get("max_dur", 180)),
            llm_config=cfg,
            default_clip_settings=default_clip_settings,
            game_profile_id=str(payload.get("game_profile_id", "auto")),
            pista_audio=int(payload.get("pista_audio", 0) or 0),
            pista_juego=pista_juego_val,
            on_progress=on_prog,
        )

        project["transcript"] = res["transcript"]
        project["clips"] = res["clips"]
        project["analysis_info"] = res["analysis_info"]
        project["story_context"] = res.get("story_context") or (res["analysis_info"] or {}).get("story_context") or {}
        project["analyzed"] = True
        save_project(project)
        ESTADO_ANALISIS["progress"] = 100
        ESTADO_ANALISIS["message"] = f"Listo: {len(res['clips'])} clips detectados."
    except Exception as e:
        tb = traceback.format_exc()
        ESTADO_ANALISIS["error"] = str(e)
        ESTADO_ANALISIS["message"] = f"Error: {e}"
        escribir_log(f"[ejecutar_job_analisis]\n{tb}\n", es_error=True)
    finally:
        ESTADO_ANALISIS["running"] = False


def ejecutar_job_clip(payload: dict) -> None:
    ESTADO_JOB["running"] = True
    ESTADO_JOB["error"] = ""
    ESTADO_JOB["clip_id"] = str(payload.get("clip_id", ""))
    escribir_log("\n=== NUEVO JOB DE CLIP ===\n")
    try:
        video_path = Path(payload["video"].strip('"'))
        salida_path = construir_ruta_salida(video_path, str(payload.get("titulo", "")))
        estilo_actual = str(payload.get("estilo", "dinamico"))

        _, _, estilos_custom = cargar_config_perfiles()
        ov_estilo = payload.get("estilo_custom")
        if not isinstance(ov_estilo, dict):
            ov_estilo = estilos_custom.get(estilo_actual)

        margin_l = int(payload.get("sub_margin_l", payload.get("sub_margin_lr", 60)))
        margin_r = int(payload.get("sub_margin_r", payload.get("sub_margin_lr", 60)))

        cmd = [
            sys.executable,
            str(SCRIPT_CLIP),
            "--video", str(video_path),
            "--inicio", str(payload["inicio"]),
            "--fin", str(payload["fin"]),
            "--salida", str(salida_path),
            "--pista", str(payload.get("pista", 0)),
            "--idioma", str(payload.get("idioma", "es")),
            "--modo", str(payload.get("modo", "split")),
            "--cam-crop", str(payload.get("cam_crop", "600:410:12:632")),
            "--game-crop", str(payload.get("game_crop", "1920:1080:0:0")),
            "--cam-pos", str(payload.get("cam_pos", "top")),
            "--split-ratio", str(float(payload.get("split_ratio", 0.333))),
            "--blur-sigma", str(int(payload.get("blur_sigma", 24))),
            "--blur-zoom", str(float(payload.get("blur_zoom", 1.0))),
            "--blur-dim", str(float(payload.get("blur_dim", -0.18))),
            "--estilo", estilo_actual,
            "--sub-margin-v", str(int(payload.get("sub_margin_v", 280))),
            "--sub-margin-l", str(margin_l),
            "--sub-margin-r", str(margin_r),
        ]
        if isinstance(ov_estilo, dict) and ov_estilo:
            cmd.extend(["--estilo-json", json.dumps(ov_estilo, ensure_ascii=False)])
        if not payload.get("subtitulos", True):
            cmd.append("--sin-subtitulos")

        transcripcion = payload.get("transcripcion")
        if isinstance(transcripcion, list) and len(transcripcion) > 0:
            TEMP_DIR.mkdir(parents=True, exist_ok=True)
            t_file = TEMP_DIR / "transcripcion_editada.json"
            t_file.write_text(json.dumps(transcripcion, ensure_ascii=False), encoding="utf-8")
            cmd.extend(["--transcripcion-json", str(t_file)])

        multimedia = payload.get("multimedia")
        if isinstance(multimedia, dict) and multimedia:
            TEMP_DIR.mkdir(parents=True, exist_ok=True)
            m_file = TEMP_DIR / "multimedia_editada.json"
            m_file.write_text(json.dumps(multimedia, ensure_ascii=False), encoding="utf-8")
            cmd.extend(["--multimedia-json", str(m_file)])

        if payload.get("solo_multimedia"):
            cmd.append("--solo-multimedia")
        if payload.get("out_resolution"):
            cmd.extend(["--out-resolution", str(payload["out_resolution"])])
        if payload.get("out_fps"):
            cmd.extend(["--out-fps", str(int(payload["out_fps"]))])
        if payload.get("watermark_text"):
            cmd.extend(["--watermark", str(payload["watermark_text"])])

        escribir_log("Comando: " + " ".join(cmd) + "\n")
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="ignore",
            bufsize=1,
        )
        assert proc.stdout is not None
        for linea in proc.stdout:
            escribir_log(linea)
        code = proc.wait()
        if code == 0:
            ESTADO_JOB["ultima_salida"] = str(salida_path)
            escribir_log(f"Completado correctamente: {salida_path}\n")
            project_id = str(payload.get("project_id", ""))
            clip_id = str(payload.get("clip_id", ""))
            if project_id and clip_id:
                proj = load_project(project_id)
                if proj:
                    for c in proj.get("clips") or []:
                        if c.get("id") == clip_id:
                            c["exported_path"] = str(salida_path)
                    save_project(proj)
        else:
            ESTADO_JOB["error"] = f"Error al generar clip (código {code}). Revisa clipsbot_error.log"
            escribir_log(f"Proceso terminó con código {code}.\n", es_error=True)
    except Exception as e:
        tb = traceback.format_exc()
        ESTADO_JOB["error"] = f"Error: {e}"
        escribir_log(f"Excepción en ejecutar_job_clip:\n{tb}\n", es_error=True)
    finally:
        ESTADO_JOB["running"] = False


class ManejadorGUI(SimpleHTTPRequestHandler):
    def end_headers(self) -> None:
        if self.path in ("/", "/index.html") or self.path.startswith("/static/"):
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        super().end_headers()

    def log_message(self, format: str, *args) -> None:
        if args and len(args) >= 2 and str(args[1]).startswith(("4", "5")):
            escribir_log(f"[HTTP {args[1]}] {args[0]}\n", es_error=True)

    def _get_session_token(self) -> str:
        auth = str(self.headers.get("Authorization") or "").strip()
        if auth.lower().startswith("bearer "):
            return auth[7:].strip()
        x_tok = str(self.headers.get("X-Session-Token") or "").strip()
        if x_tok:
            return x_tok
        raw_cookie = self.headers.get("Cookie")
        if raw_cookie:
            c = SimpleCookie()
            try:
                c.load(raw_cookie)
                if "clipsbot_sid" in c:
                    return str(c["clipsbot_sid"].value or "").strip()
            except Exception:
                pass
        return ""

    def _current_user(self) -> dict | None:
        return get_user_by_session(self._get_session_token())

    def _user_id(self, user: dict | None = None) -> str | None:
        u = user if user is not None else self._current_user()
        return str(u["id"]) if u else None

    def _require_admin_in_headless(self, user: dict | None) -> bool:
        if not is_headless_mode():
            return True
        if not user or str(user.get("role") or "user") != "admin":
            self._enviar_json({"ok": False, "error": "Solo un administrador puede cambiar esta configuración global."}, 403)
            return False
        return True

    def _check_media_access(self, target_path: Path, user: dict | None) -> bool:
        if not is_headless_mode():
            # En ejecución local (sin CLIPSBOT_HEADLESS), el usuario puede abrir y previsualizar
            # videos desde cualquier carpeta de su equipo aunque tenga sesión local iniciada.
            return True
        uid = self._user_id(user)
        extras = [SALIDA_DIR, TEMP_DIR, BASE_DIR / "sfx_presets"]
        return is_path_within_user_scope(target_path, uid, extra_allowed_roots=extras)

    def _enviar_json(
        self,
        obj: dict,
        status: int = 200,
        set_cookie_sid: str | None = None,
        clear_cookie: bool = False,
    ) -> None:
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        if set_cookie_sid:
            self.send_header("Set-Cookie", f"clipsbot_sid={set_cookie_sid}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000")
        elif clear_cookie:
            self.send_header("Set-Cookie", "clipsbot_sid=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _servir_video_stream(self, video_path: Path) -> None:
        if not video_path.exists() or not video_path.is_file():
            self.send_error(404, "Video no encontrado")
            return

        file_size = video_path.stat().st_size
        ext = video_path.suffix.lower()
        ctype = MIME_OVERRIDES.get(ext) or mimetypes.guess_type(str(video_path))[0] or "application/octet-stream"

        range_header = self.headers.get("Range")
        start = 0
        end = file_size - 1
        status = 200

        if range_header:
            m = re.match(r"bytes=(\d*)-(\d*)", range_header.strip())
            if m:
                if m.group(1):
                    start = int(m.group(1))
                if m.group(2):
                    end = min(file_size - 1, int(m.group(2)))
                if start >= file_size or start > end:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{file_size}")
                    self.end_headers()
                    return
                status = 206

        length = max(0, end - start + 1)
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
        self.end_headers()

        chunk_size = 256 * 1024
        try:
            with video_path.open("rb") as f:
                f.seek(start)
                remaining = length
                while remaining > 0:
                    data = f.read(min(chunk_size, remaining))
                    if not data:
                        break
                    self.wfile.write(data)
                    remaining -= len(data)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self.path = "/index.html"
            return super().do_GET()

        if parsed.path == "/favicon.ico":
            svg_ico = (
                b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
                b'<rect width="64" height="64" rx="14" fill="#051424"/>'
                b'<path d="M22 18l26 14-26 14z" fill="#4edea3"/></svg>'
            )
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml")
            self.send_header("Cache-Control", "public, max-age=86400")
            self.send_header("Content-Length", str(len(svg_ico)))
            self.end_headers()
            self.wfile.write(svg_ico)
            return

        if parsed.path in ("/terminos", "/terms", "/terminos.html"):
            self.path = "/static/terminos.html"
            return super().do_GET()

        if parsed.path in ("/privacidad", "/privacy", "/privacidad.html"):
            self.path = "/static/privacidad.html"
            return super().do_GET()

        if parsed.path in ("/faq", "/preguntas-frecuentes", "/ayuda", "/faq.html"):
            self.path = "/static/faq.html"
            return super().do_GET()

        if parsed.path == "/preview.png":
            if FRAME_PREVIEW.exists():
                data = FRAME_PREVIEW.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            else:
                self.send_error(404, "Aún no hay fotograma extraído")
            return

        if parsed.path in ("/api/video-stream", "/api/media-file"):
            qs = parse_qs(parsed.query)
            video = qs.get("path", [""])[0].strip('"')
            if not video:
                self.send_error(400, "Falta parámetro path")
                return
            vp = Path(video)
            if not self._check_media_access(vp, self._current_user()):
                self.send_error(403, "Acceso denegado a este archivo")
                return
            self._servir_video_stream(vp)
            return

        if parsed.path == "/api/elegir-archivo":
            if is_headless_mode():
                self._enviar_json({"ok": False, "headless": True, "error": "Usa la carga desde navegador."}, 400)
                return
            qs = parse_qs(parsed.query)
            tipo = qs.get("tipo", ["imagen"])[0]
            try:
                ruta = seleccionar_archivo_dialogo(tipo=tipo)
                if not ruta:
                    self._enviar_json({"ok": False, "cancelado": True})
                    return
                p = Path(ruta)
                self._enviar_json({"ok": True, "ruta": str(p), "nombre": p.name})
            except Exception as e:
                escribir_log(f"[/api/elegir-archivo] {traceback.format_exc()}\n", es_error=True)
                self._enviar_json({"ok": False, "error": str(e)}, 500)
            return

        if parsed.path.startswith("/api/jobs/"):
            jid = parsed.path.rsplit("/", 1)[-1].strip()
            user = self._current_user()
            uid = self._user_id(user)
            try:
                job = get_job(jid, user_id=uid)
            except PermissionError as pe:
                self._enviar_json({"ok": False, "error": str(pe)}, 403)
                return
            if not job:
                self._enviar_json({"ok": False, "error": "Trabajo no encontrado"}, 404)
                return
            resp = {"ok": True, "job": job}
            if not job["running"] and job.get("project_id"):
                try:
                    proj = load_project(job["project_id"], owner_user_id=uid)
                    if proj:
                        resp["project"] = proj
                        if proj.get("recap"):
                            resp["recap"] = proj["recap"]
                except PermissionError:
                    pass
            self._enviar_json(resp)
            return

        if parsed.path == "/api/jobs":
            uid = self._user_id()
            self._enviar_json({"ok": True, "jobs": list_user_jobs(uid)})
            return

        if parsed.path == "/api/estado":
            uid = self._user_id()
            perfiles, estilo_defecto, estilos_custom = cargar_config_perfiles()
            j_clip = latest_user_job_by_type("render_clip", uid)
            j_ana = latest_user_job_by_type("analyze", uid)
            job_view = {
                "running": bool(j_clip["running"]) if j_clip else ESTADO_JOB["running"],
                "log": ESTADO_JOB["log"],
                "ultima_salida": str((j_clip or {}).get("result", {}).get("ultima_salida") or ESTADO_JOB["ultima_salida"]),
                "error": str((j_clip or {}).get("error") or ESTADO_JOB["error"]),
                "clip_id": str((j_clip or {}).get("payload", {}).get("clip_id") or ESTADO_JOB["clip_id"]),
                "job_id": str((j_clip or {}).get("id") or ""),
            }
            ana_view = {
                "running": bool(j_ana["running"]) if j_ana else ESTADO_ANALISIS["running"],
                "progress": int((j_ana or {}).get("progress", ESTADO_ANALISIS["progress"])),
                "message": str((j_ana or {}).get("message") or ESTADO_ANALISIS["message"]),
                "error": str((j_ana or {}).get("error") or ESTADO_ANALISIS["error"]),
                "project_id": str((j_ana or {}).get("project_id") or ESTADO_ANALISIS["project_id"]),
                "job_id": str((j_ana or {}).get("id") or ""),
            }
            self._enviar_json({
                **job_view,
                "analisis": ana_view,
                "perfiles": perfiles,
                "estilo_defecto": estilo_defecto,
                "estilos_custom": estilos_custom,
                "config": load_app_config(),
                "game_profiles": load_game_profiles(),
            })
            return

        if parsed.path == "/api/game-profiles":
            self._enviar_json({"ok": True, "game_profiles": load_game_profiles()})
            return

        if parsed.path == "/api/analisis-estado":
            uid = self._user_id()
            j_ana = latest_user_job_by_type("analyze", uid)
            if j_ana:
                resp = {
                    "running": bool(j_ana["running"]),
                    "progress": int(j_ana["progress"]),
                    "message": str(j_ana["message"]),
                    "error": str(j_ana["error"]),
                    "project_id": str(j_ana["project_id"]),
                    "job_id": str(j_ana["id"]),
                }
                if not j_ana["running"] and j_ana["project_id"] and int(j_ana["progress"]) == 100:
                    try:
                        proj = load_project(j_ana["project_id"], owner_user_id=uid)
                        if proj:
                            resp["project"] = proj
                    except PermissionError:
                        pass
                self._enviar_json(resp)
                return
            resp = dict(ESTADO_ANALISIS)
            if not ESTADO_ANALISIS["running"] and ESTADO_ANALISIS["project_id"] and ESTADO_ANALISIS["progress"] == 100:
                proj = load_project(ESTADO_ANALISIS["project_id"], owner_user_id=uid)
                if proj:
                    resp["project"] = proj
            self._enviar_json(resp)
            return

        if parsed.path == "/api/resumen/estado":
            uid = self._user_id()
            j_rec = latest_user_job_by_type("recap_export", uid)
            if j_rec:
                self._enviar_json({
                    "running": bool(j_rec["running"]),
                    "progress": int(j_rec["progress"]),
                    "message": str(j_rec["message"]),
                    "error": str(j_rec["error"]),
                    "ultima_salida": str((j_rec.get("result") or {}).get("ultima_salida") or ""),
                    "project_id": str(j_rec["project_id"]),
                    "job_id": str(j_rec["id"]),
                })
                return
            self._enviar_json(dict(ESTADO_RESUMEN))
            return

        if parsed.path == "/api/resumen/plan-estado":
            uid = self._user_id()
            j_rp = latest_user_job_by_type("recap_plan", uid)
            if j_rp:
                resp = {
                    "running": bool(j_rp["running"]),
                    "progress": int(j_rp["progress"]),
                    "message": str(j_rp["message"]),
                    "error": str(j_rp["error"]),
                    "project_id": str(j_rp["project_id"]),
                    "job_id": str(j_rp["id"]),
                }
                if not j_rp["running"] and j_rp["project_id"] and int(j_rp["progress"]) == 100:
                    try:
                        proj = load_project(j_rp["project_id"], owner_user_id=uid)
                        if proj:
                            resp["project"] = proj
                            resp["recap"] = proj.get("recap")
                    except PermissionError:
                        pass
                self._enviar_json(resp)
                return
            resp = dict(ESTADO_RESUMEN_PLAN)
            if not ESTADO_RESUMEN_PLAN["running"] and ESTADO_RESUMEN_PLAN["project_id"] and ESTADO_RESUMEN_PLAN["progress"] == 100:
                proj = load_project(ESTADO_RESUMEN_PLAN["project_id"], owner_user_id=uid)
                if proj:
                    resp["project"] = proj
                    resp["recap"] = proj.get("recap")
            self._enviar_json(resp)
            return

        if parsed.path == "/api/proyectos":
            uid = self._user_id()
            cfg = load_app_config()
            self._enviar_json({
                "ok": True,
                "retention_days": cfg.get("retention_days", 45),
                "proyectos": list_projects(owner_user_id=uid),
            })
            return

        if parsed.path == "/api/config":
            cfg = load_app_config()
            if is_headless_mode() and not (self._current_user() or {}).get("role") == "admin":
                cfg = {**cfg, "api_key": "***" if cfg.get("api_key") else ""}
            self._enviar_json({"ok": True, "config": cfg})
            return

        if parsed.path == "/api/auth/me":
            user = self._current_user()
            oauth_cfg = load_oauth_clients()
            self._enviar_json({
                "ok": True,
                "authenticated": bool(user),
                "user": user,
                "plans": PLANS,
                "social_providers": SOCIAL_PROVIDERS,
                "headless": is_headless_mode(),
                "billing_enforced": is_billing_enforced(),
                "upload_chunk_size": 8 * 1024 * 1024,
                "oauth_configured": {
                    "google": bool(oauth_cfg.get("google_client_id")),
                    "twitch": bool(oauth_cfg.get("twitch_client_id")),
                    "microsoft": bool(oauth_cfg.get("microsoft_client_id")),
                    "tiktok": bool(oauth_cfg.get("tiktok_client_key")),
                    "meta": bool(oauth_cfg.get("meta_app_id")),
                },
            })
            return

        if parsed.path == "/api/plans":
            self._enviar_json({"ok": True, "plans": PLANS, "social_providers": SOCIAL_PROVIDERS})
            return

        if parsed.path == "/api/feedback":
            user = self._current_user()
            reports = list_user_feedback_reports(str(user["id"])) if user else []
            self._enviar_json({"ok": True, "reports": reports})
            return

        if parsed.path == "/api/oauth/clients":
            cfg = load_oauth_clients()
            masked = {
                k: ("***" if ("secret" in k and v) else v)
                for k, v in cfg.items()
            }
            self._enviar_json({"ok": True, "clients": masked})
            return

        if parsed.path == "/api/oauth/start":
            qs = parse_qs(parsed.query)
            prov = qs.get("provider", ["google"])[0]
            purpose = qs.get("purpose", ["login"])[0]
            self._enviar_json({"ok": True, **build_oauth_start_url(prov, purpose=purpose)})
            return

        if parsed.path == "/api/oauth/google-picker-session":
            user = self._current_user()
            if not user:
                self._enviar_json({"ok": False, "error": "Inicia sesión primero"}, 401)
                return
            self._enviar_json(get_google_picker_session(user))
            return

        if parsed.path == "/api/tiktok/creator-info":
            user = self._current_user()
            if not user:
                self._enviar_json({"ok": False, "error": "Inicia sesión primero"}, 401)
                return
            try:
                self._enviar_json(get_tiktok_creator_info(user))
            except Exception as exc:
                self._enviar_json({"ok": False, "error": str(exc)}, 400)
            return

        if parsed.path.startswith("/api/media-public/"):
            tok = parsed.path.rsplit("/", 1)[-1]
            p_media = resolve_temp_public_media(tok)
            if not p_media or not p_media.is_file():
                self.send_error(404, "Media temporal expirada o no encontrada")
                return
            self._servir_video_stream(p_media)
            return

        if parsed.path.startswith("/api/oauth/callback/"):
            prov = parsed.path.rsplit("/", 1)[-1]
            qs = parse_qs(parsed.query)
            code = qs.get("code", [""])[0]
            st_raw = qs.get("state", ["link:"])[0]
            purpose = st_raw.split(":", 1)[0] if ":" in st_raw else "link"
            user = self._current_user()
            set_sid = None
            msg_html = f"Autorización OAuth recibida ({prov})"
            if code:
                try:
                    ex = exchange_oauth_code_and_link(prov, code, user["id"] if user else "", purpose=purpose)
                    if ex.get("token"):
                        set_sid = ex["token"]
                    msg_html = f"Cuenta {prov} (@{ex.get('handle', '')}) conectada vía OAuth Real."
                except Exception as exc:
                    msg_html = f"Error completando OAuth ({prov}): {exc}"

            html_cb = (
                "<!doctype html><html><body style='background:#051424;color:#d4e4fa;font-family:sans-serif;padding:28px'>"
                f"<h3>{msg_html}</h3>"
                "<p>Ya puedes cerrar esta ventana y volver a ClipsBot Studio.</p>"
                "<script>try{if(window.opener){window.opener.postMessage({type:'clipsbot_oauth_done',provider:'"
                + prov + "',ok:" + ("false" if msg_html.startswith("Error") else "true") + "},'*');}setTimeout(()=>window.close(),1300);}catch(e){}</script>"
                "</body></html>"
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            if set_sid:
                self.send_header("Set-Cookie", f"clipsbot_sid={set_sid}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000")
            self.send_header("Content-Length", str(len(html_cb)))
            self.end_headers()
            self.wfile.write(html_cb)
            return

        if parsed.path == "/api/twitch/vods":
            qs = parse_qs(parsed.query)
            user = self._current_user()
            login = qs.get("login", [""])[0].strip()
            vtype = qs.get("type", ["videos"])[0].strip()
            tw_tok = ""
            if user:
                if not login:
                    login = str(user.get("twitch_login") or "")
                if not login:
                    tw_acc = next((a for a in (user.get("linked_accounts") or []) if a.get("provider") in ("twitch", "twitch_vod")), None)
                    if tw_acc:
                        login = str(tw_acc.get("account_handle") or "")
            if not login:
                self._enviar_json({"ok": False, "error": "Vincula o escribe un canal de Twitch para ver sus VODs publicados."}, 400)
                return
            self._enviar_json(fetch_twitch_published_vods(login, user_access_token=tw_tok, video_type=vtype))
            return

        if parsed.path == "/api/share/history":
            user = self._current_user()
            hist = list_publish_history(user["id"]) if user else []
            self._enviar_json({"ok": True, "history": hist})
            return

        if parsed.path == "/api/descargar-export":
            qs = parse_qs(parsed.query)
            f_path = Path(qs.get("path", [""])[0].strip('"'))
            if not self._check_media_access(f_path, self._current_user()):
                self.send_error(403, "Acceso denegado")
                return
            if not f_path.is_file():
                self.send_error(404, "Archivo exportado no encontrado")
                return
            data_b = f_path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Disposition", f'attachment; filename="{f_path.name}"')
            self.send_header("Content-Length", str(len(data_b)))
            self.end_headers()
            self.wfile.write(data_b)
            return

        if parsed.path == "/api/elegir-video":
            if is_headless_mode():
                self._enviar_json({"ok": False, "headless": True, "error": "Modo servidor activo: sube el video desde tu navegador."}, 400)
                return
            try:
                user = self._current_user()
                uid = self._user_id(user)
                ruta = seleccionar_archivo_dialogo()
                if not ruta:
                    self._enviar_json({"ok": False, "cancelado": True})
                    return
                p = Path(ruta)
                project = load_or_init_project(p, owner_user_id=uid)
                meta = project["video_meta"]
                self._enviar_json({
                    "ok": True,
                    "ruta": str(p),
                    "nombre": p.name,
                    "width": meta["width"],
                    "height": meta["height"],
                    "project": project,
                })
            except Exception as e:
                escribir_log(f"[/api/elegir-video] {traceback.format_exc()}\n", es_error=True)
                self._enviar_json({"ok": False, "error": str(e)}, 500)
            return

        if parsed.path == "/api/frame":
            qs = parse_qs(parsed.query)
            video = qs.get("video", [""])[0].strip('"')
            tiempo = qs.get("tiempo", ["00:05:00"])[0]
            vp = Path(video) if video else Path("")
            user = self._current_user()
            uid = self._user_id(user)
            if not video or not vp.exists():
                self._enviar_json({"ok": False, "error": "Archivo de video no encontrado"}, 400)
                return
            if not self._check_media_access(vp, user):
                self._enviar_json({"ok": False, "error": "Acceso denegado"}, 403)
                return
            try:
                out_png = safe_user_storage_dir(uid, "temp") / "preview_frame.png" if uid else FRAME_PREVIEW
                extraer_frame(vp, tiempo, out_png)
                if uid:
                    import base64
                    b64 = out_png.read_bytes()
                    self._enviar_json({"ok": True, "url": f"data:image/png;base64,{base64.b64encode(b64).decode('ascii')}"})
                else:
                    self._enviar_json({"ok": True, "url": "/preview.png"})
            except Exception as e:
                escribir_log(f"[/api/frame] {traceback.format_exc()}\n", es_error=True)
                self._enviar_json({"ok": False, "error": str(e)}, 500)
            return

        return super().do_GET()

    def do_PUT(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/upload/chunk":
            user = self._current_user()
            if is_headless_mode() and not user:
                self._enviar_json({"ok": False, "error": "Inicia sesión para subir videos."}, 401)
                return
            qs = parse_qs(parsed.query)
            up_id = str(qs.get("upload_id", [""])[0]).strip()
            idx = int(qs.get("index", ["0"])[0] or 0)
            length = int(self.headers.get("Content-Length", 0))
            if not up_id or length <= 0 or length > 32 * 1024 * 1024:
                self._enviar_json({"ok": False, "error": "Chunk inválido o demasiado grande"}, 400)
                return
            raw_bytes = self.rfile.read(length)
            try:
                res = write_upload_chunk(up_id, idx, raw_bytes, user_id=self._user_id(user))
                self._enviar_json({"ok": True, **res})
            except PermissionError as pe:
                self._enviar_json({"ok": False, "error": str(pe)}, 403)
            except Exception as e:
                self._enviar_json({"ok": False, "error": str(e)}, 400)
            return
        self._enviar_json({"ok": False, "error": "Método no permitido"}, 405)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(length) if length else b"{}"

        if parsed.path == "/api/billing/webhook":
            try:
                sig = str(self.headers.get("Stripe-Signature") or "")
                res = handle_stripe_webhook(raw_body, sig)
                self._enviar_json(res)
            except Exception as e:
                self._enviar_json({"ok": False, "error": str(e)}, 400)
            return

        body = raw_body.decode("utf-8", errors="replace") if raw_body else "{}"
        try:
            data = json.loads(body or "{}")
        except Exception as e:
            self._enviar_json({"ok": False, "error": f"JSON inválido: {e}"}, 400)
            return

        user = self._current_user()
        uid = self._user_id(user)

        if parsed.path == "/api/upload/init":
            if is_headless_mode() and not user:
                self._enviar_json({"ok": False, "error": "Inicia sesión para subir videos."}, 401)
                return
            try:
                res = init_chunked_upload(
                    user_id=uid,
                    filename=str(data.get("filename") or "video.mp4"),
                    total_size=int(data.get("total_size") or 0),
                    plan_id=str((user or {}).get("plan_id") or "pro"),
                )
                self._enviar_json({"ok": True, **res})
            except Exception as e:
                self._enviar_json({"ok": False, "error": str(e)}, 400)
            return

        if parsed.path == "/api/upload/complete":
            if is_headless_mode() and not user:
                self._enviar_json({"ok": False, "error": "Inicia sesión para completar la subida."}, 401)
                return
            try:
                up_id = str(data.get("upload_id") or "").strip()
                out_mp4 = complete_chunked_upload(up_id, user_id=uid)
                project = load_or_init_project(out_mp4, owner_user_id=uid)
                project["source_origin"] = "upload"
                if data.get("is_short_clip"):
                    project["is_short_clip"] = True
                save_project(project)
                self._enviar_json({"ok": True, "ruta": str(out_mp4), "project": project})
            except PermissionError as pe:
                self._enviar_json({"ok": False, "error": str(pe)}, 403)
            except Exception as e:
                self._enviar_json({"ok": False, "error": str(e)}, 400)
            return

        if parsed.path == "/api/abrir-video":
            if is_headless_mode():
                self._enviar_json({"ok": False, "error": "Las rutas locales del servidor están deshabilitadas en modo SaaS web. Sube tu video."}, 403)
                return
            ruta = str(data.get("ruta", "")).strip().strip('"')
            if not ruta or not Path(ruta).exists():
                self._enviar_json({"ok": False, "error": "Archivo de video no encontrado"}, 400)
                return
            project = load_or_init_project(Path(ruta), owner_user_id=uid)
            self._enviar_json({"ok": True, "project": project})
            return

        if parsed.path == "/api/proyecto/cargar":
            pid = str(data.get("id", "")).strip()
            try:
                proj = load_project(pid, owner_user_id=uid)
            except PermissionError as pe:
                self._enviar_json({"ok": False, "error": str(pe)}, 403)
                return
            if not proj:
                self._enviar_json({"ok": False, "error": "Proyecto no encontrado o expirado"}, 404)
                return
            if proj.get("video_path") and Path(proj["video_path"]).exists():
                proj = load_or_init_project(Path(proj["video_path"]), owner_user_id=uid)
            self._enviar_json({"ok": True, "project": proj})
            return

        if parsed.path == "/api/proyecto/guardar":
            proj = data.get("project")
            if not isinstance(proj, dict) or not proj.get("id"):
                self._enviar_json({"ok": False, "error": "Proyecto inválido"}, 400)
                return
            try:
                existing = load_project(str(proj["id"]), owner_user_id=uid)
            except PermissionError as pe:
                self._enviar_json({"ok": False, "error": str(pe)}, 403)
                return
            if existing and uid:
                proj["owner_user_id"] = existing.get("owner_user_id") or uid
            elif uid:
                proj.setdefault("owner_user_id", uid)
            saved = save_project(proj)
            self._enviar_json({"ok": True, "project": saved})
            return

        if parsed.path == "/api/proyecto/eliminar":
            pid = str(data.get("id", "")).strip()
            try:
                ok = delete_project(pid, owner_user_id=uid)
            except PermissionError as pe:
                self._enviar_json({"ok": False, "error": str(pe)}, 403)
                return
            self._enviar_json({"ok": ok, "proyectos": list_projects(owner_user_id=uid)})
            return

        if parsed.path == "/api/proyectos/limpiar":
            removed = prune_expired_projects()
            self._enviar_json({"ok": True, "removed": removed, "proyectos": list_projects(owner_user_id=uid)})
            return

        if parsed.path == "/api/config":
            if not self._require_admin_in_headless(user):
                return
            cfg = save_app_config(data)
            self._enviar_json({"ok": True, "config": cfg})
            return

        if parsed.path == "/api/llm/test":
            if not self._require_admin_in_headless(user):
                return
            cfg = load_app_config()
            if isinstance(data, dict) and data:
                cfg.update(data)
            res = test_llm_connection(cfg)
            self._enviar_json(res)
            return

        if parsed.path == "/api/analizar":
            video = str(data.get("video", "")).strip('"')
            vp = Path(video) if video else Path("")
            if not video or not vp.exists():
                self._enviar_json({"ok": False, "error": "Archivo de video no encontrado"}, 400)
                return
            if not self._check_media_access(vp, user):
                self._enviar_json({"ok": False, "error": "Acceso denegado al archivo"}, 403)
                return
            if user:
                try:
                    v_dur = float(probe_video_metadata(vp).get("duration") or 60.0)
                    check_and_consume_minutes(user["id"], v_dur, dry_run=False)
                except PermissionError as pe:
                    self._enviar_json({"ok": False, "error": str(pe), "upgrade_required": True}, 403)
                    return
            try:
                job = create_job(
                    "analyze",
                    user_id=uid,
                    project_id=str(data.get("project_id") or ""),
                    payload=data,
                    initial_message="Análisis de momentos virales en cola...",
                    plan_id=str((user or {}).get("plan_id") or "pro"),
                )
            except PermissionError as pe:
                self._enviar_json({"ok": False, "error": str(pe), "upgrade_required": True}, 429)
                return
            _dispatch_job_if_inline(job)
            self._enviar_json({"ok": True, "job_id": job["id"]}, 202)
            return

        if parsed.path == "/api/perfil":
            nombre = str(data.get("nombre", "")).strip()
            if not nombre:
                self._enviar_json({"ok": False, "error": "Falta nombre de perfil"}, 400)
                return
            perfiles, estilo_defecto, estilos_custom = cargar_config_perfiles()
            perfiles[nombre] = {
                "modo": data.get("modo", "split"),
                "cam_pos": data.get("cam_pos", "top"),
                "split_ratio": float(data.get("split_ratio", 0.333)),
                "blur_sigma": int(data.get("blur_sigma", 24)),
                "blur_zoom": float(data.get("blur_zoom", 1.0)),
                "blur_dim": float(data.get("blur_dim", -0.18)),
                "cam_crop": data.get("cam_crop", "600:410:12:632"),
                "game_crop": data.get("game_crop", "1920:1080:0:0"),
                "estilo": data.get("estilo", estilo_defecto),
                "sub_margin_v": int(data.get("sub_margin_v", 280)),
                "sub_margin_l": int(data.get("sub_margin_l", data.get("sub_margin_lr", 60))),
                "sub_margin_r": int(data.get("sub_margin_r", data.get("sub_margin_lr", 60))),
            }
            guardar_config_perfiles(perfiles, estilo_defecto, estilos_custom)
            self._enviar_json({
                "ok": True,
                "perfiles": perfiles,
                "estilo_defecto": estilo_defecto,
                "estilos_custom": estilos_custom,
            })
            return

        if parsed.path == "/api/estilo-defecto":
            nuevo_estilo = str(data.get("estilo_defecto", "")).strip()
            if not nuevo_estilo:
                self._enviar_json({"ok": False, "error": "Falta estilo_defecto"}, 400)
                return
            perfiles, _, estilos_custom = cargar_config_perfiles()
            guardar_config_perfiles(perfiles, nuevo_estilo, estilos_custom)
            self._enviar_json({
                "ok": True,
                "perfiles": perfiles,
                "estilo_defecto": nuevo_estilo,
                "estilos_custom": estilos_custom,
            })
            return

        if parsed.path == "/api/estilo-propiedades":
            estilo_id = str(data.get("estilo_id", "")).strip()
            props = data.get("propiedades")
            if not estilo_id or not isinstance(props, dict):
                self._enviar_json({"ok": False, "error": "Datos inválidos para propiedades de estilo"}, 400)
                return
            perfiles, estilo_defecto, estilos_custom = cargar_config_perfiles()
            if data.get("reset"):
                estilos_custom.pop(estilo_id, None)
            else:
                estilos_custom[estilo_id] = {
                    "fuente": str(props.get("fuente", "Arial Black")),
                    "color": str(props.get("color", "#facc15")),
                    "color_activo": str(props.get("color_activo", "#22d3ee")),
                    "tamano": int(props.get("tamano", 64)),
                    "contorno": int(props.get("contorno", 4)),
                    "sombra": int(props.get("sombra", 2)),
                    "fondo_color": str(props.get("fondo_color", "#0f172a")),
                    "fondo_opacidad": int(props.get("fondo_opacidad", 0)),
                    "mayusculas": bool(props.get("mayusculas", False)),
                    "negrita": bool(props.get("negrita", True)),
                    "max_palabras_linea": int(props.get("max_palabras_linea", 4)),
                }
            guardar_config_perfiles(perfiles, estilo_defecto, estilos_custom)
            self._enviar_json({
                "ok": True,
                "perfiles": perfiles,
                "estilo_defecto": estilo_defecto,
                "estilos_custom": estilos_custom,
            })
            return

        if parsed.path == "/api/generar":
            video = str(data.get("video", "")).strip('"')
            vp = Path(video) if video else Path("")
            if not video or not vp.exists():
                self._enviar_json({"ok": False, "error": "Archivo de video no encontrado"}, 400)
                return
            if not self._check_media_access(vp, user):
                self._enviar_json({"ok": False, "error": "Acceso denegado al archivo"}, 403)
                return
            try:
                gates = validate_render_feature_gates(user, data)
            except PermissionError as pe:
                self._enviar_json({"ok": False, "error": str(pe), "upgrade_required": True}, 403)
                return
            job_payload = {
                **data,
                "out_resolution": gates["resolution"],
                "out_fps": gates["fps"],
                "watermark_text": gates["watermark_text"],
            }
            try:
                job = create_job(
                    "render_clip",
                    user_id=uid,
                    project_id=str(data.get("project_id") or ""),
                    payload=job_payload,
                    initial_message="Renderizado de clip en cola...",
                    plan_id=str((user or {}).get("plan_id") or "pro"),
                )
            except PermissionError as pe:
                self._enviar_json({"ok": False, "error": str(pe), "upgrade_required": True}, 429)
                return
            _dispatch_job_if_inline(job)
            self._enviar_json({"ok": True, "job_id": job["id"], "render_settings": gates}, 202)
            return

        if parsed.path == "/api/game-profiles":
            try:
                updated = save_game_profile(data)
                self._enviar_json({"ok": True, "game_profiles": updated})
            except Exception as e:
                self._enviar_json({"ok": False, "error": str(e)}, 400)
            return

        if parsed.path == "/api/resumen/generar-plan":
            pid = str(data.get("project_id", "")).strip()
            try:
                proj = load_project(pid, owner_user_id=uid)
            except PermissionError as pe:
                self._enviar_json({"ok": False, "error": str(pe)}, 403)
                return
            if not proj:
                self._enviar_json({"ok": False, "error": "Proyecto no encontrado"}, 404)
                return
            plan = build_youtube_recap_plan(
                proj,
                target_total_sec=int(data.get("target_duration", 600)),
                silence_threshold=float(data.get("silence_threshold", 1.5)),
                include_hook=bool(data.get("include_hook", True)),
                default_transition=str(data.get("default_transition", "fade")),
                user_context=str(data.get("user_context", "")),
                llm_config=load_app_config(),
                game_profile_id=str(data.get("game_profile_id", "auto")),
                clip_reuse_mode=str(data.get("clip_reuse_mode", "auto")),
            )
            proj["recap"] = plan
            if plan.get("story_context"):
                proj["story_context"] = plan["story_context"]
            saved = save_project(proj)
            self._enviar_json({"ok": True, "recap": plan, "project": saved})
            return

        if parsed.path == "/api/clip/auto-editar":
            pid = str(data.get("project_id", "")).strip()
            cid = str(data.get("clip_id", "")).strip()
            opts = data.get("options") if isinstance(data.get("options"), dict) else {}
            try:
                proj = load_project(pid, owner_user_id=uid) if pid else None
            except PermissionError as pe:
                self._enviar_json({"ok": False, "error": str(pe)}, 403)
                return
            clip_target = next((c for c in ((proj or {}).get("clips") or []) if c.get("id") == cid), None)
            if not clip_target:
                inline_clip = data.get("clip") if isinstance(data.get("clip"), dict) else None
                if not inline_clip:
                    self._enviar_json({"ok": False, "error": "Clip no encontrado"}, 404)
                    return
                clip_target = inline_clip

            c_start = float(clip_target.get("start", 0.0))
            c_end = float(clip_target.get("end", c_start + 30.0))
            clip_dur = max(1.0, c_end - c_start)
            transcript = list((proj or {}).get("transcript") or [])
            clip_segs = [
                s for s in transcript
                if float(s.get("end", 0.0)) >= c_start and float(s.get("start", 0.0)) <= c_end
                and str(s.get("text") or "").strip()
            ]

            video_src = Path(str((proj or {}).get("video_path") or data.get("video_path") or "").strip('"'))
            audio_energy_rel: list[float] | None = None
            if video_src.is_file():
                try:
                    TEMP_DIR.mkdir(parents=True, exist_ok=True)
                    wav_slice = TEMP_DIR / f"viro_voice_{pid or 'inline'}.wav"
                    subprocess.run(
                        [
                            "ffmpeg", "-y",
                            "-ss", f"{c_start:.3f}",
                            "-t", f"{clip_dur:.3f}",
                            "-i", str(video_src),
                            "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le",
                            str(wav_slice),
                        ],
                        capture_output=True, check=True, timeout=60,
                    )
                    norm_e, _ = _compute_audio_energy(wav_slice, bin_sec=1.0)
                    audio_energy_rel = [float(x) for x in norm_e]
                    if not clip_segs:
                        idioma_eff = str(opts.get("idioma") or data.get("idioma") or "es")
                        segs_rel_raw, _ = _transcribe_full_video(
                            wav_slice, duration=clip_dur, idioma=idioma_eff, whisper_size="small"
                        )
                        new_segs: list[dict] = []
                        for s in segs_rel_raw:
                            words_shifted = [
                                {
                                    "word": w.get("word", ""),
                                    "start": round(float(w.get("start", 0.0)) + c_start, 3),
                                    "end": round(float(w.get("end", 0.0)) + c_start, 3),
                                }
                                for w in (s.get("words") or [])
                            ]
                            new_segs.append({
                                "id": len(transcript) + len(new_segs),
                                "start": round(float(s.get("start", 0.0)) + c_start, 3),
                                "end": round(float(s.get("end", 0.0)) + c_start, 3),
                                "text": str(s.get("text") or "").strip(),
                                "words": words_shifted,
                            })
                        if new_segs:
                            transcript.extend(new_segs)
                            clip_segs = new_segs
                            if proj is not None:
                                proj["transcript"] = transcript
                    if clip_segs:
                        diarizar_segmentos_por_voz(wav_slice, clip_segs, offset_seg=c_start, max_speakers=4)
                        if proj is not None:
                            proj["transcript"] = transcript
                except Exception as exc:
                    escribir_log(f"[auto-editar] Aviso extrayendo voz/audio: {exc}\n")

            spoken_blob = " ".join([
                str(opts.get("user_goal") or ""),
                str(clip_target.get("title") or ""),
                " ".join(str(s.get("text") or "") for s in clip_segs),
            ])
            pref_prof = str(opts.get("profile_id") or "auto")
            story_ctx = detect_game_profile(spoken_blob, preferred_profile_id=pref_prof)
            if story_ctx.get("profile_id") == "generic" and (proj or {}).get("story_context") and pref_prof == "auto":
                story_ctx = dict((proj or {}).get("story_context") or story_ctx)
            if proj is not None:
                proj["story_context"] = story_ctx

            mm_plan = build_viro_auto_edit_plan(
                clip_target,
                transcript,
                story_context=story_ctx,
                options=opts,
                audio_energy=audio_energy_rel,
            )
            clip_target["multimedia"] = mm_plan
            if opts.get("apply_storytelling", True) and isinstance(clip_target.get("settings"), dict):
                clip_target["settings"]["estilo"] = "storytelling"
                clip_target["settings"]["subtitulos"] = True
            saved = save_project(proj) if proj else None
            self._enviar_json({
                "ok": True,
                "multimedia": mm_plan,
                "estilo": "storytelling" if opts.get("apply_storytelling", True) else None,
                "subtitulos": True if opts.get("apply_storytelling", True) else None,
                "transcript": transcript,
                "story_context": story_ctx,
                "storyboard": mm_plan.get("storyboard") or [],
                "project": saved,
            })
            return

        if parsed.path == "/api/clip/detectar-voces":
            pid = str(data.get("project_id", "")).strip()
            proj = load_project(pid) if pid else None
            video_src = Path(str((proj or {}).get("video_path") or data.get("video_path") or "").strip('"'))
            if not video_src.is_file():
                self._enviar_json({"ok": False, "error": "Video no encontrado para analizar voces"}, 400)
                return
            c_start = max(0.0, float(data.get("start", 0.0)))
            c_end = max(c_start + 1.0, float(data.get("end", c_start + 30.0)))
            c_dur = c_end - c_start
            pista = max(0, int(data.get("pista", 0) or 0))
            idioma_eff = str(data.get("idioma") or "es")
            transcript = list((proj or {}).get("transcript") or data.get("transcript") or [])
            clip_segs = [
                s for s in transcript
                if float(s.get("end", 0.0)) >= c_start and float(s.get("start", 0.0)) <= c_end
                and str(s.get("text") or "").strip()
            ]
            try:
                TEMP_DIR.mkdir(parents=True, exist_ok=True)
                wav_v = TEMP_DIR / f"voices_{pid or 'inline'}.wav"
                cmd_v = [
                    "ffmpeg", "-y", "-ss", f"{c_start:.3f}", "-t", f"{c_dur:.3f}",
                    "-i", str(video_src), "-vn", "-map", f"0:a:{pista}", "-ac", "1", "-ar", "16000",
                    "-c:a", "pcm_s16le", str(wav_v),
                ]
                try:
                    subprocess.run(cmd_v, capture_output=True, check=True, timeout=60)
                except subprocess.CalledProcessError:
                    cmd_v[cmd_v.index(f"0:a:{pista}")] = "0:a:0?"
                    subprocess.run(cmd_v, capture_output=True, check=True, timeout=60)

                if not clip_segs:
                    segs_raw, _ = _transcribe_full_video(wav_v, duration=c_dur, idioma=idioma_eff, whisper_size="small")
                    for s in segs_raw:
                        clip_segs.append({
                            "id": len(transcript),
                            "start": round(float(s.get("start", 0.0)) + c_start, 3),
                            "end": round(float(s.get("end", 0.0)) + c_start, 3),
                            "text": str(s.get("text") or "").strip(),
                            "words": [
                                {"word": w.get("word", ""), "start": round(float(w.get("start", 0.0)) + c_start, 3), "end": round(float(w.get("end", 0.0)) + c_start, 3)}
                                for w in (s.get("words") or [])
                            ],
                        })
                        transcript.append(clip_segs[-1])
                num_sp = diarizar_segmentos_por_voz(wav_v, clip_segs, offset_seg=c_start, max_speakers=4)
                if wav_v.exists():
                    wav_v.unlink(missing_ok=True)
                if proj is not None:
                    proj["transcript"] = transcript
                    save_project(proj)
                self._enviar_json({"ok": True, "num_speakers": num_sp, "transcript": transcript})
            except Exception as e:
                self._enviar_json({"ok": False, "error": str(e)}, 500)
            return

        if parsed.path == "/api/resumen/generar-plan-async":
            pid = str(data.get("project_id", "")).strip()
            try:
                p_chk = load_project(pid, owner_user_id=uid)
            except PermissionError as pe:
                self._enviar_json({"ok": False, "error": str(pe)}, 403)
                return
            if not p_chk:
                self._enviar_json({"ok": False, "error": "Proyecto no encontrado"}, 404)
                return
            if user:
                try:
                    v_dur = float((p_chk.get("video_meta") or {}).get("duration") or 60.0)
                    check_and_consume_minutes(user["id"], v_dur, dry_run=False)
                except PermissionError as pe:
                    self._enviar_json({"ok": False, "error": str(pe), "upgrade_required": True}, 403)
                    return
            try:
                job = create_job(
                    "recap_plan",
                    user_id=uid,
                    project_id=pid,
                    payload=data,
                    initial_message="Preparando análisis narrativo 16:9...",
                    plan_id=str((user or {}).get("plan_id") or "pro"),
                )
            except PermissionError as pe:
                self._enviar_json({"ok": False, "error": str(pe), "upgrade_required": True}, 429)
                return
            _dispatch_job_if_inline(job)
            self._enviar_json({"ok": True, "job_id": job["id"]}, 202)
            return

        if parsed.path == "/api/resumen/recalcular-silencios":
            pid = str(data.get("project_id", "")).strip()
            try:
                proj = load_project(pid, owner_user_id=uid)
            except PermissionError as pe:
                self._enviar_json({"ok": False, "error": str(pe)}, 403)
                return
            transcript = (proj or {}).get("transcript") or []
            tl = ((proj or {}).get("analysis_info") or {}).get("activity_timeline") or {}
            s_t = float(data.get("start", 0.0))
            e_t = float(data.get("end", 30.0))
            thr = float(data.get("silence_threshold", 1.5))
            kept, net_dur, cuts = trim_internal_silences(
                s_t, e_t, transcript, tl.get("audio") or [], tl.get("visual") or [], silence_threshold=thr
            )
            self._enviar_json({"ok": True, "kept_ranges": kept, "net_duration": net_dur, "silence_cuts": cuts})
            return

        if parsed.path == "/api/resumen/exportar":
            video = str(data.get("video", "")).strip('"')
            vp = Path(video) if video else Path("")
            if not video or not vp.exists():
                self._enviar_json({"ok": False, "error": "Archivo de video no encontrado"}, 400)
                return
            if not self._check_media_access(vp, user):
                self._enviar_json({"ok": False, "error": "Acceso denegado"}, 403)
                return
            try:
                gates = validate_render_feature_gates(user, {
                    "modo": "gameplay",
                    "estilo": str((data.get("recap") or {}).get("sub_style") or "dinamico"),
                    "resolution": data.get("resolution"),
                    "fps": data.get("fps"),
                })
            except PermissionError as pe:
                self._enviar_json({"ok": False, "error": str(pe), "upgrade_required": True}, 403)
                return
            try:
                job = create_job(
                    "recap_export",
                    user_id=uid,
                    project_id=str(data.get("project_id") or ""),
                    payload={
                        **data,
                        "out_resolution": gates["resolution"],
                        "out_fps": gates["fps"],
                        "watermark_text": gates["watermark_text"],
                    },
                    initial_message="Exportación 16:9 en cola...",
                    plan_id=str((user or {}).get("plan_id") or "pro"),
                )
            except PermissionError as pe:
                self._enviar_json({"ok": False, "error": str(pe), "upgrade_required": True}, 429)
                return
            _dispatch_job_if_inline(job)
            self._enviar_json({"ok": True, "job_id": job["id"]}, 202)
            return

        if parsed.path == "/api/abrir-carpeta":
            try:
                SALIDA_DIR.mkdir(parents=True, exist_ok=True)
                if os.name == "nt":
                    os.startfile(str(SALIDA_DIR))
                self._enviar_json({"ok": True, "path": str(SALIDA_DIR)})
            except Exception as e:
                self._enviar_json({"ok": False, "error": str(e)}, 500)
            return

        if parsed.path == "/api/auth/register":
            try:
                user, tok = register_email_user(
                    email=str(data.get("email", "")),
                    password=str(data.get("password", "")),
                    name=str(data.get("name", "")),
                    plan_id=str(data.get("plan_id", "free")),
                )
                self._enviar_json({"ok": True, "user": user, "token": tok}, set_cookie_sid=tok)
            except Exception as e:
                self._enviar_json({"ok": False, "error": str(e)}, 400)
            return

        if parsed.path == "/api/auth/login":
            try:
                user, tok = login_email_user(
                    email=str(data.get("email", "")),
                    password=str(data.get("password", "")),
                )
                self._enviar_json({"ok": True, "user": user, "token": tok}, set_cookie_sid=tok)
            except Exception as e:
                self._enviar_json({"ok": False, "error": str(e)}, 401)
            return

        if parsed.path == "/api/auth/oauth-demo":
            try:
                prov = str(data.get("provider", "google")).lower()
                handle = str(data.get("handle") or data.get("name") or ("StreamerDemo" if prov == "twitch" else "creador")).strip()
                email = str(data.get("email") or f"{handle.lower().replace(' ', '_')}@{prov}.demo").strip()
                user, tok = login_or_create_oauth_user(
                    provider=prov,
                    email=email,
                    name=str(data.get("name") or handle),
                    handle=handle,
                    provider_user_id=f"demo_{prov}_{handle.lower()}",
                    is_demo=True,
                    plan_id=str(data.get("plan_id", "free")),
                )
                self._enviar_json({"ok": True, "user": user, "token": tok}, set_cookie_sid=tok)
            except Exception as e:
                self._enviar_json({"ok": False, "error": str(e)}, 400)
            return

        if parsed.path == "/api/auth/logout":
            logout_session(self._get_session_token())
            self._enviar_json({"ok": True}, clear_cookie=True)
            return

        if parsed.path == "/api/plans/select":
            if not user:
                self._enviar_json({"ok": False, "error": "Inicia sesión para cambiar de plan"}, 401)
                return
            req_plan = str(data.get("plan_id", "free"))
            if is_billing_enforced() and req_plan != "free":
                self._enviar_json({"ok": False, "error": "Usa /api/billing/checkout para suscribirte vía Stripe.", "use_checkout": True}, 402)
                return
            try:
                upd = update_user_plan(user["id"], req_plan)
                self._enviar_json({"ok": True, "user": upd})
            except Exception as e:
                self._enviar_json({"ok": False, "error": str(e)}, 400)
            return

        if parsed.path == "/api/billing/checkout":
            if not user:
                self._enviar_json({"ok": False, "error": "Inicia sesión para suscribirte"}, 401)
                return
            try:
                res = create_stripe_checkout_session(user, str(data.get("plan_id", "plus")))
                self._enviar_json(res)
            except Exception as e:
                self._enviar_json({"ok": False, "error": str(e)}, 400)
            return

        if parsed.path == "/api/billing/portal":
            if not user:
                self._enviar_json({"ok": False, "error": "Inicia sesión primero"}, 401)
                return
            try:
                res = create_stripe_portal_session(user)
                self._enviar_json(res)
            except Exception as e:
                self._enviar_json({"ok": False, "error": str(e)}, 400)
            return

        if parsed.path == "/api/accounts/link":
            user = self._current_user()
            if not user:
                self._enviar_json({"ok": False, "error": "Inicia sesión para vincular cuentas"}, 401)
                return
            try:
                upd = link_user_account(
                    user_id=user["id"],
                    provider=str(data.get("provider", "")),
                    account_handle=str(data.get("account_handle", "")),
                    account_name=str(data.get("account_name", "")),
                    access_token=str(data.get("access_token", "")),
                    is_demo=bool(data.get("is_demo", True)),
                    metadata=data.get("metadata") if isinstance(data.get("metadata"), dict) else None,
                )
                self._enviar_json({"ok": True, "user": upd})
            except Exception as e:
                self._enviar_json({"ok": False, "error": str(e)}, 400)
            return

        if parsed.path == "/api/accounts/unlink":
            user = self._current_user()
            if not user:
                self._enviar_json({"ok": False, "error": "Inicia sesión primero"}, 401)
                return
            try:
                upd = unlink_user_account(user["id"], str(data.get("account_id", "")))
                self._enviar_json({"ok": True, "user": upd})
            except Exception as e:
                self._enviar_json({"ok": False, "error": str(e)}, 400)
            return

        if parsed.path == "/api/download-prefs":
            user = self._current_user()
            if not user:
                self._enviar_json({"ok": True, "saved_local_only": True})
                return
            try:
                upd = update_download_preferences(
                    user_id=user["id"],
                    resolution=str(data.get("resolution", "1080p")),
                    fps=int(data.get("fps", 60)),
                    remember=bool(data.get("remember", False)),
                )
                self._enviar_json({"ok": True, "user": upd})
            except Exception as e:
                self._enviar_json({"ok": False, "error": str(e)}, 400)
            return

        if parsed.path == "/api/oauth/clients":
            if not self._require_admin_in_headless(user):
                return
            cfg = save_oauth_clients(data if isinstance(data, dict) else {})
            self._enviar_json({"ok": True, "clients": cfg})
            return

        if parsed.path == "/api/twitch/import-vod":
            try:
                out_mp4 = import_twitch_vod_to_local(
                    vod_id=str(data.get("vod_id", "vod")),
                    vod_url=str(data.get("url", "")),
                    title=str(data.get("title", "twitch_vod")),
                    is_demo=bool(data.get("is_demo", False)),
                    owner_user_id=uid,
                )
                proj = load_or_init_project(out_mp4, owner_user_id=uid)
                proj["source_origin"] = "twitch_vod"
                save_project(proj)
                self._enviar_json({
                    "ok": True,
                    "ruta": str(out_mp4),
                    "project": proj,
                    "target_mode": str(data.get("target_mode", "shorts")),
                })
            except Exception as e:
                self._enviar_json({"ok": False, "error": str(e)}, 400)
            return

        if parsed.path == "/api/cloud/import":
            try:
                prov = str(data.get("provider", "google_drive"))
                out_mp4 = import_cloud_video_url(
                    provider=prov,
                    file_url=str(data.get("url", "")),
                    file_name=str(data.get("file_name", "cloud_video.mp4")),
                    access_token=str(data.get("access_token", "")),
                    owner_user_id=uid,
                )
                proj = load_or_init_project(out_mp4, owner_user_id=uid)
                proj["source_origin"] = prov
                save_project(proj)
                self._enviar_json({"ok": True, "ruta": str(out_mp4), "project": proj})
            except Exception as e:
                self._enviar_json({"ok": False, "error": str(e)}, 400)
            return

        if parsed.path == "/api/share/publish":
            user = self._current_user()
            if not user:
                self._enviar_json({"ok": False, "error": "Inicia sesión para publicar en tus redes vinculadas"}, 401)
                return
            try:
                media_p = Path(str(data.get("media_path") or "").strip('"'))
                if not media_p.is_file():
                    raise FileNotFoundError("Primero genera o selecciona el video exportado antes de publicar.")
                res = publish_to_social_network(
                    user=user,
                    provider=str(data.get("provider", "")),
                    media_path=media_p,
                    duration_sec=float(data.get("duration_sec") or 60.0),
                    aspect_mode=str(data.get("aspect_mode") or "9:16"),
                    payload=data.get("payload") if isinstance(data.get("payload"), dict) else {},
                )
                self._enviar_json(res)
            except PermissionError as pe:
                self._enviar_json({"ok": False, "error": str(pe), "upgrade_required": True}, 403)
            except Exception as e:
                self._enviar_json({"ok": False, "error": str(e)}, 400)
            return

        if parsed.path == "/api/feedback":
            try:
                user = self._current_user()
                res = submit_feedback_report(data, user=user)
                self._enviar_json(res)
            except Exception as e:
                self._enviar_json({"ok": False, "error": str(e)}, 400)
            return

        self._enviar_json({"ok": False, "error": "Ruta no encontrada"}, 404)


class ClipsBotHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"

    def server_bind(self) -> None:
        if os.name == "nt" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def main() -> None:
    parser = argparse.ArgumentParser(description="ClipsBot Studio Web Server")
    parser.add_argument("--host", default=os.environ.get("CLIPSBOT_HOST", "0.0.0.0" if is_headless_mode() else "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("CLIPSBOT_PORT", "8765")))
    parser.add_argument("--headless", action="store_true", default=is_headless_mode())
    args, _ = parser.parse_known_args()
    if args.headless:
        os.environ["CLIPSBOT_HEADLESS"] = "1"

    removed = prune_expired_projects()
    escribir_log(f"\n--- Iniciando ClipsBot Studio (headless={args.headless}, data={DATA_DIR}) ---\n")
    if removed:
        escribir_log(f"Limpieza automática: {len(removed)} proyectos antiguos eliminados.\n")

    handler = partial(ManejadorGUI, directory=str(BASE_DIR))
    server = None
    puerto_usado = args.port
    ports_try = [args.port] if args.headless else list(range(args.port, args.port + 11))
    for puerto in ports_try:
        try:
            server = ClipsBotHTTPServer((args.host, puerto), handler)
            puerto_usado = puerto
            break
        except OSError:
            continue

    if server is None:
        raise RuntimeError(f"No se encontró un puerto libre empezando en {args.port}.")

    url = f"http://{args.host}:{puerto_usado}"
    escribir_log(f"Servidor listo en {url}\n")
    if not args.headless:
        webbrowser.open(f"http://127.0.0.1:{puerto_usado}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        escribir_log("\nServidor detenido por usuario.\n")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
