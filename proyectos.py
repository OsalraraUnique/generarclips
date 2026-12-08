import hashlib
import json
import os
import site
import subprocess
import time
from pathlib import Path
from typing import Any


def registrar_cuda_dlls() -> None:
    """Registra carpetas bin de nvidia-cublas-cu12 / nvidia-cudnn-cu12 en Windows si existen."""
    if os.name != "nt":
        return
    candidatas: list[Path] = []
    for sp in site.getsitepackages() + [site.getusersitepackages()]:
        nv_dir = Path(sp) / "nvidia"
        if nv_dir.exists():
            for sub in ("cublas/bin", "cudnn/bin", "cuda_runtime/bin"):
                p = nv_dir / sub
                if p.exists():
                    candidatas.append(p)
    path_actual = os.environ.get("PATH", "")
    for p in candidatas:
        p_str = str(p)
        if p_str not in path_actual:
            os.environ["PATH"] = p_str + os.pathsep + os.environ.get("PATH", "")
        if hasattr(os, "add_dll_directory"):
            try:
                os.add_dll_directory(p_str)
            except Exception:
                pass

BASE_DIR = Path(__file__).resolve().parent
PROYECTOS_DIR = BASE_DIR / "proyectos"
CONFIG_FILE = BASE_DIR / "config_app.json"
DEFAULT_RETENTION_DAYS = 45  # Mes y medio de retención automática

DEFAULT_EDITORIAL_PROMPT = (
    "Actúa como un editor experto en contenido viral de VIDEOJUEGOS (Shorts, TikTok, Reels) "
    "de entre 60 y 90 segundos, especializado en:\n"
    "- Survival: Minecraft (hardcore, retos, vida compartida, End/Dragona, bosses), SCUM (búnkers, raideos, supervivencia) y Palworld (capturas, jefes, base).\n"
    "- Shooters Battle Royale: Fortnite y Warzone (victorias, gulag, clutch en tormenta/gas, troleos de squad).\n"
    "- Shooters Competitivos / Duelo por Equipos: Valorant (clutches 1vX, aces, defuse/plant de spike, fails cómicos).\n\n"
    "Identifica siempre el juego, la modalidad y busca momentos jugables con historia completa (Setup -> Tensión -> Payoff), evitando saludos/menús vacíos:\n"
    "1) Hook de curiosidad o tensión inmediata en los primeros 3 segundos.\n"
    "2) Mini-historia completa con remate claro (clutch, muerte inesperada, victoria o fail épico).\n"
    "3) Factor Gaming Surprise / bugs o mecánicas sorprendentes.\n"
    "4) Riesgo / apuesta / pérdida real (vida compartida, hardcore, última ronda, loot valioso).\n"
    "5) Dinámicas en dúo o squad (troleo, descomunicación, traición o reacción conjunta)."
)

DEFAULT_RECAP_PROMPT = (
    "Actúa como un editor narrativo experto en resúmenes largos de YouTube (16:9, 8-15 min) de videojuegos "
    "(Minecraft, SCUM, Palworld, Fortnite, Warzone, Valorant).\n"
    "Tu trabajo NO es solo juntar gritos al azar, sino contar la HISTORIA COMPLETA del video en orden cronológico:\n"
    "1) JUEGO Y MODALIDAD: Identifica juego (Minecraft, Valorant, Fortnite, SCUM, Warzone, Palworld u otro) y modalidad "
    "(ej. Survival Hardcore Dúo vida compartida, Shooter Battle Royale, Shooter Competitivo 5v5, Reto).\n"
    "2) INICIO / PREMISA: Escena temprana que explique de qué trata el reto, las reglas o el objetivo de la partida.\n"
    "3) DESARROLLO: Hitos más importantes de progreso, sustos, troleos, combates clave y giros del reto.\n"
    "4) DESENLACE / FINAL: Escenas finales con la resolución real del video (victoria, jefe final como la Dragona en el End, muerte o fin de la partida)."
)

DEFAULT_LLM_CONFIG = {
    "enabled": True,
    "provider": "ollama",
    "base_url": "http://127.0.0.1:11434",
    "model": "qwen2.5:7b",
    "retention_days": DEFAULT_RETENTION_DAYS,
    "editorial_prompt": DEFAULT_EDITORIAL_PROMPT,
    "recap_prompt": DEFAULT_RECAP_PROMPT,
}

BROWSER_PLAYABLE_EXTS = {".mp4", ".m4v", ".webm", ".mov"}
BROWSER_PLAYABLE_VCODECS = {"h264", "vp8", "vp9", "av1"}


def load_app_config() -> dict[str, Any]:
    cfg = dict(DEFAULT_LLM_CONFIG)
    if CONFIG_FILE.exists():
        try:
            loaded = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                cfg.update(loaded)
        except Exception:
            pass
    try:
        cfg["retention_days"] = max(1, min(365, int(cfg.get("retention_days", DEFAULT_RETENTION_DAYS))))
    except Exception:
        cfg["retention_days"] = DEFAULT_RETENTION_DAYS
    return cfg


def save_app_config(updates: dict[str, Any]) -> dict[str, Any]:
    cfg = load_app_config()
    for key in ("enabled", "provider", "base_url", "model", "retention_days", "editorial_prompt", "recap_prompt"):
        if key in updates:
            cfg[key] = updates[key]
    if not str(cfg.get("editorial_prompt", "")).strip():
        cfg["editorial_prompt"] = DEFAULT_EDITORIAL_PROMPT
    if not str(cfg.get("recap_prompt", "")).strip():
        cfg["recap_prompt"] = DEFAULT_RECAP_PROMPT
    cfg["base_url"] = str(cfg.get("base_url", "http://127.0.0.1:11434")).strip().rstrip("/")
    cfg["model"] = str(cfg.get("model", "qwen2.5:7b")).strip() or "qwen2.5:7b"
    cfg["enabled"] = bool(cfg.get("enabled", True))
    try:
        cfg["retention_days"] = max(1, min(365, int(cfg.get("retention_days", DEFAULT_RETENTION_DAYS))))
    except Exception:
        cfg["retention_days"] = DEFAULT_RETENTION_DAYS
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    return cfg


def project_id_for_video(video_path: str | Path) -> str:
    norm = str(Path(video_path).resolve()).lower()
    return hashlib.sha1(norm.encode("utf-8")).hexdigest()[:16]


def probe_video_metadata(video_path: Path) -> dict[str, Any]:
    """Obtiene resolución, duración, códecs y compatibilidad con reproducción web vía ffprobe."""
    meta: dict[str, Any] = {
        "ruta": str(video_path),
        "nombre": video_path.name,
        "width": 1920,
        "height": 1080,
        "duration": 0.0,
        "video_codec": "",
        "audio_codec": "",
        "audio_streams": 1,
        "browser_playable": video_path.suffix.lower() in BROWSER_PLAYABLE_EXTS,
        "size_bytes": video_path.stat().st_size if video_path.exists() else 0,
    }
    try:
        proc = subprocess.run(
            [
                "ffprobe",
                "-v", "quiet",
                "-print_format", "json",
                "-show_format",
                "-show_streams",
                str(video_path),
            ],
            capture_output=True,
            text=True,
            errors="ignore",
            timeout=20,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            info = json.loads(proc.stdout)
            fmt = info.get("format") or {}
            if fmt.get("duration"):
                meta["duration"] = max(0.0, float(fmt["duration"]))

            streams = info.get("streams") or []
            v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
            a_streams = [s for s in streams if s.get("codec_type") == "audio"]
            meta["audio_streams"] = len(a_streams)

            if v_stream:
                meta["width"] = int(v_stream.get("width") or 1920)
                meta["height"] = int(v_stream.get("height") or 1080)
                meta["video_codec"] = str(v_stream.get("codec_name") or "").lower()
                if not meta["duration"] and v_stream.get("duration"):
                    meta["duration"] = max(0.0, float(v_stream["duration"]))
            if a_streams:
                meta["audio_codec"] = str(a_streams[0].get("codec_name") or "").lower()

            ext_ok = video_path.suffix.lower() in BROWSER_PLAYABLE_EXTS
            vcodec_ok = meta["video_codec"] in BROWSER_PLAYABLE_VCODECS
            meta["browser_playable"] = bool(ext_ok and vcodec_ok)
    except Exception:
        pass
    return meta


def prune_expired_projects(retention_days: int | None = None) -> list[str]:
    """Elimina proyectos cuyo último acceso/actualización supere los días de retención (defecto: 45)."""
    if retention_days is None:
        retention_days = load_app_config().get("retention_days", DEFAULT_RETENTION_DAYS)
    PROYECTOS_DIR.mkdir(parents=True, exist_ok=True)
    cutoff = time.time() - (max(1, int(retention_days)) * 86400)
    removed: list[str] = []

    for f in PROYECTOS_DIR.glob("*.json"):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            ts = float(data.get("updated_at_ts") or f.stat().st_mtime)
        except Exception:
            ts = f.stat().st_mtime

        if ts < cutoff:
            try:
                f.unlink()
                removed.append(f.stem)
            except Exception:
                pass
    return removed


def _project_file(project_id: str) -> Path:
    safe = "".join(c for c in project_id if c.isalnum() or c in ("-", "_"))
    return PROYECTOS_DIR / f"{safe}.json"


def load_project(project_id: str) -> dict[str, Any] | None:
    prune_expired_projects()
    path = _project_file(project_id)
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except Exception:
        return None
    return None


def load_or_init_project(video_path: Path) -> dict[str, Any]:
    prune_expired_projects()
    pid = project_id_for_video(video_path)
    existing = load_project(pid)
    meta = probe_video_metadata(video_path)

    if existing:
        existing["video_meta"] = meta
        existing["video_path"] = str(video_path)
        existing["video_name"] = video_path.name
        return save_project(existing)

    now_ts = time.time()
    project = {
        "id": pid,
        "video_path": str(video_path),
        "video_name": video_path.name,
        "video_meta": meta,
        "created_at_ts": now_ts,
        "updated_at_ts": now_ts,
        "analyzed": False,
        "analysis_info": {},
        "transcript": [],  # Lista de frases con palabras y marcas de tiempo
        "clips": [],       # Lista de clips ordenados por rate
    }
    return save_project(project)


def save_project(project: dict[str, Any]) -> dict[str, Any]:
    PROYECTOS_DIR.mkdir(parents=True, exist_ok=True)
    prune_expired_projects()
    pid = str(project.get("id") or project_id_for_video(project.get("video_path", "clip")))
    project["id"] = pid
    now_ts = time.time()
    project.setdefault("created_at_ts", now_ts)
    project["updated_at_ts"] = now_ts
    project["updated_at_iso"] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now_ts))

    path = _project_file(pid)
    path.write_text(json.dumps(project, indent=2, ensure_ascii=False), encoding="utf-8")
    return project


def delete_project(project_id: str) -> bool:
    path = _project_file(project_id)
    if path.exists():
        path.unlink()
        return True
    return False


def list_projects() -> list[dict[str, Any]]:
    cfg = load_app_config()
    retention_days = int(cfg.get("retention_days", DEFAULT_RETENTION_DAYS))
    prune_expired_projects(retention_days)
    PROYECTOS_DIR.mkdir(parents=True, exist_ok=True)
    now_ts = time.time()
    items: list[dict[str, Any]] = []

    for f in PROYECTOS_DIR.glob("*.json"):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                continue
            updated_ts = float(data.get("updated_at_ts") or f.stat().st_mtime)
            age_days = max(0.0, (now_ts - updated_ts) / 86400.0)
            items.append({
                "id": data.get("id", f.stem),
                "video_name": data.get("video_name", f.stem),
                "video_path": data.get("video_path", ""),
                "video_exists": Path(data.get("video_path", "")).exists() if data.get("video_path") else False,
                "duration": float((data.get("video_meta") or {}).get("duration") or 0.0),
                "clips_count": len(data.get("clips") or []),
                "analyzed": bool(data.get("analyzed", False)),
                "updated_at_ts": updated_ts,
                "updated_at_iso": data.get("updated_at_iso", ""),
                "age_days": round(age_days, 1),
                "expires_in_days": max(0.0, round(retention_days - age_days, 1)),
            })
        except Exception:
            continue

    items.sort(key=lambda x: x["updated_at_ts"], reverse=True)
    return items
