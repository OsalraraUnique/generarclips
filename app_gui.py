import json
import mimetypes
import os
import random
import re
import socket
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog
import traceback
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from detector_viral import (
    _compute_audio_energy,
    _transcribe_full_video,
    analyze_video_for_viral_clips,
    build_youtube_recap_plan,
    test_llm_connection,
    trim_internal_silences,
)
from game_profiles import detect_game_profile, load_game_profiles, save_game_profile
from resumen_169 import render_resumen_169
from viro_effects import build_viro_auto_edit_plan, ensure_builtin_sfx_presets
from proyectos import (
    delete_project,
    list_projects,
    load_app_config,
    load_or_init_project,
    load_project,
    prune_expired_projects,
    save_app_config,
    save_project,
)

BASE_DIR = Path(__file__).resolve().parent
PERFILES_FILE = BASE_DIR / "perfiles.json"
FRAME_PREVIEW = BASE_DIR / "_temp_clip" / "preview_frame.png"
SCRIPT_CLIP = BASE_DIR / "hacer_clip.py"
SALIDA_DIR = BASE_DIR / "clips_salida"
TEMP_DIR = BASE_DIR / "_temp_clip"
LOG_FILE = BASE_DIR / "clipsbot_error.log"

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

    def _enviar_json(self, obj: dict, status: int = 200) -> None:
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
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
            self._servir_video_stream(Path(video))
            return

        if parsed.path == "/api/elegir-archivo":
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

        if parsed.path == "/api/estado":
            perfiles, estilo_defecto, estilos_custom = cargar_config_perfiles()
            self._enviar_json({
                **ESTADO_JOB,
                "analisis": ESTADO_ANALISIS,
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
            resp = dict(ESTADO_ANALISIS)
            if not ESTADO_ANALISIS["running"] and ESTADO_ANALISIS["project_id"] and ESTADO_ANALISIS["progress"] == 100:
                proj = load_project(ESTADO_ANALISIS["project_id"])
                if proj:
                    resp["project"] = proj
            self._enviar_json(resp)
            return

        if parsed.path == "/api/resumen/estado":
            self._enviar_json(dict(ESTADO_RESUMEN))
            return

        if parsed.path == "/api/resumen/plan-estado":
            resp = dict(ESTADO_RESUMEN_PLAN)
            if not ESTADO_RESUMEN_PLAN["running"] and ESTADO_RESUMEN_PLAN["project_id"] and ESTADO_RESUMEN_PLAN["progress"] == 100:
                proj = load_project(ESTADO_RESUMEN_PLAN["project_id"])
                if proj:
                    resp["project"] = proj
                    resp["recap"] = proj.get("recap")
            self._enviar_json(resp)
            return

        if parsed.path == "/api/proyectos":
            cfg = load_app_config()
            self._enviar_json({
                "ok": True,
                "retention_days": cfg.get("retention_days", 45),
                "proyectos": list_projects(),
            })
            return

        if parsed.path == "/api/config":
            self._enviar_json({"ok": True, "config": load_app_config()})
            return

        if parsed.path == "/api/elegir-video":
            try:
                ruta = seleccionar_archivo_dialogo()
                if not ruta:
                    self._enviar_json({"ok": False, "cancelado": True})
                    return
                p = Path(ruta)
                project = load_or_init_project(p)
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
            if not video or not Path(video).exists():
                self._enviar_json({"ok": False, "error": "Archivo de video no encontrado"}, 400)
                return
            try:
                extraer_frame(Path(video), tiempo, FRAME_PREVIEW)
                self._enviar_json({"ok": True, "url": "/preview.png"})
            except Exception as e:
                escribir_log(f"[/api/frame] {traceback.format_exc()}\n", es_error=True)
                self._enviar_json({"ok": False, "error": str(e)}, 500)
            return

        return super().do_GET()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8") if length else "{}"
        try:
            data = json.loads(body or "{}")
        except Exception as e:
            self._enviar_json({"ok": False, "error": f"JSON inválido: {e}"}, 400)
            return

        if parsed.path == "/api/abrir-video":
            ruta = str(data.get("ruta", "")).strip().strip('"')
            if not ruta or not Path(ruta).exists():
                self._enviar_json({"ok": False, "error": "Archivo de video no encontrado"}, 400)
                return
            project = load_or_init_project(Path(ruta))
            self._enviar_json({"ok": True, "project": project})
            return

        if parsed.path == "/api/proyecto/cargar":
            pid = str(data.get("id", "")).strip()
            proj = load_project(pid)
            if not proj:
                self._enviar_json({"ok": False, "error": "Proyecto no encontrado o expirado"}, 404)
                return
            if proj.get("video_path") and Path(proj["video_path"]).exists():
                proj = load_or_init_project(Path(proj["video_path"]))
            self._enviar_json({"ok": True, "project": proj})
            return

        if parsed.path == "/api/proyecto/guardar":
            proj = data.get("project")
            if not isinstance(proj, dict) or not proj.get("id"):
                self._enviar_json({"ok": False, "error": "Proyecto inválido"}, 400)
                return
            saved = save_project(proj)
            self._enviar_json({"ok": True, "project": saved})
            return

        if parsed.path == "/api/proyecto/eliminar":
            pid = str(data.get("id", "")).strip()
            ok = delete_project(pid)
            self._enviar_json({"ok": ok, "proyectos": list_projects()})
            return

        if parsed.path == "/api/proyectos/limpiar":
            removed = prune_expired_projects()
            self._enviar_json({"ok": True, "removed": removed, "proyectos": list_projects()})
            return

        if parsed.path == "/api/config":
            cfg = save_app_config(data)
            self._enviar_json({"ok": True, "config": cfg})
            return

        if parsed.path == "/api/llm/test":
            cfg = load_app_config()
            if isinstance(data, dict) and data:
                cfg.update(data)
            res = test_llm_connection(cfg)
            self._enviar_json(res)
            return

        if parsed.path == "/api/analizar":
            if ESTADO_ANALISIS["running"]:
                self._enviar_json({"ok": False, "error": "Ya hay un análisis en curso"}, 409)
                return
            video = str(data.get("video", "")).strip('"')
            if not video or not Path(video).exists():
                self._enviar_json({"ok": False, "error": "Archivo de video no encontrado"}, 400)
                return
            hilo = threading.Thread(target=ejecutar_job_analisis, args=(data,), daemon=True)
            hilo.start()
            self._enviar_json({"ok": True})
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
            if ESTADO_JOB["running"]:
                self._enviar_json({"ok": False, "error": "Ya hay un clip generándose"}, 409)
                return
            video = str(data.get("video", "")).strip('"')
            if not video or not Path(video).exists():
                self._enviar_json({"ok": False, "error": "Archivo de video no encontrado"}, 400)
                return
            hilo = threading.Thread(target=ejecutar_job_clip, args=(data,), daemon=True)
            hilo.start()
            self._enviar_json({"ok": True})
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
            proj = load_project(pid)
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
            proj = load_project(pid) if pid else None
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

        if parsed.path == "/api/resumen/generar-plan-async":
            if ESTADO_RESUMEN_PLAN["running"]:
                self._enviar_json({"ok": False, "error": "Ya se está generando un plan de resumen"}, 409)
                return
            pid = str(data.get("project_id", "")).strip()
            proj = load_project(pid)
            if not proj:
                self._enviar_json({"ok": False, "error": "Proyecto no encontrado"}, 404)
                return

            def _job_plan_resumen():
                ESTADO_RESUMEN_PLAN["running"] = True
                ESTADO_RESUMEN_PLAN["progress"] = 5
                ESTADO_RESUMEN_PLAN["message"] = "Preparando análisis narrativo..."
                ESTADO_RESUMEN_PLAN["error"] = ""
                ESTADO_RESUMEN_PLAN["project_id"] = pid
                try:
                    p_obj = load_project(pid)
                    cfg = load_app_config()
                    if not (p_obj.get("transcript") or []) and data.get("auto_transcribe", True):
                        v_path = Path(str(p_obj.get("video_path") or ""))
                        if v_path.exists():
                            perfiles, estilo_defecto, _ = cargar_config_perfiles()
                            def_p = perfiles.get("Default", {})
                            def_settings = {
                                "modo": def_p.get("modo", "split"),
                                "cam_pos": def_p.get("cam_pos", "top"),
                                "split_ratio": def_p.get("split_ratio", 0.333),
                                "blur_sigma": def_p.get("blur_sigma", 24),
                                "blur_zoom": def_p.get("blur_zoom", 1.0),
                                "blur_dim": def_p.get("blur_dim", -0.18),
                                "cam_crop": def_p.get("cam_crop", "600:410:12:632"),
                                "game_crop": def_p.get("game_crop", "1920:1080:0:0"),
                                "estilo": estilo_defecto,
                                "subtitulos": True,
                                "sub_margin_v": int(def_p.get("sub_margin_v", 280)),
                                "sub_margin_l": int(def_p.get("sub_margin_l", 60)),
                                "sub_margin_r": int(def_p.get("sub_margin_r", 60)),
                            }
                            res_ana = analyze_video_for_viral_clips(
                                video_path=v_path,
                                temp_dir=TEMP_DIR / f"analysis_{pid}",
                                idioma=str(data.get("idioma", "es")),
                                whisper_size=str(data.get("whisper_model", "small")),
                                num_clips=18,
                                min_dur=30,
                                target_dur=75,
                                max_dur=180,
                                llm_config=cfg,
                                default_clip_settings=def_settings,
                                game_profile_id=str(data.get("game_profile_id", "auto")),
                                on_progress=lambda m, p: ESTADO_RESUMEN_PLAN.update({
                                    "message": m,
                                    "progress": max(5, min(82, int(round(p * 0.82)))),
                                }),
                            )
                            p_obj["transcript"] = res_ana["transcript"]
                            p_obj["clips"] = res_ana["clips"]
                            p_obj["analysis_info"] = res_ana["analysis_info"]
                            p_obj["story_context"] = res_ana.get("story_context") or {}
                            p_obj["analyzed"] = True
                            save_project(p_obj)

                    ESTADO_RESUMEN_PLAN["message"] = "Agrupando capítulos (Inicio → Desarrollo → Desenlace)..."
                    ESTADO_RESUMEN_PLAN["progress"] = 88
                    plan = build_youtube_recap_plan(
                        p_obj,
                        target_total_sec=int(data.get("target_duration", 600)),
                        silence_threshold=float(data.get("silence_threshold", 1.5)),
                        include_hook=bool(data.get("include_hook", True)),
                        default_transition=str(data.get("default_transition", "fade")),
                        user_context=str(data.get("user_context", "")),
                        llm_config=cfg,
                        game_profile_id=str(data.get("game_profile_id", "auto")),
                    )
                    p_obj["recap"] = plan
                    if plan.get("story_context"):
                        p_obj["story_context"] = plan["story_context"]
                    save_project(p_obj)
                    ESTADO_RESUMEN_PLAN["progress"] = 100
                    ESTADO_RESUMEN_PLAN["message"] = f"Resumen listo: {len(plan.get('scenes', []))} capítulos."
                except Exception as e:
                    ESTADO_RESUMEN_PLAN["error"] = str(e)
                    ESTADO_RESUMEN_PLAN["message"] = f"Error: {e}"
                    escribir_log(f"[job_plan_resumen]\n{traceback.format_exc()}\n", es_error=True)
                finally:
                    ESTADO_RESUMEN_PLAN["running"] = False

            threading.Thread(target=_job_plan_resumen, daemon=True).start()
            self._enviar_json({"ok": True})
            return

        if parsed.path == "/api/resumen/recalcular-silencios":
            pid = str(data.get("project_id", "")).strip()
            proj = load_project(pid)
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
            if ESTADO_RESUMEN["running"]:
                self._enviar_json({"ok": False, "error": "Ya hay un resumen 16:9 renderizándose"}, 409)
                return
            video = str(data.get("video", "")).strip('"')
            if not video or not Path(video).exists():
                self._enviar_json({"ok": False, "error": "Archivo de video no encontrado"}, 400)
                return

            def _job_resumen():
                ESTADO_RESUMEN["running"] = True
                ESTADO_RESUMEN["progress"] = 2
                ESTADO_RESUMEN["message"] = "Preparando resumen 16:9..."
                ESTADO_RESUMEN["error"] = ""
                ESTADO_RESUMEN["project_id"] = str(data.get("project_id", ""))
                try:
                    v_path = Path(video)
                    out_path = construir_ruta_salida(v_path, f"{v_path.stem}_Resumen169")
                    recap_plan = data.get("recap") or {}
                    trans = data.get("transcript") or []
                    if not trans and data.get("project_id"):
                        p_obj = load_project(str(data["project_id"]))
                        if p_obj:
                            trans = p_obj.get("transcript") or []
                    render_resumen_169(
                        video_entrada=v_path,
                        salida_final=out_path,
                        recap_plan=recap_plan,
                        transcript=trans,
                        pista_audio=int(data.get("pista", 0)),
                        on_progress=lambda m, p: ESTADO_RESUMEN.update({"message": m, "progress": p}),
                    )
                    ESTADO_RESUMEN["ultima_salida"] = str(out_path)
                    ESTADO_RESUMEN["progress"] = 100
                    ESTADO_RESUMEN["message"] = f"Resumen listo: {out_path.name}"
                    if data.get("project_id"):
                        p_obj = load_project(str(data["project_id"]))
                        if p_obj:
                            p_obj.setdefault("recap", {})["exported_path"] = str(out_path)
                            save_project(p_obj)
                except Exception as e:
                    ESTADO_RESUMEN["error"] = str(e)
                    ESTADO_RESUMEN["message"] = f"Error: {e}"
                    escribir_log(f"[job_resumen]\n{traceback.format_exc()}\n", es_error=True)
                finally:
                    ESTADO_RESUMEN["running"] = False

            threading.Thread(target=_job_resumen, daemon=True).start()
            self._enviar_json({"ok": True})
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

        self._enviar_json({"ok": False, "error": "Ruta no encontrada"}, 404)


class ClipsBotHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = False

    def server_bind(self) -> None:
        if os.name == "nt" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def main() -> None:
    removed = prune_expired_projects()
    escribir_log(f"\n--- Iniciando ClipsBot Local Studio ({BASE_DIR}) ---\n")
    if removed:
        escribir_log(f"Limpieza automática: {len(removed)} proyectos antiguos eliminados.\n")

    handler = partial(ManejadorGUI, directory=str(BASE_DIR))
    server = None
    puerto_usado = 8765
    for puerto in range(8765, 8776):
        try:
            server = ClipsBotHTTPServer(("127.0.0.1", puerto), handler)
            puerto_usado = puerto
            break
        except OSError:
            continue

    if server is None:
        raise RuntimeError("No se encontró un puerto libre entre 8765 y 8775.")

    if puerto_usado != 8765:
        escribir_log(f"Aviso: el puerto 8765 estaba ocupado por otra instancia; usando {puerto_usado}.\n")

    url = f"http://127.0.0.1:{puerto_usado}"
    escribir_log(f"GUI local lista en {url}\n")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        escribir_log("\nServidor detenido por usuario.\n")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
