import json
import random
import re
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

BASE_DIR = Path(__file__).resolve().parent
PERFILES_FILE = BASE_DIR / "perfiles.json"
FRAME_PREVIEW = BASE_DIR / "_temp_clip" / "preview_frame.png"
SCRIPT_CLIP = BASE_DIR / "hacer_clip.py"
SALIDA_DIR = BASE_DIR / "clips_salida"
LOG_FILE = BASE_DIR / "clipsbot_error.log"

ESTADO_JOB = {
    "running": False,
    "log": "Listo para generar clips.\n",
    "ultima_salida": "",
    "error": "",
}


def escribir_log(mensaje: str, es_error: bool = False) -> None:
    linea = mensaje if mensaje.endswith("\n") else mensaje + "\n"
    ESTADO_JOB["log"] += linea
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


def seleccionar_archivo_dialogo() -> str:
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    ruta = filedialog.askopenfilename(
        title="Seleccionar archivo de video",
        filetypes=[
            ("Videos", "*.mp4 *.mkv *.mov *.webm *.avi"),
            ("Todos los archivos", "*.*"),
        ],
    )
    root.destroy()
    return ruta or ""


def obtener_info_video(video_path: Path) -> tuple[int, int]:
    try:
        proc = subprocess.run(
            ["ffmpeg", "-i", str(video_path)],
            capture_output=True,
            text=True,
            errors="ignore",
        )
        for line in proc.stderr.splitlines():
            if "Video:" in line:
                m = re.search(r"\b(\d{3,5})x(\d{3,5})\b", line)
                if m:
                    return int(m.group(1)), int(m.group(2))
    except Exception as e:
        escribir_log(f"[obtener_info_video] {e}\n", es_error=True)
    return 1920, 1080


def extraer_frame(video_path: Path, tiempo: str, salida_png: Path) -> tuple[int, int]:
    salida_png.parent.mkdir(parents=True, exist_ok=True)
    ancho, alto = obtener_info_video(video_path)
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
    return ancho, alto


def construir_ruta_salida(video_path: Path) -> Path:
    SALIDA_DIR.mkdir(parents=True, exist_ok=True)
    base_limpio = re.sub(r'[\\/:*?"<>|]+', "_", video_path.stem).strip() or "clip"
    base_corto = base_limpio[:60]
    for _ in range(50):
        codigo = f"{random.randint(0, 999):03d}"
        candidata = SALIDA_DIR / f"{base_corto}_{codigo}.mp4"
        if not candidata.exists():
            return candidata
    return SALIDA_DIR / f"{base_corto}_{random.randint(100, 999)}.mp4"


def cargar_config_perfiles() -> tuple[dict, str, dict]:
    base_default = {
        "modo": "split",
        "cam_crop": "600:410:12:632",
        "game_crop": "1920:1080:0:0",
        "estilo": "dinamico",
        "sub_margin_v": 260,
        "sub_margin_lr": 60,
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


def ejecutar_job_clip(payload: dict) -> None:
    ESTADO_JOB["running"] = True
    ESTADO_JOB["error"] = ""
    escribir_log("\n=== NUEVO JOB DE CLIP ===\n")
    try:
        video_path = Path(payload["video"].strip('"'))
        salida_path = construir_ruta_salida(video_path)
        estilo_actual = str(payload.get("estilo", "dinamico"))

        _, _, estilos_custom = cargar_config_perfiles()
        ov_estilo = payload.get("estilo_custom")
        if not isinstance(ov_estilo, dict):
            ov_estilo = estilos_custom.get(estilo_actual)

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
            "--estilo", estilo_actual,
            "--sub-margin-v", str(int(payload.get("sub_margin_v", 260))),
            "--sub-margin-lr", str(int(payload.get("sub_margin_lr", 60))),
        ]
        if isinstance(ov_estilo, dict) and ov_estilo:
            cmd.extend(["--estilo-json", json.dumps(ov_estilo, ensure_ascii=False)])
        if not payload.get("subtitulos", True):
            cmd.append("--sin-subtitulos")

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
    def log_message(self, format: str, *args) -> None:
        if args and len(args) >= 2 and str(args[1]).startswith(("4", "5")):
            escribir_log(f"[HTTP {args[1]}] {args[0]}\n", es_error=True)

    def _enviar_json(self, obj: dict, status: int = 200) -> None:
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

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

        if parsed.path == "/api/estado":
            perfiles, estilo_defecto, estilos_custom = cargar_config_perfiles()
            self._enviar_json({
                **ESTADO_JOB,
                "perfiles": perfiles,
                "estilo_defecto": estilo_defecto,
                "estilos_custom": estilos_custom,
            })
            return

        if parsed.path == "/api/elegir-video":
            try:
                ruta = seleccionar_archivo_dialogo()
                if not ruta:
                    self._enviar_json({"ok": False, "cancelado": True})
                    return
                p = Path(ruta)
                w, h = obtener_info_video(p)
                self._enviar_json({
                    "ok": True,
                    "ruta": str(p),
                    "nombre": p.name,
                    "width": w,
                    "height": h,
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
                w, h = extraer_frame(Path(video), tiempo, FRAME_PREVIEW)
                self._enviar_json({"ok": True, "width": w, "height": h, "url": "/preview.png"})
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

        if parsed.path == "/api/perfil":
            nombre = str(data.get("nombre", "")).strip()
            if not nombre:
                self._enviar_json({"ok": False, "error": "Falta nombre de perfil"}, 400)
                return
            perfiles, estilo_defecto, estilos_custom = cargar_config_perfiles()
            perfiles[nombre] = {
                "modo": data.get("modo", "split"),
                "cam_crop": data.get("cam_crop", "600:410:12:632"),
                "game_crop": data.get("game_crop", "1920:1080:0:0"),
                "estilo": data.get("estilo", estilo_defecto),
                "sub_margin_v": int(data.get("sub_margin_v", 260)),
                "sub_margin_lr": int(data.get("sub_margin_lr", 60)),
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
                    "tamano": int(props.get("tamano", 64)),
                    "contorno": int(props.get("contorno", 4)),
                    "sombra": int(props.get("sombra", 2)),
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

        self._enviar_json({"ok": False, "error": "Ruta no encontrada"}, 404)


def main() -> None:
    escribir_log(f"\n--- Iniciando ClipsBot GUI ({BASE_DIR}) ---\n")
    handler = partial(ManejadorGUI, directory=str(BASE_DIR))
    server = ThreadingHTTPServer(("127.0.0.1", 8765), handler)
    url = "http://127.0.0.1:8765"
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
