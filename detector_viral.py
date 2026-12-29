import base64
import gc
import json
import math
import os
import random
import re
import secrets
import subprocess
import urllib.error
import urllib.request
import wave
from pathlib import Path
from typing import Any, Callable

import numpy as np
from faster_whisper import WhisperModel
from game_profiles import (
    CLIP_TRIGGER_PHRASES,
    NON_GAMEPLAY_PHRASES,
    build_loading_screens_reference_text,
    detect_game_profile,
)
from hud_detector import detect_hud_and_banner_events
from proyectos import DEFAULT_EDITORIAL_PROMPT, DEFAULT_RECAP_PROMPT, registrar_cuda_dlls
from title_optimizer import generate_vidiq_titles


registrar_cuda_dlls()


PREMISE_KEYWORDS = (
    "reto", "desafío", "desafio", "hoy vamos", "consiste en", "regla", "reglas",
    "objetivo", "meta", "si morimos", "si me matan", "si perdemos", "compartimos",
    "compartiendo", "hardcore", "vida compartida", "sin morir", "vamos a intentar",
    "este video", "la misión", "mision", "duo", "dúo", "con mi compañero",
    "primera ronda", "caemos en",
)

ENDING_KEYWORDS = (
    "final", "al final", "última", "ultima", "dragona", "el end", "ender",
    "jefe final", "boss", "morimos", "nos mató", "nos mato", "me mató", "me mori",
    "me morí", "perdimos", "ganamos", "victoria", "derrota", "no lo logramos",
    "lo logramos", "se acabó", "se acabo", "terminó", "termino", "fin del reto",
    "gg", "clutch final", "último", "ultimo",
)

GAMING_HYPE_KEYWORDS = {
    # Reacciones en español / Spanglish
    "no mames", "no puede ser", "qué", "que", "cuidado", "corre", "ayuda", "muere",
    "maté", "mate", "muerto", "morimos", "nos mató", "me mató", "ganamos", "perdimos",
    "jajaja", "haha", "wtf", "bro", "amigo", "amigos", "loco", "imposible",
    "increíble", "increible", "épico", "epico", "brutal", "buenísima", "buenisima",
    "maldito", "espérate", "esperate", "mira", "escucha", "silencio",
    "atrás", "atras", "arriba", "abajo", "izquierda", "derecha",
    # Riesgo, retos, bugs, troleo y multijugador
    "reto", "apuesta", "si pierdo", "si me matan", "1 de vida", "un toque", "sin balas",
    "hardcore", "vida compartida", "compartimos", "horas", "progreso", "bug", "glitch",
    "secreto", "roto", "trampa", "troleo", "traición", "lag", "botón", "boton",
    "no toques", "casi", "suerte", "desastre", "exploto",
    # Términos de shooters y supervivencia
    "clutch", "ace", "headshot", "one tap", "franco", "sniper", "rush", "bomba",
    "spike", "defuse", "ultraplay", "kill", "kills", "squad", "duo", "team", "boss",
    "raid", "raideo", "loot", "creeper", "diamante", "nether", "warden", "ender",
    "dragona", "base", "puerta", "explosión", "explosion", "granada", "humo", "flash",
    "revive", "curate", "cúrate", "placa", "placas", "gulag", "zona", "tormenta", "corona",
    "búnker", "bunker", "esfera", "loadout", "site", "victoria",
}

WEAK_INTRO_PHRASES = (
    "hola a todos",
    "bienvenidos",
    "nuevo gameplay",
    "vamos a probar",
    "configurando",
    "espera que estoy",
    "probando el micro",
    "ajustando opciones",
)

TYPE_PATTERNS: list[tuple[str, tuple[str, ...]]] = [
    ("Clutch", ("clutch", "ace", "1v", "uno contra", "remontada", "ganamos", "defuse", "a un toque")),
    ("Bug", ("bug", "glitch", "roto", "atravesó", "atraveso", "desapareció", "lag", "infinito")),
    ("Troleo", ("trole", "traici", "botón", "boton", "no toques", "amigo", "empuj", "trampa")),
    ("Reto", ("reto", "apuesta", "si pierdo", "sin recibir", "peor arma", "llevo horas", "nivel 1")),
    ("Fail", ("caí", "cai", "sin balas", "perdimos", "me morí", "me mori", "desastre", "qué malo")),
    ("Rage", ("maldito", "imposible", "odio", "no puede ser", "basura", "harto", "otra vez")),
    ("Secreto", ("secreto", "escondido", "zona", "legendario", "rarísimo", "rarisimo", "descubrí")),
    ("Reacción", ("no mames", "wtf", "qué es eso", "que es eso", "cuidado", "corre", "susto")),
]


def test_llm_connection(llm_config: dict[str, Any]) -> dict[str, Any]:
    """Comprueba conectividad con Ollama o endpoint local compatible con OpenAI."""
    base_url = str(llm_config.get("base_url", "http://127.0.0.1:11434")).strip().rstrip("/")
    provider = str(llm_config.get("provider", "ollama")).lower()
    model = str(llm_config.get("model", "qwen2.5:7b")).strip()

    try:
        if provider == "ollama":
            req = urllib.request.Request(f"{base_url}/api/tags", method="GET")
            with urllib.request.urlopen(req, timeout=4) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
                models = [m.get("name", "") for m in (data.get("models") or []) if m.get("name")]
                has_model = any(m == model or m.startswith(f"{model}:") for m in models)
                return {
                    "ok": True,
                    "reachable": True,
                    "models": models,
                    "model_found": has_model,
                    "message": (
                        f"Ollama activo ({len(models)} modelos)."
                        + ("" if has_model else f" Aviso: '{model}' no aparece en la lista local.")
                    ),
                }
        else:
            req = urllib.request.Request(f"{base_url}/v1/models", method="GET")
            with urllib.request.urlopen(req, timeout=4) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
                models = [m.get("id", "") for m in (data.get("data") or []) if m.get("id")]
                return {
                    "ok": True,
                    "reachable": True,
                    "models": models,
                    "model_found": (model in models) if models else True,
                    "message": f"Endpoint OpenAI local activo ({len(models)} modelos).",
                }
    except Exception as e:
        return {
            "ok": False,
            "reachable": False,
            "models": [],
            "model_found": False,
            "message": f"No se pudo conectar a {base_url}: {e}",
        }


def _extract_audio_wav(video_path: Path, wav_path: Path, pista_audio: int = 0) -> float:
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    pista_idx = max(0, int(pista_audio or 0))
    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-vn",
        "-map", f"0:a:{pista_idx}",
        "-ac", "1",
        "-ar", "16000",
        "-c:a", "pcm_s16le",
        str(wav_path),
    ]
    try:
        subprocess.run(cmd, capture_output=True, check=True)
    except subprocess.CalledProcessError:
        if pista_idx > 0:
            # Fallback automático a la primera pista disponible si el video no tiene esa pista extra
            cmd[cmd.index(f"0:a:{pista_idx}")] = "0:a:0?"
            subprocess.run(cmd, capture_output=True, check=True)
        else:
            raise
    with wave.open(str(wav_path), "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate() or 16000
        return frames / float(rate)


def _compute_audio_features(wav_path: Path, bin_sec: float = 0.5) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Calcula envolvente RMS, picos súbitos (burst) y firma espectral vocal/risa (300-3400 Hz)."""
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate() or 16000
        n_frames = wf.getnframes()
        raw = wf.readframes(n_frames)

    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    step = max(4, int(sr * bin_sec))
    total_bins = max(1, math.ceil(len(samples) / step))
    pad = total_bins * step - len(samples)
    if pad > 0:
        samples = np.pad(samples, (0, pad))

    blocks = samples.reshape(total_bins, step)
    rms = np.sqrt(np.mean(blocks * blocks, axis=1) + 1e-10)

    # Separación espectral rápida (banda vocal 300-3400 Hz vs sub-graves/explosiones < 220 Hz)
    spec = np.abs(np.fft.rfft(blocks, axis=1))
    freqs = np.fft.rfftfreq(step, d=1.0 / float(sr))
    vocal_mask = (freqs >= 300.0) & (freqs <= 3400.0)
    bass_mask = (freqs >= 30.0) & (freqs < 220.0)
    if np.any(vocal_mask):
        vocal_pow = np.sqrt(np.mean(spec[:, vocal_mask] ** 2, axis=1) + 1e-10)
    else:
        vocal_pow = rms
    if np.any(bass_mask):
        bass_pow = np.sqrt(np.mean(spec[:, bass_mask] ** 2, axis=1) + 1e-10)
    else:
        bass_pow = np.zeros_like(rms)

    vocal_ratio = vocal_pow / (vocal_pow + bass_pow * 0.85 + 1e-8)
    vocal_weight = np.clip(vocal_ratio * 1.45, 0.35, 1.30)

    # Detección de cadencia tipo risa / emoción vocal por micro-pulsos dentro del bloque
    sub_n = 4
    sub_step = step // sub_n
    if sub_step >= 16:
        sub_blocks = blocks[:, : sub_n * sub_step].reshape(total_bins, sub_n, sub_step)
        sub_rms = np.sqrt(np.mean(sub_blocks * sub_blocks, axis=2) + 1e-10)
        pulse_mod = np.max(sub_rms, axis=1) / (np.median(sub_rms, axis=1) + 1e-7)
    else:
        pulse_mod = np.ones(total_bins, dtype=np.float32)

    # Normalización robusta con percentiles para no depender del volumen base del micrófono
    p10 = float(np.percentile(rms, 10))
    p95 = float(np.percentile(rms, 95))
    span = max(1e-4, p95 - p10)
    raw_norm = np.clip((rms - p10) / span, 0.0, 1.5)
    norm_energy = np.clip(raw_norm * vocal_weight, 0.0, 1.5)

    laugh_vocal = np.clip(raw_norm * vocal_ratio * np.clip((pulse_mod - 1.15) * 0.9, 0.2, 1.6), 0.0, 1.5)

    # Contraste contra mediana móvil de ~6 segundos previos (detecta gritos/reacciones tras silencio)
    win = max(4, int(6.0 / bin_sec))
    burst = np.zeros_like(norm_energy)
    for i in range(len(norm_energy)):
        start_i = max(0, i - win)
        baseline = float(np.median(norm_energy[start_i:i + 1]))
        burst[i] = max(0.0, float(norm_energy[i]) - baseline)

    return norm_energy, burst, laugh_vocal


def _compute_audio_energy(wav_path: Path, bin_sec: float = 0.5) -> tuple[np.ndarray, np.ndarray]:
    """Compatibilidad con llamadores existentes: devuelve (norm_energy, burst)."""
    norm_e, burst, _ = _compute_audio_features(wav_path, bin_sec=bin_sec)
    return norm_e, burst


def diarizar_segmentos_por_voz(
    wav_path: Path,
    segmentos: list[dict[str, Any]],
    offset_seg: float = 0.0,
    max_speakers: int = 4,
) -> int:
    """Agrupa segmentos de voz por huella acústica (pitch F0 + timbre espectral en banda vocal, sin dependencias externas).
    Asigna `seg['speaker']` (0..max_speakers-1) y devuelve el número de voces distintas detectadas (1..max_speakers)."""
    if not segmentos or not wav_path.is_file():
        return 1
    try:
        with wave.open(str(wav_path), "rb") as wf:
            sr = wf.getframerate() or 16000
            raw = wf.readframes(wf.getnframes())
    except Exception:
        return 1

    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if len(samples) < sr * 0.2:
        for seg in segmentos:
            seg.setdefault("speaker", 0)
        return 1

    win_n = max(128, int(0.025 * sr))
    hop_n = max(64, int(0.0125 * sr))
    freqs = np.fft.rfftfreq(win_n, d=1.0 / float(sr))
    band_edges = np.geomspace(120.0, 3800.0, 11)
    band_masks = [(freqs >= band_edges[b]) & (freqs < band_edges[b + 1]) for b in range(10)]
    hamm = np.hamming(win_n).astype(np.float32)
    lag_min = max(10, int(sr / 380.0))
    lag_max = min(win_n - 10, int(sr / 75.0))

    seg_indices: list[int] = []
    feats: list[np.ndarray] = []

    for idx, seg in enumerate(segmentos):
        s_rel = float(seg.get("start", 0.0)) - offset_seg
        e_rel = float(seg.get("end", s_rel + 0.3)) - offset_seg
        i0 = max(0, int(s_rel * sr))
        i1 = min(len(samples), int(e_rel * sr))
        chunk = samples[i0:i1]
        if len(chunk) < win_n:
            continue

        # Extraer frames con voz activa
        n_frames = 1 + (len(chunk) - win_n) // hop_n
        if n_frames <= 0:
            continue
        frames = np.lib.stride_tricks.sliding_window_view(chunk, win_n)[::hop_n][:n_frames]
        f_rms = np.sqrt(np.mean(frames * frames, axis=1) + 1e-10)
        thr = max(1e-4, float(np.median(f_rms)) * 0.45)
        voiced = frames[f_rms >= thr]
        if len(voiced) == 0:
            continue

        # Timbre espectral logarítmico en 10 bandas (120..3800 Hz)
        spec = np.abs(np.fft.rfft(voiced * hamm, axis=1))
        bands = np.array([
            np.mean(spec[:, m] ** 2, axis=1) if np.any(m) else np.ones(len(voiced), dtype=np.float32)
            for m in band_masks
        ])  # (10, n_voiced)
        log_timbre = np.mean(np.log1p(bands * 1e4), axis=1).astype(np.float32)
        log_timbre -= float(np.mean(log_timbre))
        t_norm = float(np.linalg.norm(log_timbre))
        if t_norm > 1e-6:
            log_timbre /= t_norm

        # Estimar mediana de F0 por autocorrelación en frames sonoros
        f0_vals: list[float] = []
        for vf in voiced[:24]:
            v0 = vf - float(np.mean(vf))
            ac = np.correlate(v0, v0, mode="full")[len(v0) - 1 :]
            if ac[0] <= 1e-8 or lag_max <= lag_min:
                continue
            sub = ac[lag_min:lag_max] / ac[0]
            pk = int(np.argmax(sub))
            if float(sub[pk]) >= 0.32:
                f0_vals.append(float(sr) / float(lag_min + pk))
        log_f0 = math.log2(max(75.0, min(380.0, float(np.median(f0_vals)) if f0_vals else 160.0)) / 160.0)

        vec = np.concatenate(([log_f0 * 1.15], log_timbre * 1.0)).astype(np.float32)
        v_norm = float(np.linalg.norm(vec))
        if v_norm > 1e-6:
            vec /= v_norm
        seg_indices.append(idx)
        feats.append(vec)

    if len(feats) < 2:
        for seg in segmentos:
            seg["speaker"] = 0
        return 1

    F = np.stack(feats, axis=0)
    # Clustering secuencial por similitud coseno (crea nueva voz solo si difiere claramente)
    dist_threshold = 0.16
    centroids: list[np.ndarray] = [F[0].copy()]
    labels = [0] * len(F)
    for k, vec in enumerate(F):
        sims = [float(np.dot(vec, c)) for c in centroids]
        best_c = int(np.argmax(sims))
        dist = 1.0 - sims[best_c]
        if dist > dist_threshold and len(centroids) < max(1, int(max_speakers)):
            centroids.append(vec.copy())
            labels[k] = len(centroids) - 1
        else:
            labels[k] = best_c

    # Refinamiento K-means coseno (4 iteraciones) y fusión de centroides muy próximos
    C = np.stack(centroids, axis=0)
    for _ in range(4):
        sim_mat = F @ C.T
        labels = [int(x) for x in np.argmax(sim_mat, axis=1)]
        for c_id in range(len(C)):
            members = F[np.array(labels) == c_id]
            if len(members) > 0:
                m = np.mean(members, axis=0)
                nrm = float(np.linalg.norm(m))
                C[c_id] = m / nrm if nrm > 1e-6 else m

    # Re-numerar voces en orden de primera aparición (0 = primera voz)
    remap: dict[int, int] = {}
    for seg in segmentos:
        seg["speaker"] = 0
    for feat_i, seg_i in enumerate(seg_indices):
        raw_lbl = labels[feat_i]
        if raw_lbl not in remap:
            remap[raw_lbl] = len(remap)
        segmentos[seg_i]["speaker"] = remap[raw_lbl]

    # Propagar a segmentos muy cortos omitidos según el vecino más cercano
    for idx, seg in enumerate(segmentos):
        if idx not in seg_indices and seg_indices:
            nearest = min(seg_indices, key=lambda si: abs(float(segmentos[si]["start"]) - float(seg.get("start", 0.0))))
            seg["speaker"] = segmentos[nearest]["speaker"]

    return max(1, len(remap))


def _compute_visual_signals(
    video_path: Path,
    duration: float,
    bin_sec: float = 1.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Calcula curvas de acción visual y probabilidad de pantalla estática/carga/lobby (ignorando webcam en esquina)."""
    n_bins = max(1, int(math.ceil(max(1.0, float(duration or 1.0)) / bin_sec)))
    activity = np.zeros(n_bins, dtype=np.float32)
    non_gameplay = np.zeros(n_bins, dtype=np.float32)

    raw_h, raw_w = 54, 96
    frame_bytes = raw_h * raw_w
    pts: list[float] = []
    frames: np.ndarray | None = None

    try:
        proc = subprocess.run(
            [
                "ffmpeg",
                "-skip_frame", "nokey",
                "-i", str(video_path),
                "-vf", f"scale={raw_w}:{raw_h},format=gray,showinfo",
                "-fps_mode", "vfr",
                "-an",
                "-f", "rawvideo",
                "-pix_fmt", "gray",
                "pipe:1",
            ],
            capture_output=True,
            timeout=110,
        )
        err_txt = proc.stderr.decode("utf-8", errors="ignore")
        pts = [
            float(m.group(1))
            for line in err_txt.splitlines()
            if "pts_time:" in line
            for m in [re.search(r"pts_time:([0-9]+(?:\.[0-9]+)?)", line)]
            if m
        ]
        n_raw = len(proc.stdout) // frame_bytes
        n_use = min(len(pts), n_raw)
        if n_use >= 2:
            pts = pts[:n_use]
            frames = np.frombuffer(proc.stdout[: n_use * frame_bytes], dtype=np.uint8).reshape(n_use, raw_h, raw_w)
    except Exception:
        frames = None

    # Fallback para clips cortos o videos con muy pocos keyframes
    if frames is None or len(pts) < max(3, int(max(1.0, duration) / 8.0)):
        try:
            proc2 = subprocess.run(
                [
                    "ffmpeg",
                    "-i", str(video_path),
                    "-vf", f"fps=0.5,scale={raw_w}:{raw_h},format=gray",
                    "-an",
                    "-f", "rawvideo",
                    "-pix_fmt", "gray",
                    "pipe:1",
                ],
                capture_output=True,
                timeout=60,
            )
            n_raw2 = len(proc2.stdout) // frame_bytes
            if n_raw2 >= 2:
                pts = [i * 2.0 for i in range(n_raw2)]
                frames = np.frombuffer(proc2.stdout[: n_raw2 * frame_bytes], dtype=np.uint8).reshape(n_raw2, raw_h, raw_w)
        except Exception:
            pass

    if frames is None or len(pts) < 2:
        return activity, non_gameplay

    raw_static = np.zeros(n_bins, dtype=np.float32)
    f_float = frames.astype(np.float32)

    for k in range(1, len(pts)):
        diff = np.abs(f_float[k] - f_float[k - 1])
        # Cuadrícula espacial 3x4 (12 bloques de 18x24): usar percentiles 67%-75% (bloques 8 y 9)
        # Ignora webcam + spinner/animación menor (1-3 bloques) mientras detecta gameplay activo (>=4 bloques)
        tile_mads = np.sort(diff.reshape(3, 18, 4, 24).mean(axis=(1, 3)).ravel())
        bg_motion = float(0.6 * tile_mads[8] + 0.4 * tile_mads[9])
        global_mad = float(np.mean(tile_mads))
        dt = max(0.5, pts[k] - pts[k - 1])
        bg_rate = bg_motion / max(0.85, min(2.5, dt * 0.6))

        if global_mad >= 16.0 or bg_rate >= 11.0:
            act_val = 1.0
        elif global_mad >= 9.0 or bg_rate >= 6.5:
            act_val = 0.55
        else:
            act_val = 0.0

        if bg_rate <= 2.3:
            stat_val = 1.0
        elif bg_rate < 4.2:
            stat_val = float((4.2 - bg_rate) / 1.9)
        else:
            stat_val = 0.0

        i0 = min(n_bins - 1, max(0, int(pts[k - 1] / bin_sec)))
        i1 = min(n_bins - 1, max(i0, int(pts[k] / bin_sec)))
        for idx in range(i0, i1 + 1):
            if act_val > activity[idx]:
                activity[idx] = act_val
            if stat_val > raw_static[idx]:
                raw_static[idx] = stat_val

    if np.max(activity) > 0:
        nz = activity[activity > 0]
        activity = np.clip(activity / max(1.0, float(np.percentile(nz, 90))), 0.0, 1.5)

    # Detectar mesetas sostenidas (>=14s de fondo de juego estático -> menú/pantalla de carga/lobby)
    if n_bins >= 10:
        win = min(n_bins, 14)
        kernel = np.ones(win, dtype=np.float32)
        counts = np.maximum(1.0, np.convolve(np.ones(n_bins, dtype=np.float32), kernel, mode="same"))
        plateau = np.convolve(raw_static, kernel, mode="same") / counts
        for idx in range(n_bins):
            if plateau[idx] >= 0.70 and activity[idx] < 0.75:
                non_gameplay[idx] = float(np.clip((plateau[idx] - 0.48) * 2.0, 0.0, 1.0))

    return activity, non_gameplay


def _compute_visual_activity(video_path: Path, duration: float, bin_sec: float = 1.0) -> np.ndarray:
    """Detecta cambios visuales bruscos usando solo keyframes para mantenerse muy rápido en VODs largos."""
    activity, _ = _compute_visual_signals(video_path, duration, bin_sec=bin_sec)
    return activity


def _fmt_mmss(sec: float) -> str:
    s = max(0, int(sec))
    if s >= 3600:
        return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}"
    return f"{s // 60:02d}:{s % 60:02d}"


def _transcribe_via_cloud_asr(
    wav_path: Path,
    backend: str,
    api_key: str,
    idioma: str = "es",
    model_name: str = "",
) -> list[dict[str, Any]]:
    """Transcripción rápida vía Groq / OpenAI Whisper API para VPS CPU sin descargar CPU local."""
    endpoint = (
        "https://api.groq.com/openai/v1/audio/transcriptions"
        if backend == "groq" else
        "https://api.openai.com/v1/audio/transcriptions"
    )
    mdl = model_name or ("whisper-large-v3-turbo" if backend == "groq" else "whisper-1")
    boundary = f"----ClipsBotASR{secrets.token_hex(8)}"
    parts: list[bytes] = []

    def _add_field(name: str, value: str) -> None:
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode("utf-8"))

    _add_field("model", mdl)
    _add_field("response_format", "verbose_json")
    _add_field("timestamp_granularities[]", "word")
    _add_field("timestamp_granularities[]", "segment")
    if idioma and idioma != "auto":
        _add_field("language", idioma)

    audio_bytes = wav_path.read_bytes()
    parts.append(
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{wav_path.name}\"\r\n"
        f"Content-Type: audio/wav\r\n\r\n".encode("utf-8") + audio_bytes + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(parts)

    req = urllib.request.Request(
        endpoint,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=240) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    all_words = data.get("words") or []
    out: list[dict[str, Any]] = []
    for seg in (data.get("segments") or []):
        ss = max(0.0, float(seg.get("start", 0.0)))
        ee = max(ss + 0.25, float(seg.get("end", ss + 0.5)))
        txt = " ".join(str(seg.get("text") or "").split())
        if not txt:
            continue
        seg_words = [
            {
                "start": round(max(0.0, float(w.get("start", ss))), 3),
                "end": round(max(float(w.get("start", ss)) + 0.05, float(w.get("end", ee))), 3),
                "word": str(w.get("word") or "").strip(),
            }
            for w in all_words
            if float(w.get("start", -1.0)) >= ss - 0.12 and float(w.get("end", 999999.0)) <= ee + 0.12 and str(w.get("word") or "").strip()
        ]
        out.append({"id": len(out), "start": round(ss, 3), "end": round(ee, 3), "text": txt, "words": seg_words})
    return out


def _transcribe_full_video(
    wav_path: Path,
    duration: float,
    idioma: str = "es",
    whisper_size: str = "small",
    on_progress: Callable[[str, int], None] | None = None,
) -> tuple[list[dict[str, Any]], str]:
    asr_backend = str(os.environ.get("ASR_BACKEND") or "auto").strip().lower()
    asr_key = str(os.environ.get("ASR_API_KEY") or "").strip()
    if asr_backend in ("groq", "openai") and asr_key:
        try:
            if on_progress:
                on_progress(f"Transcribiendo vía API {asr_backend.upper()}...", 48)
            cloud_segs = _transcribe_via_cloud_asr(
                wav_path,
                asr_backend,
                asr_key,
                idioma=idioma,
                model_name=str(os.environ.get("ASR_MODEL") or "").strip(),
            )
            if cloud_segs:
                return cloud_segs, f"api/{asr_backend}"
        except Exception as e:
            print(f"[detector_viral] Fallback a Whisper local porque falló ASR {asr_backend}: {e}")

    registrar_cuda_dlls()
    device_used = "cuda/float16"
    cpu_threads = max(1, min(8, int(os.environ.get("WHISPER_CPU_THREADS") or "2")))
    force_cpu = str(os.environ.get("CLIPSBOT_FORCE_CPU") or "").strip().lower() in ("1", "true", "yes")
    vad_params = {
        "min_silence_duration_ms": 450,
        "speech_pad_ms": 120,
    }
    lang_arg = None if not idioma or idioma == "auto" else idioma

    def _consumir_segmentos(gen, etiqueta_disp: str) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        dur_ref = max(1.0, float(duration))
        for seg in gen:
            words_out: list[dict[str, Any]] = []
            for w in (getattr(seg, "words", None) or []):
                w_txt = (w.word or "").strip()
                if not w_txt:
                    continue
                ws = max(0.0, float(w.start))
                we = max(ws + 0.06, float(w.end))
                words_out.append({
                    "start": round(ws, 3),
                    "end": round(we, 3),
                    "word": w_txt,
                })

            text_clean = " ".join(w["word"] for w in words_out).strip() if words_out else " ".join((seg.text or "").split())
            if not text_clean:
                continue
            seg_start = words_out[0]["start"] if words_out else max(0.0, float(seg.start))
            seg_end = words_out[-1]["end"] if words_out else max(seg_start + 0.25, float(seg.end))
            out.append({
                "id": len(out),
                "start": round(seg_start, 3),
                "end": round(seg_end, 3),
                "text": text_clean,
                "words": words_out,
            })
            if on_progress and (len(out) == 1 or len(out) % 10 == 0):
                ratio = min(1.0, seg_end / dur_ref)
                pct = 45 + int(round(ratio * 26))
                on_progress(
                    f"Transcribiendo ({etiqueta_disp}) {_fmt_mmss(seg_end)} / {_fmt_mmss(dur_ref)} ({len(out)} frases)...",
                    pct,
                )
        return out

    model = None
    cuda_error = ""
    if force_cpu:
        device_used = "cpu/int8"
        if on_progress:
            on_progress(f"Transcribiendo en modo CPU ({cpu_threads} hilos)...", 45)
        model = WhisperModel(whisper_size, device="cpu", compute_type="int8", cpu_threads=cpu_threads)
    else:
        try:
            model = WhisperModel(whisper_size, device="cuda", compute_type="float16")
        except Exception as e:
            cuda_error = str(e)
            device_used = "cpu/int8"
            if on_progress:
                on_progress(f"CUDA no disponible ({cuda_error[:80]}), usando CPU/int8...", 45)
            model = WhisperModel(whisper_size, device="cpu", compute_type="int8", cpu_threads=cpu_threads)

    transcript: list[dict[str, Any]] = []
    try:
        if device_used.startswith("cuda"):
            try:
                if on_progress:
                    on_progress(f"Transcribiendo con Whisper {whisper_size} en GPU (CUDA)...", 45)
                segments_gen, _ = model.transcribe(
                    str(wav_path),
                    language=lang_arg,
                    vad_filter=True,
                    vad_parameters=vad_params,
                    word_timestamps=True,
                )
                transcript = _consumir_segmentos(segments_gen, "GPU/CUDA")
                return transcript, device_used
            except Exception as e:
                cuda_error = str(e)
                print(f"[detector_viral] Fallback a CPU porque CUDA falló en inferencia: {cuda_error}")
                del model
                gc.collect()
                device_used = "cpu/int8"
                if on_progress:
                    on_progress(f"Aviso: CUDA falló ({cuda_error[:70]}). Cambiando a CPU/int8...", 45)
                model = WhisperModel(whisper_size, device="cpu", compute_type="int8", cpu_threads=cpu_threads)

        segments_gen, _ = model.transcribe(
            str(wav_path),
            language=lang_arg,
            vad_filter=True,
            vad_parameters=vad_params,
            word_timestamps=True,
        )
        transcript = _consumir_segmentos(segments_gen, "CPU/int8")
    finally:
        if model is not None:
            del model
        gc.collect()

    return transcript, device_used


def _score_timeline(
    duration: float,
    norm_energy: np.ndarray,
    burst: np.ndarray,
    visual: np.ndarray,
    transcript: list[dict[str, Any]],
    profile_jargon: list[str] | None = None,
    high_stakes_terms: list[str] | None = None,
    vocal_sig: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Construye curvas por segundo (0..duration) de energía vocal, ritmo verbal, jerga/risa y visual."""
    n_sec = max(1, int(math.ceil(duration)))
    audio_curve = np.zeros(n_sec, dtype=np.float32)
    speech_curve = np.zeros(n_sec, dtype=np.float32)
    hype_curve = np.zeros(n_sec, dtype=np.float32)
    visual_curve = np.zeros(n_sec, dtype=np.float32)

    jargon_l = [k.lower() for k in (profile_jargon or []) if k]
    stakes_l = [k.lower() for k in (high_stakes_terms or []) if k]

    # Remuestrear energía y firma vocal de 0.5s a 1.0s tomando el máximo por segundo
    for s in range(n_sec):
        b0 = min(len(norm_energy) - 1, s * 2)
        b1 = min(len(norm_energy) - 1, s * 2 + 1)
        e_val = max(float(norm_energy[b0]), float(norm_energy[b1]))
        b_val = max(float(burst[b0]), float(burst[b1]))
        v_val = 0.0
        if vocal_sig is not None and len(vocal_sig) > 0:
            vb0 = min(len(vocal_sig) - 1, s * 2)
            vb1 = min(len(vocal_sig) - 1, s * 2 + 1)
            v_val = max(float(vocal_sig[vb0]), float(vocal_sig[vb1]))
        audio_curve[s] = min(1.5, e_val * 0.58 + b_val * 0.85 + v_val * 0.25)
        if v_val >= 0.65:
            hype_curve[s] = max(hype_curve[s], min(0.55, v_val * 0.45))
        if s < len(visual):
            visual_curve[s] = float(visual[s])

    for seg in transcript:
        text = seg["text"]
        lower = text.lower()
        s_idx = min(n_sec - 1, max(0, int(seg["start"])))
        e_idx = min(n_sec - 1, max(s_idx, int(seg["end"])))
        seg_dur = max(0.3, float(seg["end"]) - float(seg["start"]))
        n_words = max(1, len(seg.get("words") or text.split()))
        wps = n_words / seg_dur  # palabras por segundo (diálogo rápido / amigos hablando)

        speech_boost = min(1.3, wps / 3.2)
        hype_bonus = 0.0
        if "!" in text or "¡" in text:
            hype_bonus += 0.45
        if "?" in text or "¿" in text:
            hype_bonus += 0.2
        if re.search(r"(ja){2,}|(ha){2,}", lower):
            hype_bonus += 0.5
        kw_hits = sum(1 for kw in GAMING_HYPE_KEYWORDS if kw in lower)
        hype_bonus += min(0.8, kw_hits * 0.28)
        if any(ph in lower for ph in CLIP_TRIGGER_PHRASES):
            hype_bonus += 0.85
        if stakes_l and any(sk in lower for sk in stakes_l):
            hype_bonus += 0.50
        elif jargon_l and any(jg in lower for jg in jargon_l):
            hype_bonus += 0.25

        for idx in range(s_idx, e_idx + 1):
            speech_curve[idx] = max(speech_curve[idx], speech_boost)
            hype_curve[idx] = max(hype_curve[idx], hype_bonus)

    return audio_curve, speech_curve, hype_curve, visual_curve


def _es_intro_debil(texto: str) -> bool:
    low = (texto or "").lower().strip()
    return any(p in low for p in WEAK_INTRO_PHRASES)


def _snap_window_to_transcript(
    center_t: float,
    duration: float,
    transcript: list[dict[str, Any]],
    audio_curve: np.ndarray,
    min_dur: int,
    target_dur: int,
    max_dur: int,
    high_stakes_terms: list[str] | tuple[str, ...] | None = None,
) -> tuple[int, int]:
    """Construye una mini-historia Setup -> Tensión -> Payoff (~60s hacia atrás desde palabras/jugadas clave)."""
    eff_min = min(min_dur, max(10, int(duration)))
    eff_target = min(max_dur, max(eff_min, target_dur))
    stakes_l = tuple(str(x).lower() for x in (high_stakes_terms or ()) if x)

    # Si el pico coincide con pedido de clip ("¿lo grabaste?", "clip") o jugada/término de alto riesgo, retroceder ~60s
    near_trigger = any(
        abs(float(seg.get("start", 0)) - center_t) <= 8.0
        and any(ph in str(seg.get("text", "")).lower() for ph in CLIP_TRIGGER_PHRASES)
        for seg in transcript
    )
    near_stakes = bool(stakes_l) and any(
        abs(float(seg.get("start", 0)) - center_t) <= 8.0
        and any(sk in str(seg.get("text", "")).lower() for sk in stakes_l)
        for seg in transcript
    )
    if near_trigger or near_stakes:
        tail_buf = 8.0
        retro_lead = min(60.0, max(float(eff_min) * 0.80, float(max_dur) - tail_buf))
        raw_start = max(0.0, center_t - retro_lead)
        raw_end = min(duration, center_t + tail_buf)
        if raw_end - raw_start < eff_target and raw_start > 0:
            raw_start = max(0.0, raw_end - min(float(max_dur), max(float(eff_target), retro_lead + tail_buf)))
    else:
        raw_start = max(0.0, center_t - eff_target * 0.65)
        raw_end = min(duration, raw_start + eff_target)
        if raw_end - raw_start < eff_target and raw_start > 0:
            raw_start = max(0.0, raw_end - eff_target)

    if transcript:
        # Buscar inicio con gancho inmediato (evitando saludos/intros débiles y silencios muertos)
        best_start = raw_start
        best_score = -999.0
        for seg in transcript:
            d = seg["start"] - raw_start
            if -8.0 <= d <= 12.0:
                score = 10.0 - abs(d) * 0.7
                low = seg["text"].lower()
                if _es_intro_debil(low):
                    score -= 18.0
                if any(kw in low for kw in GAMING_HYPE_KEYWORDS) or "?" in seg["text"] or "!" in seg["text"]:
                    score += 6.0
                if score > best_score:
                    best_score = score
                    best_start = max(0.0, seg["start"] - 0.25)

        # Buscar cierre natural tras el payoff dentro de [best_start + eff_min, best_start + max_dur]
        target_span = min(float(max_dur), max(float(eff_target), (center_t + 6.0) - best_start))
        best_end = min(duration, best_start + target_span)
        best_end_score = 999.0
        for seg in transcript:
            cand_end = min(duration, seg["end"] + 0.5)
            span = cand_end - best_start
            if eff_min <= span <= max_dur and cand_end >= center_t + 4.0:
                dist = abs(span - target_span)
                if dist < best_end_score:
                    best_end_score = dist
                    best_end = cand_end

        start_s = int(round(best_start))
        end_s = int(round(best_end))
    else:
        start_s = int(round(raw_start))
        end_s = int(round(raw_end))

    max_int = max(1, int(math.floor(duration)))
    start_s = max(0, min(start_s, max(0, max_int - eff_min)))
    end_s = max(start_s + eff_min, min(max_int, end_s))
    if end_s - start_s > max_dur:
        end_s = start_s + max_dur
    return start_s, end_s


def _classify_clip_heuristically(
    clip_segs: list[dict[str, Any]],
    tags: list[str],
    rank: int,
    story_context: dict[str, Any] | None = None,
    hud_events: list[dict[str, Any]] | None = None,
    preset_title: str = "",
) -> dict[str, Any]:
    excerpt = " ".join(seg["text"] for seg in clip_segs).strip()
    low = excerpt.lower()
    clip_type = "Reacción"
    for cname, pats in TYPE_PATTERNS:
        if any(p in low for p in pats):
            clip_type = cname
            break

    hook = clip_segs[0]["text"] if clip_segs else "Acción inmediata en pantalla"
    payoff = clip_segs[-1]["text"] if len(clip_segs) > 1 else hook
    narrative = f"Setup: {hook[:48]} -> Tensión/Clímax -> Payoff: {payoff[:48]}"

    vid = generate_vidiq_titles(
        excerpt=excerpt,
        clip_type=clip_type,
        tags=tags,
        story_context=story_context,
        hud_events=hud_events,
        llm_title=preset_title,
        rank=rank,
    )
    title = vid["title"]
    alt_title = vid["alt_title"]
    big_caption = (hook[:38] + ("..." if len(hook) > 38 else "")) if hook else title[:38]
    risk = "Bajo" if any(t in tags for t in ("Pico de audio", "Reacción / Hype")) else "Medio"
    priority_map = {
        "Clutch": "Skill / Clutch",
        "Fail": "Gracioso / Fail",
        "Rage": "Gracioso / Fail",
        "Troleo": "Gracioso / Fail",
        "Bug": "Sorpresa / Bug",
        "Secreto": "Sorpresa / Bug",
        "Reto": "Top Editar Primero",
        "Reacción": "Top Editar Primero",
    }
    return {
        "clip_type": clip_type,
        "hook": hook[:110],
        "end_line": payoff[:110],
        "narrative": narrative[:160],
        "title": title,
        "alt_title": alt_title,
        "title_score": vid["title_score"],
        "title_strategy": vid["title_strategy"],
        "big_caption": big_caption,
        "risk": risk,
        "priority_tag": priority_map.get(clip_type, "Top Editar Primero"),
    }


def _call_llm_json(prompt: str, llm_config: dict[str, Any], timeout: int = 90) -> dict[str, Any]:
    """Ejecuta una llamada JSON al LLM local (Ollama u OpenAI-compatible)."""
    base_url = str(llm_config.get("base_url", "http://127.0.0.1:11434")).strip().rstrip("/")
    provider = str(llm_config.get("provider", "ollama")).lower()
    model = str(llm_config.get("model", "qwen2.5:7b")).strip() or "qwen2.5:7b"

    if provider == "ollama":
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.35},
        }
        endpoint = f"{base_url}/api/chat"
    else:
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.35,
        }
        endpoint = f"{base_url}/v1/chat/completions"

    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = json.loads(resp.read().decode("utf-8", errors="ignore"))

    if provider == "ollama":
        content = ((raw.get("message") or {}).get("content") or "").strip()
    else:
        choices = raw.get("choices") or []
        content = (((choices[0].get("message") or {}).get("content")) if choices else "") or ""

    m = re.search(r"\{[\s\S]*\}", content)
    parsed = json.loads(m.group(0) if m else content)
    return parsed if isinstance(parsed, dict) else {}


def _evaluate_non_gameplay_penalty(
    excerpt: str,
    visual_static_ratio: float,
    stakes_terms: list[str] | tuple[str, ...] | None = None,
) -> tuple[float, bool, str]:
    """Evalúa si el fragmento transcurre en pantalla inicial/carga/lobby sin gameplay activo."""
    low = (excerpt or "").lower()
    st_r = max(0.0, min(1.0, float(visual_static_ratio or 0.0)))
    lobby_hits = sum(1 for kw in NON_GAMEPLAY_PHRASES if kw and kw in low)
    trigger_hits = sum(1 for kw in CLIP_TRIGGER_PHRASES if kw and kw in low)
    stakes_hits = sum(1 for kw in (stakes_terms or ()) if kw and kw in low)

    raw_pen = (
        st_r * 0.78
        + min(0.45, lobby_hits * 0.18)
        - min(0.35, trigger_hits * 0.25 + stakes_hits * 0.12)
    )
    penalty = round(max(0.0, min(1.0, raw_pen)), 3)
    is_non_gp = (st_r >= 0.58 and stakes_hits == 0 and trigger_hits == 0) or penalty >= 0.55
    reason = ""
    if is_non_gp:
        reason = "Pantalla de carga / lobby inicial" if lobby_hits > 0 else "Fondo de juego estático (menú/carga)"
    return penalty, is_non_gp, reason


_VISION_CAPABILITY_CACHE: dict[str, bool] = {}


def _is_vision_capable_model(llm_config: dict[str, Any] | None) -> bool:
    """Comprueba de forma rápida si el modelo LLM configurado soporta entrada de imágenes."""
    cfg = llm_config or {}
    if not cfg.get("enabled", True):
        return False
    model = str(cfg.get("model", "")).strip()
    base_url = str(cfg.get("base_url", "http://127.0.0.1:11434")).strip().rstrip("/")
    provider = str(cfg.get("provider", "ollama")).lower()
    key = f"{provider}|{base_url}|{model}"
    if key in _VISION_CAPABILITY_CACHE:
        return _VISION_CAPABILITY_CACHE[key]

    low_m = model.lower()
    vision_tokens = ("vision", "llava", "qwen2.5vl", "qwen2-vl", "qwen3-vl", "gemma3", "minicpm-v", "pixtral", "moondream", "gpt-4o", "gemini")
    capable = any(tok in low_m for tok in vision_tokens)
    if not capable and provider == "ollama" and model:
        try:
            req = urllib.request.Request(
                f"{base_url}/api/show",
                data=json.dumps({"name": model}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=2) as resp:
                info = json.loads(resp.read().decode("utf-8", errors="ignore"))
            caps = [str(c).lower() for c in (info.get("capabilities") or [])]
            if "vision" in caps:
                capable = True
        except Exception:
            capable = False
    _VISION_CAPABILITY_CACHE[key] = capable
    return capable


def _verify_screens_with_vision_llm(
    video_path: Path,
    windows: list[dict[str, Any]],
    profile_id: str,
    llm_config: dict[str, Any] | None,
) -> dict[str, str]:
    """Si hay un modelo de visión disponible, clasifica frames clave como active_gameplay vs loading_screen/lobby."""
    cfg = llm_config or {}
    if not video_path.is_file() or not windows or not _is_vision_capable_model(cfg):
        return {}

    base_url = str(cfg.get("base_url", "http://127.0.0.1:11434")).strip().rstrip("/")
    provider = str(cfg.get("provider", "ollama")).lower()
    model = str(cfg.get("model", "")).strip()
    ref_txt = build_loading_screens_reference_text(profile_id)
    out: dict[str, str] = {}

    for item in windows[:10]:
        wid = str(item.get("id") or item.get("cand_id") or "")
        if not wid:
            continue
        mid_t = max(0.0, (float(item.get("start", 0.0)) + float(item.get("end", 0.0))) * 0.5)
        try:
            proc = subprocess.run(
                [
                    "ffmpeg", "-ss", f"{mid_t:.2f}", "-i", str(video_path),
                    "-frames:v", "1", "-vf", "scale=320:180", "-f", "image2pipe", "-vcodec", "mjpeg", "pipe:1",
                ],
                capture_output=True,
                timeout=8,
            )
            if proc.returncode != 0 or len(proc.stdout) < 512:
                continue
            b64 = base64.b64encode(proc.stdout).decode("ascii")
            prompt = (
                f"{ref_txt}\n\n"
                "Observa esta captura de video (puede incluir webcam pequeña en una esquina). "
                "Clasifica la pantalla principal del juego en UNA categoría exacta: "
                "`active_gameplay` (partida en curso jugando en mapa/mundo), "
                "`loading_screen` (pantalla de carga, compilación de shaders o conectando), "
                "`main_menu` (menú inicial/título/opciones), o "
                "`lobby_queue` (lobby previo, selección de agente/personaje o buscando partida).\n"
                'Responde SOLO JSON: {"screen_type": "active_gameplay|loading_screen|main_menu|lobby_queue"}'
            )
            if provider == "ollama":
                payload = {
                    "model": model,
                    "messages": [{"role": "user", "content": prompt, "images": [b64]}],
                    "stream": False,
                    "format": "json",
                    "options": {"temperature": 0.1},
                }
                endpoint = f"{base_url}/api/chat"
            else:
                payload = {
                    "model": model,
                    "messages": [{
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                        ],
                    }],
                    "temperature": 0.1,
                }
                endpoint = f"{base_url}/v1/chat/completions"
            req = urllib.request.Request(
                endpoint,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=18) as resp:
                raw = json.loads(resp.read().decode("utf-8", errors="ignore"))
            content = ((raw.get("message") or {}).get("content") or "") if provider == "ollama" else (
                (((raw.get("choices") or [{}])[0].get("message") or {}).get("content")) or ""
            )
            m = re.search(r"\{[\s\S]*\}", content)
            parsed = json.loads(m.group(0) if m else content)
            st = str(parsed.get("screen_type") or "").strip().lower()
            if st in ("active_gameplay", "loading_screen", "main_menu", "lobby_queue"):
                out[wid] = st
        except Exception:
            continue
    return out


def _infer_game_and_mode(text_blob: str, preferred_profile_id: str = "auto") -> dict[str, Any]:
    """Detecta o aplica el perfil almacenado de juego y modalidad (Minecraft Hardcore/Survival, BR, 5v5, SCUM, Palworld)."""
    return detect_game_profile(text_blob, preferred_profile_id=preferred_profile_id)


def _collect_act_digest(
    transcript: list[dict[str, Any]],
    start_s: float,
    end_s: float,
    max_chars: int = 1200,
) -> str:
    """Resume cronológicamente las frases de un tramo para contexto narrativo."""
    lines: list[str] = []
    acc = 0
    for seg in transcript:
        ss = float(seg.get("start", 0.0))
        ee = float(seg.get("end", 0.0))
        if ee < start_s or ss > end_s:
            continue
        txt = str(seg.get("text") or "").strip()
        if not txt:
            continue
        line = f"[{_fmt_mmss(ss)}] {txt}"
        if acc + len(line) > max_chars:
            break
        lines.append(line)
        acc += len(line) + 1
    return "\n".join(lines)


def analyze_video_narrative_context(
    transcript: list[dict[str, Any]],
    duration: float,
    video_name: str = "",
    llm_config: dict[str, Any] | None = None,
    user_hint: str = "",
    game_profile_id: str = "auto",
) -> dict[str, Any]:
    """Identifica juego, perfil almacenado de reglas y arco narrativo (Inicio -> Desarrollo -> Desenlace)."""
    dur = max(10.0, float(duration or 0.0))
    t_early_end = min(dur * 0.22, max(90.0, dur * 0.16))
    t_late_start = max(t_early_end + 10.0, dur * 0.80)

    digest_inicio = _collect_act_digest(transcript, 0.0, t_early_end, max_chars=1100)
    digest_mid = _collect_act_digest(transcript, t_early_end, t_late_start, max_chars=1100)
    digest_fin = _collect_act_digest(transcript, t_late_start, dur, max_chars=1100)

    combined_text = f"{video_name} {user_hint} {digest_inicio} {digest_mid} {digest_fin}"
    inferred = _infer_game_and_mode(combined_text, preferred_profile_id=game_profile_id)

    # Combinar palabras clave de historia + jerga del perfil detectado + disparadores de clip
    low_all = combined_text.lower()
    jargon_tuple = tuple(inferred.get("jargon_keywords") or ())
    stakes_tuple = tuple(inferred.get("high_stakes_terms") or ())
    ctx_kws = [
        kw for kw in (PREMISE_KEYWORDS + ENDING_KEYWORDS + CLIP_TRIGGER_PHRASES + stakes_tuple + jargon_tuple)
        if kw in low_all
    ]
    for st in stakes_tuple:
        if st not in ctx_kws:
            ctx_kws.append(st)
    if user_hint:
        for tok in re.findall(r"[a-zA-ZáéíóúñÁÉÍÓÚÑ0-9]{4,}", user_hint.lower()):
            if tok not in ctx_kws:
                ctx_kws.append(tok)

    # Resumen determinista por defecto (si no hay LLM)
    premise_txt = user_hint.strip() if user_hint.strip() else ""
    if not premise_txt:
        first_lines = [s["text"].strip() for s in transcript if float(s.get("start", 0)) <= t_early_end and len(s.get("text", "").strip()) >= 8]
        premise_txt = " ".join(first_lines[:3])[:220] if first_lines else f"Inicio de {inferred['game']} ({inferred['mode']})."
    mid_lines = [s["text"].strip() for s in transcript if t_early_end < float(s.get("start", 0)) < t_late_start and any(kw in s.get("text", "").lower() for kw in GAMING_HYPE_KEYWORDS)]
    dev_txt = " / ".join(mid_lines[:3])[:220] if mid_lines else "Momentos clave de progreso, acción y reacciones del desarrollo."
    end_lines = [s["text"].strip() for s in transcript if float(s.get("end", 0)) >= t_late_start and len(s.get("text", "").strip()) >= 6]
    ending_txt = " ".join(end_lines[-3:])[:220] if end_lines else "Resolución y cierre final de la partida o reto."

    result: dict[str, Any] = {
        "profile_id": inferred.get("profile_id", "generic"),
        "game": inferred["game"],
        "genre": inferred["genre"],
        "mode": inferred["mode"],
        "rules_summary": inferred.get("rules_summary", ""),
        "lookback_sec": 60,
        "lookback_rule": inferred.get("lookback_rule", "Capturar ~60 segundos hacia atrás desde cada jugada, pantalla HUD o palabra clave."),
        "high_stakes_terms": list(stakes_tuple),
        "jargon_keywords": list(jargon_tuple),
        "premise": premise_txt,
        "development": dev_txt,
        "ending": ending_txt,
        "context_keywords": list(dict.fromkeys(ctx_kws))[:36],
        "user_hint": user_hint.strip(),
        "llm_refined": False,
    }

    cfg = llm_config or {}
    if cfg.get("enabled", True) and (transcript or user_hint.strip()):
        recap_prompt = str(cfg.get("recap_prompt") or DEFAULT_RECAP_PROMPT).strip()
        prompt = (
            f"{recap_prompt}\n\n"
            f"CONOCIMIENTO DEL MODO DETECTADO ({inferred['game']} · {inferred['mode']}):\n"
            f"{inferred.get('rules_summary', '')}\n\n"
            f"Archivo de video: {video_name}\n"
            f"Duración total: {_fmt_mmss(dur)}\n"
            + (f"Nota/Contexto del creador: {user_hint.strip()}\n" if user_hint.strip() else "")
            + "\nEXTRACTOS DEL TRANSCRIPT:\n"
            f"[INICIO 00:00..{_fmt_mmss(t_early_end)}]\n{digest_inicio or '(sin diálogo)'}\n\n"
            f"[DESARROLLO {_fmt_mmss(t_early_end)}..{_fmt_mmss(t_late_start)}]\n{digest_mid or '(sin diálogo)'}\n\n"
            f"[DESENLACE / FINAL {_fmt_mmss(t_late_start)}..{_fmt_mmss(dur)}]\n{digest_fin or '(sin diálogo)'}\n\n"
            "Devuelve EXCLUSIVAMENTE un JSON válido con:\n"
            '{"game": "Minecraft|Valorant|CS:GO / CS2|Fortnite|Warzone|Apex Legends|SCUM|Palworld|Otro", '
            '"genre": "Survival|Shooter Battle Royale|Shooter Competitivo / Duelo por Equipos|Gameplay", '
            '"mode": "modalidad exacta (ej. Survival Hardcore 1 Vida / Battle Royale / 5v5 Competitivo)", '
            '"premise": "de qué trata el video/reto en 1-2 frases", '
            '"development": "qué pasa en el desarrollo en 1-2 frases", '
            '"ending": "cómo termina el video o reto en 1-2 frases", '
            '"context_keywords": ["palabra1", "palabra2", "palabra3"]}'
        )
        try:
            parsed = _call_llm_json(prompt, cfg, timeout=40)
            for k in ("game", "genre", "mode", "premise", "development", "ending"):
                val = str(parsed.get(k) or "").strip()
                if val:
                    result[k] = val[:240]
            if isinstance(parsed.get("context_keywords"), list):
                extra = [str(x).strip().lower() for x in parsed["context_keywords"] if str(x).strip()]
                result["context_keywords"] = list(dict.fromkeys(extra + result["context_keywords"]))[:40]
            result["llm_refined"] = True
        except Exception:
            pass

    return result


def _overlaps_window_list(s_t: float, e_t: float, windows: list[tuple[int, int, float]]) -> bool:
    for prev_s, prev_e, _ in windows:
        inter = max(0.0, min(e_t, float(prev_e)) - max(s_t, float(prev_s)))
        shortest = max(1.0, min(e_t - s_t, float(prev_e) - float(prev_s)))
        if inter / shortest > 0.25 or abs(s_t - prev_s) < 15:
            return True
    return False


def _overlap_ratio_with_ranges(s_t: float, e_t: float, ranges: list[tuple[float, float]]) -> float:
    """Devuelve la proporción máxima (0..1) de solapamiento con una lista de rangos excluidos."""
    if not ranges:
        return 0.0
    best = 0.0
    seg_len = max(1.0, float(e_t) - float(s_t))
    for rs, re_t in ranges:
        inter = max(0.0, min(float(e_t), float(re_t)) - max(float(s_t), float(rs)))
        if inter <= 0.0:
            continue
        r1 = inter / seg_len
        r2 = inter / max(1.0, float(re_t) - float(rs))
        best = max(best, r1, r2)
    return min(1.0, best)


def _parse_user_clip_exclusions(
    hint_text: str,
    project_clips: list[dict[str, Any]],
    explicit_mode: str = "auto",
) -> dict[str, Any]:
    """Interpreta instrucciones del cuadro Contexto (ej. 'no uses los clips ya generados') y construye rangos a evitar."""
    txt = str(hint_text or "").strip().lower()
    mode = str(explicit_mode or "auto").strip().lower()

    avoid_all_rx = re.compile(
        r"(no\s+us[ae]r?|no\s+incluy\w*|sin\s+usar|evit[ae]r?|excluy\w*|omite|omitir|descarta\w*|no\s+repit\w*)\s+"
        r"(?:los\s+|esos\s+|ning[uú]n\s+)?(?:mismos\s+)?(clips?|fragmentos?|momentos?)"
        r"|momentos?\s+(?:nuevos|diferentes|distintos|frescos)"
        r"|clips?\s+(?:nuevos|diferentes|distintos)"
        r"|otros?\s+momentos?"
        r"|primera\s+sesi[oó]n"
        r"|sin\s+repetir\s+(?:los\s+)?clips?"
        r"|exclude\s+(?:existing\s+)?clips?|fresh\s+moments?",
        re.IGNORECASE,
    )
    avoid_exp_rx = re.compile(
        r"(?:ya\s+(?:export|us|cre|gener)[eéa]\w*|solo\s+(?:no\s+)?exportados?|omite\s+(?:los\s+)?usados?)",
        re.IGNORECASE,
    )

    inferred_mode = mode
    if mode == "auto":
        if avoid_all_rx.search(txt):
            inferred_mode = "avoid_existing"
        elif avoid_exp_rx.search(txt):
            inferred_mode = "avoid_exported"

    excluded_ranges: list[tuple[float, float]] = []
    if inferred_mode == "avoid_existing":
        for c in (project_clips or []):
            cs = float(c.get("start", 0.0))
            ce = float(c.get("end", cs + 30.0))
            if ce > cs:
                excluded_ranges.append((cs, ce))
    elif inferred_mode == "avoid_exported":
        for c in (project_clips or []):
            if c.get("exported_path") or c.get("used"):
                cs = float(c.get("start", 0.0))
                ce = float(c.get("end", cs + 30.0))
                if ce > cs:
                    excluded_ranges.append((cs, ce))

    # También soportar exclusiones puntuales tipo "evita #1 #3" o "no usar 12:30"
    if inferred_mode == "auto":
        for m_idx in re.finditer(r"(?:no|evita\w*|sin|excluye\w*)\s+[^.!;\n]{0,25}#(\d+)", txt):
            rank_i = int(m_idx.group(1)) - 1
            if 0 <= rank_i < len(project_clips):
                c = project_clips[rank_i]
                excluded_ranges.append((float(c.get("start", 0.0)), float(c.get("end", 30.0))))
        for m_ts in re.finditer(r"(?:no|evita\w*|sin|excluye\w*)\s+[^.!;\n]{0,25}\b(\d{1,2}):(\d{2})(?::(\d{2}))?\b", txt):
            g1, g2, g3 = int(m_ts.group(1)), int(m_ts.group(2)), m_ts.group(3)
            sec = (g1 * 3600 + g2 * 60 + int(g3)) if g3 is not None else (g1 * 60 + g2)
            excluded_ranges.append((max(0.0, sec - 25.0), sec + 35.0))

    return {
        "mode": inferred_mode,
        "avoid_active": bool(excluded_ranges) or inferred_mode in ("avoid_existing", "avoid_exported"),
        "excluded_ranges": excluded_ranges,
        "hint_text": str(hint_text or "").strip(),
    }


def _snap_boundary_to_whisper(
    target_t: float,
    transcript: list[dict[str, Any]],
    is_end: bool = False,
    max_snap_dist: float = 5.0,
) -> float:
    """Valida un límite propuesto por LLM ajustándolo al borde de frase Whisper más cercano."""
    best_t = target_t
    best_dist = max_snap_dist + 0.01
    for seg in transcript:
        edge = float(seg.get("end", 0.0)) if is_end else max(0.0, float(seg.get("start", 0.0)) - 0.2)
        d = abs(edge - target_t)
        if d < best_dist:
            best_dist = d
            best_t = edge
    return round(best_t, 2)


def _discover_semantic_candidates_with_llm(
    transcript: list[dict[str, Any]],
    duration: float,
    story_context: dict[str, Any],
    llm_config: dict[str, Any],
    min_dur: int,
    target_dur: int,
    max_dur: int,
    existing_windows: list[tuple[int, int, float]],
    max_semantic: int = 5,
    non_gameplay_curve: np.ndarray | list[float] | None = None,
) -> list[tuple[int, int, dict[str, Any]]]:
    """Segunda vía semántica: analiza bloques de transcripción buscando diálogos/historias autocontenidas sin depender de gritos."""
    if not llm_config.get("enabled", True) or len(transcript) < 3 or duration < 25.0:
        return []

    block_len = 240.0  # bloques de ~4 minutos
    stride = 210.0     # 30s de solapamiento para no partir historias
    blocks: list[tuple[float, float]] = []
    t_cur = 0.0
    while t_cur < duration:
        b_end = min(duration, t_cur + block_len)
        blocks.append((t_cur, b_end))
        if b_end >= duration:
            break
        t_cur += stride

    # Limitar bloques en VODs extremos para mantener tiempos ágiles en LLM local
    if len(blocks) > 8:
        idxs = [int(round(i * (len(blocks) - 1) / 7.0)) for i in range(8)]
        blocks = [blocks[i] for i in idxs]

    ref_screens = build_loading_screens_reference_text(str(story_context.get("profile_id") or "auto"))
    ctx_info = (
        f"Juego: {story_context.get('game', '')} | Modalidad: {story_context.get('mode', '')}\n"
        f"Reglas/Jerga: {story_context.get('rules_summary', '')[:260]}\n"
        f"{ref_screens}\n"
    )
    eff_min = min(min_dur, max(12, int(duration)))
    found: list[tuple[int, int, dict[str, Any]]] = []
    used_windows = list(existing_windows)

    for b_s, b_e in blocks:
        if len(found) >= max_semantic:
            break
        if non_gameplay_curve is not None and len(non_gameplay_curve) > 0:
            i0 = max(0, min(len(non_gameplay_curve) - 1, int(b_s)))
            i1 = max(i0 + 1, min(len(non_gameplay_curve), int(b_e)))
            if float(np.mean(non_gameplay_curve[i0:i1])) >= 0.78:
                continue
        digest = _collect_act_digest(transcript, b_s, b_e, max_chars=2200)
        if not digest or len(digest) < 80:
            continue
        prompt = (
            "Eres un detector semántico de momentos virales en gameplays/streams (estilo OpusClip ClipAnything).\n"
            f"{ctx_info}"
            f"Analiza este bloque de transcripción ({_fmt_mmss(b_s)} a {_fmt_mmss(b_e)}) y detecta HASTA 2 momentos "
            "AUTOCONTENIDOS dentro de GAMEPLAY REAL (descarta charlas en pantalla de carga, menú inicial o esperando partida) "
            "con gancho, troleo, chiste, secreto, tutorial clave o historia completa.\n"
            f"Duración ideal de cada clip: {eff_min}s a {max_dur}s (objetivo ~{target_dur}s). Cuando detectes palabra clave/clímax en `t`, retrocede ~60s hacia atrás para conservar la jugada completa.\n\n"
            f"TRANSCRIPCIÓN CON TIMESTAMPS:\n{digest}\n\n"
            "Devuelve EXCLUSIVAMENTE JSON válido:\n"
            '{"highlights": [{"start_sec": 0, "end_sec": 60, "score": 78, "tipo": "Troleo|Historia|Secreto|Fail|Clutch|Reacción", '
            '"titulo": "título viral vidIQ máx 58 chars (keyword al inicio + brecha de curiosidad, sin copiar transcripción)", "razon": "por qué engancha sin necesidad de contexto previo"}]}'
        )
        try:
            parsed = _call_llm_json(prompt, llm_config, timeout=50)
        except Exception:
            break
        for h in (parsed.get("highlights") or []):
            if not isinstance(h, dict):
                continue
            try:
                raw_s = float(h.get("start_sec", -1))
                raw_e = float(h.get("end_sec", -1))
            except Exception:
                continue
            if raw_s < 0 or raw_e <= raw_s:
                continue
            s_snap = int(round(_snap_boundary_to_whisper(max(0.0, raw_s), transcript, is_end=False)))
            e_snap = int(round(_snap_boundary_to_whisper(min(duration, raw_e), transcript, is_end=True)))
            if e_snap - s_snap < eff_min:
                e_snap = min(int(math.floor(duration)), s_snap + eff_min)
            if e_snap - s_snap > max_dur:
                e_snap = s_snap + max_dur
            if e_snap <= s_snap or (e_snap - s_snap) < max(10, eff_min // 2):
                continue
            if non_gameplay_curve is not None and len(non_gameplay_curve) > 0:
                j0 = max(0, min(len(non_gameplay_curve) - 1, s_snap))
                j1 = max(j0 + 1, min(len(non_gameplay_curve), e_snap))
                if float(np.mean(non_gameplay_curve[j0:j1])) >= 0.65:
                    continue
            if _overlaps_window_list(s_snap, e_snap, used_windows):
                continue
            used_windows.append((s_snap, e_snap, 0.8))
            found.append((s_snap, e_snap, h))
            if len(found) >= max_semantic:
                break

    return found


def _rerank_with_local_llm(
    candidates: list[dict[str, Any]],
    llm_config: dict[str, Any],
    story_context: dict[str, Any] | None = None,
    transcript: list[dict[str, Any]] | None = None,
    duration: float = 0.0,
    min_dur: int = 30,
    max_dur: int = 180,
) -> tuple[list[dict[str, Any]], bool, str]:
    """Envía candidatos con contexto ampliado para re-rankear, afinar start/end con Whisper y penalizar falta de contexto."""
    if not llm_config.get("enabled", True):
        return candidates, False, "LLM local desactivado en configuración."

    model = str(llm_config.get("model", "qwen2.5:7b")).strip() or "qwen2.5:7b"
    editorial_prompt = str(llm_config.get("editorial_prompt") or DEFAULT_EDITORIAL_PROMPT).strip()
    tr_all = transcript or []
    dur_max = max(float(duration or 0.0), max((float(c["end"]) for c in candidates), default=60.0))
    ctx_block = ""
    if story_context:
        ref_screens = build_loading_screens_reference_text(str(story_context.get("profile_id") or "auto"))
        ctx_block = (
            f"Contexto del video detectado -> Juego: {story_context.get('game', '')} | "
            f"Categoría: {story_context.get('genre', '')} | Modalidad: {story_context.get('mode', '')}\n"
            f"Reglas y jerga del modo: {story_context.get('rules_summary', '')}\n"
            f"Regla de ventana: {story_context.get('lookback_rule', '')}\n"
            f"Premisa: {story_context.get('premise', '')} | Desenlace: {story_context.get('ending', '')}\n"
            f"{ref_screens}\n"
            "Nota: Si el jugador menciona 'clip', 'lo grabaste', 'estás grabando', 'para TikTok' o hay un evento HUD/banner crítico en `t`, conserva ~60 segundos hacia atrás (`t-60s` hasta `t+6..10s`).\n\n"
        )

    def _window_lines_for_cand(c: dict[str, Any]) -> str:
        pad_s = max(0.0, float(c["start"]) - 16.0)
        pad_e = min(dur_max, float(c["end"]) + 16.0)
        lines: list[str] = []
        acc = 0
        for seg in tr_all:
            ss = float(seg.get("start", 0.0))
            ee = float(seg.get("end", 0.0))
            if ee < pad_s or ss > pad_e:
                continue
            txt = str(seg.get("text") or "").strip()
            if not txt:
                continue
            line = f"[{ss:.1f}s..{ee:.1f}s] {txt}"
            if acc + len(line) > 950:
                break
            lines.append(line)
            acc += len(line) + 1
        return "\n".join(lines) if lines else c["excerpt"][:850]

    def _evaluar_lote(lote: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
        compact_cands = [
            {
                "id": c["id"],
                "inicio_seg": c["start"],
                "fin_seg": c["end"],
                "duracion_seg": c["duration"],
                "score_senales": c["signal_score"],
                "pantalla_sin_gameplay_pct": int(round(float(c.get("non_gameplay_ratio", 0.0)) * 100)),
                "eventos_hud": [ev.get("label") for ev in (c.get("hud_events") or [])[:3]],
                "senales": c["tags"],
                "frases_con_tiempos": _window_lines_for_cand(c),
            }
            for c in lote
        ]

        prompt = (
            f"{editorial_prompt}\n\n"
            f"{ctx_block}"
            "Evalúa cada candidato, AFINA el inicio y fin exactos en segundos (`adjusted_start`, `adjusted_end`) "
            "para que el primer segundo enganche sin saludos/paja (capturando ~60s hacia atrás de jugadas/palabras/HUD clave) "
            "y termine justo tras el remate (sin cortar frases), "
            "GENERA TÍTULOS ESTILO vidIQ VISION (NO copies frases literales de la transcripción): máximo 58 caracteres para evitar corte móvil, "
            "pon la keyword del juego o evento en las primeras 3-4 palabras (front-loading), crea brecha de curiosidad real (`titulo`: Outlier Viral, `titulo_clickbait`: Variante SEO/Búsqueda), "
            "marca `es_pantalla_carga_o_lobby: true` y asigna `llm_score <= 20` si ocurre sobre menú inicial, lobby o pantalla de carga sin gameplay activo, "
            "y marca `necesita_contexto: true` si no se entiende solo.\n"
            "Devuelve EXCLUSIVAMENTE un JSON válido con esta estructura exacta:\n"
            '{"clips": [{"id": "...", "llm_score": 0-100, "adjusted_start": 0.0, "adjusted_end": 60.0, '
            '"tipo": "Clutch|Fail|Bug|Reto|Troleo|Rage|Reacción|Secreto|Noob vs Pro|Historia", '
            '"titulo": "título viral vidIQ Outlier en español (máx 58 chars, keyword al inicio + curiosidad, SIN copiar transcripción)", '
            '"titulo_clickbait": "título alternativo vidIQ SEO/Búsqueda (máx 58 chars)", '
            '"hook": "frase o acción exacta de entrada (primeros 3s)", '
            '"final": "frase o remate de cierre", '
            '"estructura": "Setup -> Tensión -> Payoff breve", '
            '"razon": "emoción que activa y por qué viraliza", '
            '"frase_subtitulo": "frase corta para subtítulo grande en pantalla", '
            '"riesgo": "Bajo|Medio|Alto", '
            '"necesita_contexto": false, '
            '"es_pantalla_carga_o_lobby": false, '
            '"payoff_visual": true, '
            '"prioridad": "Top Editar Primero|Gracioso / Fail|Skill / Clutch|Sorpresa / Bug|Teaser"}]}\n\n'
            f"Candidatos:\n{json.dumps(compact_cands, ensure_ascii=False)}"
        )
        parsed = _call_llm_json(prompt, llm_config, timeout=120)
        return {
            str(item.get("id")): item
            for item in (parsed.get("clips") or [])
            if isinstance(item, dict) and item.get("id") is not None
        }

    try:
        evaluations: dict[str, dict[str, Any]] = {}
        # Procesar en lotes de 8 para mantener respuestas JSON estables con timestamps en modelos 7B locales
        for i in range(0, len(candidates), 8):
            lote_res = _evaluar_lote(candidates[i : i + 8])
            evaluations.update(lote_res)

        if not evaluations:
            return candidates, False, "El LLM local no devolvió evaluaciones válidas; se usó score de señales."

        eff_min = min(min_dur, max(12, int(dur_max)))
        refined_bounds = 0
        for c in candidates:
            ev = evaluations.get(str(c["id"]))
            if not ev:
                continue

            # Refinamiento real de start/end validado contra Whisper
            adj_s = ev.get("adjusted_start")
            adj_e = ev.get("adjusted_end")
            if adj_s is not None and adj_e is not None:
                try:
                    ns = float(adj_s)
                    ne = float(adj_e)
                    orig_s = float(c["start"])
                    orig_e = float(c["end"])
                    if (orig_s - 22.0) <= ns < ne <= (orig_e + 22.0):
                        if tr_all:
                            ns = _snap_boundary_to_whisper(ns, tr_all, is_end=False)
                            ne = _snap_boundary_to_whisper(ne, tr_all, is_end=True)
                        ns_i = max(0, int(round(ns)))
                        ne_i = min(int(math.floor(dur_max)), int(round(ne)))
                        span = ne_i - ns_i
                        if span < eff_min:
                            ne_i = min(int(math.floor(dur_max)), ns_i + eff_min)
                        elif span > max_dur:
                            ne_i = ns_i + max_dur
                        if ne_i - ns_i >= max(10, eff_min // 2):
                            if ns_i != c["start"] or ne_i != c["end"]:
                                refined_bounds += 1
                            c["start"] = ns_i
                            c["end"] = ne_i
                            c["duration"] = ne_i - ns_i
                            c["boundaries_refined"] = True
                            if tr_all:
                                clip_segs = [sg for sg in tr_all if sg["end"] >= ns_i and sg["start"] <= ne_i]
                                c["excerpt"] = " ".join(sg["text"] for sg in clip_segs).strip()[:1200]
                except Exception:
                    pass

            try:
                llm_score = max(0, min(100, int(round(float(ev.get("llm_score", c["signal_score"]))))))
            except Exception:
                llm_score = c["signal_score"]
            c["llm_score"] = llm_score

            base_rate = 0.40 * c["signal_score"] + 0.60 * llm_score
            needs_ctx = bool(ev.get("necesita_contexto", False))
            llm_non_gp = bool(ev.get("es_pantalla_carga_o_lobby", False))
            risk_str = str(ev.get("riesgo") or c.get("risk") or "Bajo").strip()
            if needs_ctx:
                base_rate -= 18.0
                if "Requiere contexto" not in c["tags"]:
                    c["tags"].append("Requiere contexto")
            if llm_non_gp or c.get("is_non_gameplay"):
                c["is_non_gameplay"] = True
                base_rate -= 30.0
                if "Pantalla de carga / Lobby" not in c["tags"]:
                    c["tags"].append("Pantalla de carga / Lobby")
            if risk_str.lower() == "alto":
                base_rate -= 6.0

            c["rate"] = max(1, min(99, int(round(base_rate))))
            if ev.get("tipo"):
                c["clip_type"] = str(ev["tipo"]).strip()[:24]
            vid_up = generate_vidiq_titles(
                excerpt=str(c.get("excerpt") or ""),
                clip_type=str(c.get("clip_type") or "Reacción"),
                tags=c.get("tags"),
                story_context=story_context,
                hud_events=c.get("hud_events"),
                llm_title=str(ev.get("titulo") or "").strip(),
                llm_alt_title=str(ev.get("titulo_clickbait") or "").strip(),
            )
            c["title"] = vid_up["title"]
            c["alt_title"] = vid_up["alt_title"]
            c["title_score"] = vid_up["title_score"]
            c["title_strategy"] = vid_up["title_strategy"]
            if ev.get("hook"):
                c["hook"] = str(ev["hook"]).strip()[:130]
            if ev.get("final"):
                c["end_line"] = str(ev["final"]).strip()[:130]
            if ev.get("estructura"):
                c["narrative"] = str(ev["estructura"]).strip()[:180]
            if ev.get("razon"):
                c["reason"] = str(ev["razon"]).strip()[:160]
            if ev.get("frase_subtitulo"):
                c["big_caption"] = str(ev["frase_subtitulo"]).strip()[:70]
            c["risk"] = risk_str[:16]
            if ev.get("prioridad"):
                c["priority_tag"] = str(ev["prioridad"]).strip()[:32]
            c["needs_context"] = needs_ctx
            if "payoff_visual" in ev:
                c["has_payoff"] = bool(ev.get("payoff_visual"))

        suffix = f" ({refined_bounds} cortes afinados)" if refined_bounds else ""
        return candidates, True, f"Evaluación editorial híbrida completada con {model}{suffix}."
    except Exception as e:
        return candidates, False, f"LLM local no disponible ({e}); usando análisis editorial por señales locales."


def _build_heuristic_title(
    excerpt: str,
    tags: list[str],
    rank: int,
    story_context: dict[str, Any] | None = None,
    hud_events: list[dict[str, Any]] | None = None,
) -> str:
    vid = generate_vidiq_titles(
        excerpt=excerpt,
        tags=tags,
        story_context=story_context,
        hud_events=hud_events,
        rank=rank,
    )
    return vid["title"]


def analyze_video_for_viral_clips(
    video_path: Path,
    temp_dir: Path,
    idioma: str = "es",
    whisper_size: str = "small",
    num_clips: int = 15,
    min_dur: int = 30,
    target_dur: int = 70,
    max_dur: int = 180,
    llm_config: dict[str, Any] | None = None,
    default_clip_settings: dict[str, Any] | None = None,
    game_profile_id: str = "auto",
    pista_audio: int = 0,
    pista_juego: int | None = None,
    on_progress: Callable[[str, int], None] | None = None,
    excluded_ranges: list[tuple[float, float]] | None = None,
    user_context: str = "",
    cached_analysis: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Ejecuta el pipeline multimodal + doble vía semántica y devuelve transcripción + clips rankeados."""
    def report(msg: str, pct: int) -> None:
        if on_progress:
            on_progress(msg, pct)

    temp_dir.mkdir(parents=True, exist_ok=True)
    wav_path = temp_dir / "analysis_audio.wav"
    wav_game = temp_dir / "analysis_game.wav"

    can_use_cache = bool(
        cached_analysis
        and isinstance(cached_analysis.get("transcript"), list)
        and len((cached_analysis.get("activity_timeline") or {}).get("audio") or []) >= 10
        and float(cached_analysis.get("duration") or 0.0) > 10.0
    )

    if can_use_cache:
        report("Reutilizando transcripción y curvas previas para buscar momentos nuevos...", 45)
        duration = float(cached_analysis["duration"])
        transcript = list(cached_analysis["transcript"])
        device_used = str(cached_analysis.get("whisper_device") or "cached")
        tl_c = cached_analysis.get("activity_timeline") or {}
        audio_curve = np.array(tl_c.get("audio") or [], dtype=np.float32)
        visual_curve = np.array(tl_c.get("visual") or [0.3] * len(audio_curve), dtype=np.float32)
        ng_pad = np.array(tl_c.get("non_gameplay") or [0.0] * len(audio_curve), dtype=np.float32)
        hud_pad = np.array(tl_c.get("hud") or [0.0] * len(audio_curve), dtype=np.float32)
        hud_events = list(cached_analysis.get("hud_events") or [])
        speech_curve = np.zeros(len(audio_curve), dtype=np.float32)
        for seg in transcript:
            s_i = max(0, int(float(seg.get("start", 0.0))))
            e_i = min(len(speech_curve), max(s_i + 1, int(math.ceil(float(seg.get("end", 0.0))))))
            words_n = max(1, len(str(seg.get("text") or "").split()))
            speech_curve[s_i:e_i] = np.maximum(speech_curve[s_i:e_i], min(1.0, words_n / max(1.0, (e_i - s_i) * 2.5)))
        hype_curve = np.clip(audio_curve * 0.45 + hud_pad * 0.75, 0.0, 1.0)
        sample_text = f"{video_path.name} {user_context} " + " ".join(str(s.get("text") or "") for s in transcript[:180])
        pre_profile = detect_game_profile(sample_text, preferred_profile_id=game_profile_id)
        n_sec = len(audio_curve)
    else:
        report(f"Extrayendo pista de voz/micrófono (pista {int(pista_audio)})...", 10)
        duration = _extract_audio_wav(video_path, wav_path, pista_audio=pista_audio)

        report("Analizando picos de energía, risa/grito vocal y firma espectral...", 24)
        norm_energy, burst, vocal_sig = _compute_audio_features(wav_path, bin_sec=0.5)

        if pista_juego is not None and int(pista_juego) != int(pista_audio):
            try:
                report(f"Extrayendo pista del juego (pista {int(pista_juego)})...", 29)
                _extract_audio_wav(video_path, wav_game, pista_audio=int(pista_juego))
                _, g_burst, _ = _compute_audio_features(wav_game, bin_sec=0.5)
                n_cmp = min(len(burst), len(g_burst))
                burst[:n_cmp] = np.maximum(burst[:n_cmp], g_burst[:n_cmp] * 0.72)
            except Exception:
                pass
            finally:
                if wav_game.exists():
                    wav_game.unlink(missing_ok=True)

        report("Escaneando intensidad visual y pantallas estáticas/carga...", 34)
        visual, non_gameplay_curve = _compute_visual_signals(video_path, duration, bin_sec=1.0)

        report(f"Transcribiendo con Whisper ({whisper_size})...", 45)
        transcript, device_used = _transcribe_full_video(
            wav_path,
            duration=duration,
            idioma=idioma,
            whisper_size=whisper_size,
            on_progress=on_progress,
        )

        sample_text = f"{video_path.name} {user_context} " + " ".join(str(s.get("text") or "") for s in transcript[:180])
        pre_profile = detect_game_profile(sample_text, preferred_profile_id=game_profile_id)

        report(f"Aplicando contexto '{pre_profile['game']}' y buscando momentos virales...", 72)
        audio_curve, speech_curve, hype_curve, visual_curve = _score_timeline(
            duration,
            norm_energy,
            burst,
            visual,
            transcript,
            profile_jargon=pre_profile.get("jargon_keywords"),
            high_stakes_terms=pre_profile.get("high_stakes_terms"),
            vocal_sig=vocal_sig,
        )

        n_sec = len(audio_curve)
        ng_pad = (
            non_gameplay_curve[:n_sec]
            if len(non_gameplay_curve) >= n_sec
            else np.pad(non_gameplay_curve, (0, max(0, n_sec - len(non_gameplay_curve))))
        )

        report("Buscando eventos HUD (vida baja Minecraft/Rust/SCUM) y banners (ACE/CLUTCH/Victorias)...", 75)
        try:
            hud_scan = detect_hud_and_banner_events(
                video_path=video_path,
                duration=duration,
                profile=pre_profile,
                temp_dir=temp_dir,
                audio_curve=audio_curve,
                visual_curve=visual_curve,
                non_gameplay_curve=ng_pad,
            )
        except Exception:
            hud_scan = {"events": [], "event_curve": np.zeros(n_sec, dtype=np.float32)}
        hud_events: list[dict[str, Any]] = list(hud_scan.get("events") or [])
        raw_hud_c = hud_scan.get("event_curve")
        hud_pad = (
            raw_hud_c[:n_sec]
            if raw_hud_c is not None and len(raw_hud_c) >= n_sec
            else np.pad(raw_hud_c if raw_hud_c is not None else np.zeros(0, dtype=np.float32), (0, max(0, n_sec - (len(raw_hud_c) if raw_hud_c is not None else 0))))
        )
        if np.max(hud_pad) > 0:
            hype_curve = np.maximum(hype_curve, hud_pad * 0.95)
            visual_curve = np.maximum(visual_curve, hud_pad * 0.72)

    # Vía A: picos multimodales (audio vocal + diálogo + hype + visual + eventos HUD), penalizando pantallas de carga/menús
    win_r = 9
    combined = (
        audio_curve * 0.34
        + speech_curve * 0.22
        + hype_curve * 0.30
        + visual_curve * 0.14
        + hud_pad * 0.22
    )
    smoothed = np.convolve(combined, np.ones(win_r * 2 + 1) / (win_r * 2 + 1), mode="same")
    instant_score = combined * 0.55 + smoothed * 0.45
    instant_score_active = np.maximum(0.0, instant_score - ng_pad * 0.58)

    # Vía B1 (local): momentos puramente verbales/narrativos sin grito fuerte
    verbal_raw = speech_curve * 0.44 + hype_curve * 0.56
    verbal_smooth = np.convolve(verbal_raw, np.ones(15) / 15.0, mode="same")
    verbal_score = verbal_raw * 0.50 + verbal_smooth * 0.50
    verbal_score_active = np.maximum(0.0, verbal_score - ng_pad * 0.65)

    excl_win_list: list[tuple[int, int, float]] = []
    if excluded_ranges:
        for es, ee in excluded_ranges:
            es_i = max(0, int(math.floor(float(es))))
            ee_i = min(n_sec, int(math.ceil(float(ee))))
            if ee_i > es_i:
                excl_win_list.append((es_i, ee_i, 1.0))
                instant_score_active[es_i:ee_i] = 0.0
                verbal_score_active[es_i:ee_i] = 0.0

    order = np.argsort(-instant_score_active)
    max_audio_cands = min(22, max(num_clips + 4, num_clips))
    selected_windows: list[tuple[int, int, float]] = []

    # Anclar primero los eventos críticos de HUD / Banners (~60s hacia atrás del evento clave)
    eff_min_snap = min(min_dur, max(8, int(duration)))
    for ev in sorted(hud_events, key=lambda e: float(e.get("weight", 0.0)), reverse=True):
        if len(selected_windows) >= max_audio_cands // 2:
            break
        t_ev = float(ev.get("time", 0.0))
        lead_s = float(ev.get("lead_s", 60.0))
        tail_s = float(ev.get("tail_s", 8.0))
        retro_cap = max(10.0, float(max_dur) - tail_s)
        raw_s = max(0.0, t_ev - min(lead_s, retro_cap))
        raw_e = min(duration, t_ev + tail_s)
        if raw_e - raw_s < eff_min_snap:
            raw_s = max(0.0, raw_e - eff_min_snap)
        if raw_e - raw_s > max_dur:
            raw_s = raw_e - max_dur
        s_t = int(round(_snap_boundary_to_whisper(raw_s, transcript, is_end=False))) if transcript else int(round(raw_s))
        e_t = int(round(_snap_boundary_to_whisper(raw_e, transcript, is_end=True))) if transcript else int(round(raw_e))
        if e_t - s_t < eff_min_snap:
            e_t = min(int(math.floor(duration)), s_t + eff_min_snap)
        if e_t > s_t and not _overlaps_window_list(s_t, e_t, selected_windows) and not _overlaps_window_list(s_t, e_t, excl_win_list):
            selected_windows.append((s_t, e_t, max(0.95, float(ev.get("weight", 0.9)) * 1.25)))

    for sec_idx in order:
        if len(selected_windows) >= max_audio_cands:
            break
        if float(instant_score_active[sec_idx]) <= 0.0 and excl_win_list:
            continue
        s_t, e_t = _snap_window_to_transcript(
            float(sec_idx), duration, transcript, audio_curve, min_dur, target_dur, max_dur,
            high_stakes_terms=pre_profile.get("high_stakes_terms"),
        )
        if not _overlaps_window_list(s_t, e_t, selected_windows) and not _overlaps_window_list(s_t, e_t, excl_win_list):
            selected_windows.append((s_t, e_t, float(instant_score_active[sec_idx])))

    # Añadir hasta 4 candidatos verbales calmados no cubiertos por los picos de audio (evitando menús/carga)
    if transcript and np.max(verbal_score_active) > 0.28:
        v_order = np.argsort(-verbal_score_active)
        verbal_added = 0
        for sec_idx in v_order:
            if verbal_added >= 4 or float(verbal_score_active[sec_idx]) < 0.28:
                break
            s_t, e_t = _snap_window_to_transcript(
                float(sec_idx), duration, transcript, audio_curve, min_dur, target_dur, max_dur,
                high_stakes_terms=pre_profile.get("high_stakes_terms"),
            )
            if not _overlaps_window_list(s_t, e_t, selected_windows) and not _overlaps_window_list(s_t, e_t, excl_win_list):
                selected_windows.append((s_t, e_t, float(max(0.35, instant_score_active[sec_idx], verbal_score_active[sec_idx] * 0.9))))
                verbal_added += 1

    if not selected_windows and duration > 0:
        selected_windows.append((0, max(1, min(max_dur, int(duration))), 0.5))

    max_raw = max((w[2] for w in selected_windows), default=1.0) or 1.0
    base_settings = dict(default_clip_settings or {})

    def _build_candidate_dict(
        cid_num: int,
        s_t: int,
        e_t: int,
        raw_val: float,
        extra_tags: list[str] | None = None,
        preset_title: str = "",
        preset_reason: str = "",
        preset_type: str = "",
    ) -> dict[str, Any]:
        sl = slice(max(0, s_t), min(n_sec, max(s_t + 1, e_t)))
        a_peak = float(np.max(audio_curve[sl]))
        s_mean = float(np.mean(speech_curve[sl]))
        h_peak = float(np.max(hype_curve[sl]))
        v_peak = float(np.max(visual_curve[sl]))

        tags: list[str] = list(extra_tags or [])
        if a_peak >= 0.75:
            tags.append("Pico de audio")
        if h_peak >= 0.45:
            tags.append("Reacción / Hype")
        if s_mean >= 0.42:
            tags.append("Diálogo rápido")
        if v_peak >= 0.6:
            tags.append("Acción visual")
        if not tags:
            tags.append("Momento sólido")

        rel = min(1.0, raw_val / max_raw)
        sig_score = int(round(48 + rel * 47))

        clip_segs = [seg for seg in transcript if seg["end"] >= s_t and seg["start"] <= e_t]
        excerpt = " ".join(seg["text"] for seg in clip_segs).strip()
        ex_low = excerpt.lower()
        ng_mean = float(np.mean(ng_pad[sl])) if len(ng_pad) > 0 else 0.0
        ng_pen, is_non_gp, ng_reason = _evaluate_non_gameplay_penalty(
            excerpt, ng_mean, stakes_terms=pre_profile.get("high_stakes_terms")
        )
        matched_hud = [ev for ev in hud_events if s_t - 4.0 <= float(ev.get("time", -1.0)) <= e_t + 3.0]
        if matched_hud:
            is_non_gp = False
            sig_score = min(99, sig_score + 10)
            for ev in matched_hud:
                et = str(ev.get("type") or "")
                lbl_tag = (
                    "Peligro / Poca Vida" if "low_hp" in et else
                    "ACE Detectado" if et == "fps_ace" else
                    "CLUTCH Detectado" if et == "fps_clutch" else
                    "Victoria / Squad Wipe" if et in ("br_victory", "br_wipe_kill") else
                    "Banner Destacado"
                )
                if lbl_tag not in tags:
                    tags.insert(0, lbl_tag)
        if any(ph in ex_low for ph in CLIP_TRIGGER_PHRASES):
            tags.insert(0, "Clip Pedido")
            sig_score = min(99, sig_score + 8)
        elif any(sk in ex_low for sk in (pre_profile.get("high_stakes_terms") or ())):
            tags.append(pre_profile.get("game", "Modo"))
            sig_score = min(98, sig_score + 4)
        if is_non_gp or (ng_pen >= 0.45 and not matched_hud):
            sig_score = max(12, sig_score - int(round(ng_pen * 34)))
            if "Pantalla de carga / Lobby" not in tags:
                tags.append("Pantalla de carga / Lobby")
        meta_ed = _classify_clip_heuristically(
            clip_segs,
            tags,
            cid_num,
            story_context=pre_profile,
            hud_events=matched_hud,
            preset_title=preset_title,
        )
        return {
            "id": f"clip_{cid_num:02d}",
            "title": meta_ed["title"],
            "alt_title": meta_ed["alt_title"],
            "title_score": meta_ed["title_score"],
            "title_strategy": meta_ed["title_strategy"],
            "clip_type": preset_type[:24] if preset_type else meta_ed["clip_type"],
            "hook": meta_ed["hook"],
            "end_line": meta_ed["end_line"],
            "narrative": meta_ed["narrative"],
            "big_caption": meta_ed["big_caption"],
            "risk": meta_ed["risk"],
            "priority_tag": meta_ed["priority_tag"],
            "needs_context": meta_ed["risk"] != "Bajo",
            "has_payoff": (a_peak >= 0.65 or h_peak >= 0.4 or bool(matched_hud)) and not is_non_gp,
            "non_gameplay_ratio": round(ng_mean, 3),
            "is_non_gameplay": is_non_gp,
            "hud_events": matched_hud,
            "start": s_t,
            "end": e_t,
            "duration": e_t - s_t,
            "rate": sig_score,
            "signal_score": sig_score,
            "llm_score": None,
            "tags": tags,
            "reason": ng_reason if is_non_gp else (preset_reason[:160] if preset_reason else f"Detectado por: {', '.join(tags)}."),
            "excerpt": excerpt[:1200],
            "exported_path": "",
            "settings": dict(base_settings),
        }

    candidates: list[dict[str, Any]] = [
        _build_candidate_dict(idx, s_t, e_t, raw_val)
        for idx, (s_t, e_t, raw_val) in enumerate(selected_windows, start=1)
    ]

    report("Analizando contexto narrativo del video (juego, modalidad e historia)...", 78)
    story_context = analyze_video_narrative_context(
        transcript=transcript,
        duration=duration,
        video_name=video_path.name,
        llm_config=llm_config,
        user_hint=user_context,
        game_profile_id=game_profile_id,
    )

    # Vía B2 (LLM): descubrimiento semántico sobre bloques completos del transcript
    if (llm_config or {}).get("enabled", True):
        report("Buscando momentos semánticos en diálogos (Vía 2)...", 82)
        sem_hits = _discover_semantic_candidates_with_llm(
            transcript=transcript,
            duration=duration,
            story_context=story_context,
            llm_config=llm_config or {},
            min_dur=min_dur,
            target_dur=target_dur,
            max_dur=max_dur,
            existing_windows=selected_windows + excl_win_list,
            non_gameplay_curve=ng_pad,
        )
        for s_sem, e_sem, h_obj in sem_hits:
            next_num = len(candidates) + 1
            cand_sem = _build_candidate_dict(
                next_num,
                s_sem,
                e_sem,
                max_raw * 0.72,
                extra_tags=["Destacado Semántico"],
                preset_title=str(h_obj.get("titulo") or ""),
                preset_reason=str(h_obj.get("razon") or ""),
                preset_type=str(h_obj.get("tipo") or ""),
            )
            candidates.append(cand_sem)

    report("Refinando cortes, evaluando títulos y ranking con LLM local...", 88)
    candidates, llm_used, llm_status = _rerank_with_local_llm(
        candidates,
        llm_config or {},
        story_context=story_context,
        transcript=transcript,
        duration=duration,
        min_dur=min_dur,
        max_dur=max_dur,
    )

    # Verificación visual opcional si el LLM configurado soporta visión
    vision_screens = _verify_screens_with_vision_llm(
        video_path, candidates, str(story_context.get("profile_id") or "auto"), llm_config
    )
    if vision_screens:
        for c in candidates:
            st = vision_screens.get(str(c["id"]))
            if st in ("loading_screen", "main_menu", "lobby_queue"):
                c["is_non_gameplay"] = True
                c["non_gameplay_ratio"] = max(float(c.get("non_gameplay_ratio", 0.0)), 0.92)
                c["rate"] = max(5, int(c["rate"]) - 32)
                if "Pantalla de carga / Lobby" not in c["tags"]:
                    c["tags"].append("Pantalla de carga / Lobby")

    # Ordenar por rate descendente y priorizar siempre gameplay activo sobre pantallas estáticas/lobby
    candidates.sort(key=lambda c: (not bool(c.get("is_non_gameplay")), c["rate"], c["signal_score"]), reverse=True)
    target_n = max(1, int(num_clips))
    active_cands = [c for c in candidates if not c.get("is_non_gameplay")]
    non_gp_cands = [c for c in candidates if c.get("is_non_gameplay")]
    if len(active_cands) >= max(1, target_n // 2):
        cap_non_gp = max(0, min(len(non_gp_cands), max(1, target_n // 8)))
        final_clips = (active_cands + non_gp_cands[:cap_non_gp])[:target_n]
    else:
        final_clips = candidates[:target_n]
    for rank, clip in enumerate(final_clips, start=1):
        clip["rank"] = rank

    num_speakers = 1
    try:
        if transcript and wav_path.is_file():
            report("Identificando distintas voces en la transcripción...", 96)
            num_speakers = diarizar_segmentos_por_voz(wav_path, transcript, offset_seg=0.0, max_speakers=4)
    except Exception:
        num_speakers = 1

    try:
        if wav_path.exists():
            wav_path.unlink()
    except Exception:
        pass

    report("Análisis completado.", 100)
    return {
        "transcript": transcript,
        "clips": final_clips,
        "story_context": story_context,
        "analysis_info": {
            "duration": round(duration, 2),
            "whisper_model": whisper_size,
            "whisper_device": device_used,
            "idioma": idioma,
            "num_speakers": num_speakers,
            "llm_used": llm_used,
            "llm_status": llm_status,
            "segments_count": len(transcript),
            "story_context": story_context,
            "hud_events": hud_events,
            "activity_timeline": {
                "audio": [round(float(x), 3) for x in audio_curve],
                "visual": [round(float(x), 3) for x in visual_curve],
                "non_gameplay": [round(float(x), 3) for x in ng_pad],
                "hud": [round(float(x), 3) for x in hud_pad],
                "hud_scanned": True,
            },
        },
    }


def trim_internal_silences(
    start_s: float,
    end_s: float,
    transcript: list[dict[str, Any]],
    audio_curve: list[float] | np.ndarray,
    visual_curve: list[float] | np.ndarray,
    silence_threshold: float = 1.5,
    hud_curve: list[float] | np.ndarray | None = None,
) -> tuple[list[list[float]], float, int]:
    """Recorta silencios internos mayores a silence_threshold (s), conservando voz, acción y eventos críticos HUD."""
    s0 = max(0.0, float(start_s))
    e0 = max(s0 + 0.5, float(end_s))
    active: list[list[float]] = []

    has_speech_in_window = False
    for seg in transcript:
        ss = float(seg.get("start", 0.0))
        ee = float(seg.get("end", 0.0))
        if ee < s0 or ss > e0:
            continue
        has_speech_in_window = True
        active.append([max(s0, ss - 0.30), min(e0, ee + 0.35)])

    # Conservar también acción del juego y eventos críticos HUD; si no hay transcripción, bajar umbral
    a_thr = 0.50 if has_speech_in_window else 0.20
    v_thr = 0.60 if has_speech_in_window else 0.45
    max_curve_len = max(len(audio_curve), len(visual_curve), len(hud_curve) if hud_curve is not None else 0)
    for sec in range(int(math.floor(s0)), min(max_curve_len, int(math.ceil(e0)))):
        a_val = float(audio_curve[sec]) if sec < len(audio_curve) else 0.0
        v_val = float(visual_curve[sec]) if sec < len(visual_curve) else 0.0
        h_val = float(hud_curve[sec]) if (hud_curve is not None and sec < len(hud_curve)) else 0.0
        if a_val >= a_thr or v_val >= v_thr or h_val >= 0.65:
            active.append([max(s0, float(sec) - 0.45), min(e0, float(sec) + 1.45)])

    if not active:
        return [[round(s0, 2), round(e0, 2)]], round(e0 - s0, 2), 0

    active.sort(key=lambda r: r[0])
    merged: list[list[float]] = [active[0]]
    cuts_removed = 0
    for r in active[1:]:
        prev = merged[-1]
        gap = r[0] - prev[1]
        if gap <= silence_threshold:
            prev[1] = max(prev[1], r[1])
        else:
            merged.append(r)
            cuts_removed += 1

    # Filtrar micro-segmentos menores a 0.45s
    clean = [[round(r[0], 2), round(r[1], 2)] for r in merged if (r[1] - r[0]) >= 0.45]
    if not clean:
        clean = [[round(s0, 2), round(e0, 2)]]
        cuts_removed = 0
    net_dur = round(sum(r[1] - r[0] for r in clean), 2)
    return clean, net_dur, cuts_removed


def _scene_excerpt(transcript: list[dict[str, Any]], start_s: float, end_s: float) -> str:
    return " ".join(
        str(seg.get("text") or "").strip()
        for seg in transcript
        if float(seg.get("end", 0.0)) >= start_s and float(seg.get("start", 0.0)) <= end_s
    ).strip()


def _count_kw_hits(text_low: str, keywords: tuple[str, ...] | list[str]) -> int:
    return sum(1 for kw in keywords if kw and kw in text_low)


def _overlaps_chosen(s_t: float, e_t: float, chosen: list[dict[str, Any]]) -> bool:
    for c in chosen:
        inter = max(0.0, min(e_t, float(c["end"])) - max(s_t, float(c["start"])))
        shortest = max(1.0, min(e_t - s_t, float(c["end"]) - float(c["start"])))
        if inter > 8.0 or (inter / shortest) > 0.40:
            return True
    return False


def _curate_recap_with_llm(
    candidates: list[dict[str, Any]],
    story_context: dict[str, Any],
    target_total_sec: int,
    llm_config: dict[str, Any],
    exclusions_info: dict[str, Any] | None = None,
) -> dict[str, dict[str, Any]]:
    """Pide al LLM local que elija las escenas que mejor cuentan Inicio, Desarrollo y Desenlace."""
    if not llm_config.get("enabled", True) or not candidates:
        return {}

    recap_prompt = str(llm_config.get("recap_prompt") or DEFAULT_RECAP_PROMPT).strip()
    ref_screens = build_loading_screens_reference_text(str(story_context.get("profile_id") or "auto"))
    excl_ranges = (exclusions_info or {}).get("excluded_ranges") or []
    user_hint_str = str((exclusions_info or {}).get("hint_text") or story_context.get("user_hint") or "").strip()
    pool_clean = [c for c in candidates if float(c.get("excluded_overlap", 0.0)) < 0.25] or candidates
    compact = [
        {
            "cand_id": c["cand_id"],
            "inicio_mmss": _fmt_mmss(c["start"]),
            "fin_mmss": _fmt_mmss(c["end"]),
            "dur_seg": round(c["end"] - c["start"], 1),
            "acto_sugerido": c["arc_role"],
            "score": c["rate"],
            "solapa_clip_excluido_pct": int(round(float(c.get("excluded_overlap", 0.0)) * 100)),
            "pantalla_sin_gameplay_pct": int(round(float(c.get("non_gameplay_ratio", 0.0)) * 100)),
            "eventos_hud": ", ".join(str(ev.get("label") or ev.get("type") or "") for ev in (c.get("hud_events") or [])[:3]),
            "transcripcion": c["excerpt"][:360],
        }
        for c in pool_clean[:28]
    ]
    excl_note = ""
    if excl_ranges:
        excl_fmt = ", ".join(f"{_fmt_mmss(s)}-{_fmt_mmss(e)}" for s, e in excl_ranges[:18])
        excl_note = f"\nREGLA OBLIGATORIA DEL USUARIO — EVITAR ESTOS RANGOS DE CLIPS YA USADOS/GENERADOS: [{excl_fmt}]. NO elijas candidatos que repitan esos momentos.\n"
    hint_note = f"\nINSTRUCCIÓN DIRECTA DEL USUARIO (PRIORIDAD MÁXIMA): {user_hint_str}\n" if user_hint_str else ""

    prompt = (
        f"{recap_prompt}\n\n"
        f"CONTEXTO DETECTADO:\n"
        f"- Juego: {story_context.get('game')} ({story_context.get('genre')})\n"
        f"- Modalidad: {story_context.get('mode')}\n"
        f"- Reglas del modo: {story_context.get('rules_summary', '')}\n"
        f"- Premisa: {story_context.get('premise')}\n"
        f"- Desarrollo: {story_context.get('development')}\n"
        f"- Desenlace: {story_context.get('ending')}\n"
        f"- Duración objetivo total: ~{max(1, target_total_sec // 60)} minutos.\n"
        f"{hint_note}{excl_note}\n"
        f"{ref_screens}\n\n"
        "Selecciona los candidatos que construyen el mejor resumen cronológico con INICIO (premisa/reglas breve), "
        "DESARROLLO (mejores momentos DENTRO DE PARTIDA, pedidos de 'clip/grabaste' e hitos del modo; rechaza escenas con pantalla_sin_gameplay_pct alto o charlas en lobby/carga) "
        "y DESENLACE (cierre/resultado real).\n"
        "Devuelve EXCLUSIVAMENTE un JSON válido con esta forma:\n"
        '{"selected": [{"cand_id": "...", "arc_role": "inicio|desarrollo|desenlace", '
        '"titulo": "título descriptivo corto para esta escena", "motivo": "por qué aporta a la historia"}]}\n\n'
        f"Candidatos:\n{json.dumps(compact, ensure_ascii=False)}"
    )
    try:
        parsed = _call_llm_json(prompt, llm_config, timeout=45)
        out: dict[str, dict[str, Any]] = {}
        for item in (parsed.get("selected") or []):
            if isinstance(item, dict) and item.get("cand_id"):
                out[str(item["cand_id"])] = item
        return out
    except Exception:
        return {}


RANDOM_TRANSITION_POOL = ("fade", "fadewhite", "slideleft", "slideright", "wipeleft", "circleopen", "dissolve")


def _snap_chapter_boundaries(
    s_t: float,
    e_t: float,
    duration: float,
    transcript: list[dict[str, Any]],
) -> tuple[float, float]:
    """Ajusta el inicio y fin de un capítulo a pausas naturales del habla para evitar cortes a mitad de frase."""
    s_out = max(0.0, float(s_t))
    e_out = min(duration, float(e_t))
    if not transcript:
        return s_out, e_out
    for seg in transcript:
        ss = float(seg.get("start", 0.0))
        ee = float(seg.get("end", 0.0))
        if ss <= s_out <= ee and (s_out - ss) <= 6.0:
            s_out = max(0.0, ss - 0.25)
            break
    for seg in transcript:
        ss = float(seg.get("start", 0.0))
        ee = float(seg.get("end", 0.0))
        if ss <= e_out <= ee and (ee - e_out) <= 6.0:
            e_out = min(duration, ee + 0.35)
            break
    return round(s_out, 2), round(max(s_out + 3.5, e_out), 2)


def _find_peak_cluster_window(
    zone_s: float,
    zone_e: float,
    target_raw_len: float,
    duration: float,
    audio_curve: list[float] | np.ndarray,
    transcript: list[dict[str, Any]],
    ctx_kws: list[str],
    non_gameplay_curve: list[float] | np.ndarray | None = None,
    hud_curve: list[float] | np.ndarray | None = None,
    excluded_ranges: list[tuple[float, float]] | None = None,
) -> tuple[float, float, float]:
    """Localiza el clúster narrativo con mayor densidad de historia/acción evitando pantallas de carga y clips excluidos."""
    z0 = max(0.0, float(zone_s))
    z1 = min(duration, float(zone_e))
    if z1 - z0 <= target_raw_len:
        s_snapped, e_snapped = _snap_chapter_boundaries(z0, z1, duration, transcript)
        return s_snapped, e_snapped, 0.55

    step = max(6.0, min(16.0, (z1 - z0) / 10.0))
    best_center = (z0 + z1) / 2.0
    best_score = -999.0
    t_cur = z0 + target_raw_len * 0.35
    while t_cur <= z1 - target_raw_len * 0.25:
        ws = max(z0, t_cur - target_raw_len * 0.5)
        we = min(z1, t_cur + target_raw_len * 0.5)
        ov_ex = _overlap_ratio_with_ranges(ws, we, excluded_ranges or [])
        a_peak = 0.35
        if len(audio_curve) > 0:
            i0 = max(0, int(math.floor(ws)))
            i1 = min(len(audio_curve), max(i0 + 1, int(math.ceil(we))))
            sl = audio_curve[i0:i1]
            if len(sl) > 0:
                a_peak = float(max(sl) * 0.6 + (sum(sl) / len(sl)) * 0.4)
        ng_mean = 0.0
        if non_gameplay_curve is not None and len(non_gameplay_curve) > 0:
            j0 = max(0, int(math.floor(ws)))
            j1 = min(len(non_gameplay_curve), max(j0 + 1, int(math.ceil(we))))
            sl_ng = non_gameplay_curve[j0:j1]
            if len(sl_ng) > 0:
                ng_mean = float(sum(sl_ng) / len(sl_ng))
        hud_peak = 0.0
        if hud_curve is not None and len(hud_curve) > 0:
            h0 = max(0, int(math.floor(ws)))
            h1 = min(len(hud_curve), max(h0 + 1, int(math.ceil(we))))
            sl_h = hud_curve[h0:h1]
            if len(sl_h) > 0:
                hud_peak = float(max(sl_h))
        exc = _scene_excerpt(transcript, ws, we)
        low = exc.lower()
        sp_score = min(1.0, len(exc) / 260.0)
        kw_score = min(1.0, (
            _count_kw_hits(low, ctx_kws) * 0.18
            + _count_kw_hits(low, CLIP_TRIGGER_PHRASES) * 0.45
            + _count_kw_hits(low, tuple(GAMING_HYPE_KEYWORDS)) * 0.16
        ))
        lobby_hits = _count_kw_hits(low, NON_GAMEPLAY_PHRASES)
        sc = (
            a_peak * 0.43
            + sp_score * 0.28
            + kw_score * 0.29
            + hud_peak * 0.45
            - ng_mean * 0.72
            - min(0.35, lobby_hits * 0.12)
            - ov_ex * 2.80
        )
        if sc > best_score:
            best_score = sc
            best_center = t_cur
        t_cur += step

    ws = max(0.0, best_center - target_raw_len * 0.52)
    we = min(duration, ws + target_raw_len)
    if we - ws < target_raw_len and ws > 0:
        ws = max(0.0, we - target_raw_len)
    ws_s, we_s = _snap_chapter_boundaries(ws, we, duration, transcript)
    return ws_s, we_s, max(0.1, best_score)


def _pick_scene_transition(default_transition: str, is_last: bool, prev_tr: str) -> str:
    if is_last:
        return "cut"
    if default_transition == "random":
        choices = [t for t in RANDOM_TRANSITION_POOL if t != prev_tr] or list(RANDOM_TRANSITION_POOL)
        return random.choice(choices)
    return default_transition


def build_youtube_recap_plan(
    project: dict[str, Any],
    target_total_sec: int = 600,
    silence_threshold: float = 1.5,
    include_hook: bool = True,
    default_transition: str = "fade",
    user_context: str = "",
    llm_config: dict[str, Any] | None = None,
    game_profile_id: str = "auto",
    clip_reuse_mode: str = "auto",
) -> dict[str, Any]:
    """Construye un guion cronológico 16:9 por capítulos narrativos respetando duración objetivo y arco de 3 actos."""
    meta = project.get("video_meta") or {}
    duration = max(10.0, float(meta.get("duration") or 0.0))
    transcript = project.get("transcript") or []
    a_info = project.get("analysis_info") or {}
    timeline = a_info.get("activity_timeline") or {}
    audio_curve = timeline.get("audio") or []
    visual_curve = timeline.get("visual") or []
    non_gameplay_curve = timeline.get("non_gameplay") or []
    hud_curve = timeline.get("hud") or []
    hud_events: list[dict[str, Any]] = list(a_info.get("hud_events") or [])
    video_name = str(project.get("video_name") or Path(str(project.get("video_path") or "video.mp4")).name)

    # Si no hay curvas guardadas, reconstruir audio y pantallas estáticas si el video existe y persistir en el objeto
    if not audio_curve and project.get("video_path") and Path(project["video_path"]).exists():
        try:
            tmp_wav = Path(project["video_path"]).parent / "_temp_recap_probe.wav"
            dur_w = _extract_audio_wav(Path(project["video_path"]), tmp_wav)
            duration = max(duration, dur_w)
            ne, bu = _compute_audio_energy(tmp_wav, bin_sec=0.5)
            if tmp_wav.exists():
                tmp_wav.unlink()
            n_sec = max(1, int(math.ceil(duration)))
            audio_curve = [
                round(min(1.5, max(float(ne[min(len(ne)-1, s*2)]), float(ne[min(len(ne)-1, s*2+1)])) * 0.65
                          + max(float(bu[min(len(bu)-1, s*2)]), float(bu[min(len(bu)-1, s*2+1)])) * 0.95), 3)
                for s in range(n_sec)
            ]
            project.setdefault("analysis_info", {}).setdefault("activity_timeline", {})["audio"] = audio_curve
        except Exception:
            audio_curve = []

    if not non_gameplay_curve and project.get("video_path") and Path(project["video_path"]).exists():
        try:
            vis_c, ng_c = _compute_visual_signals(Path(project["video_path"]), duration, bin_sec=1.0)
            if not visual_curve:
                visual_curve = [round(float(x), 3) for x in vis_c]
                project.setdefault("analysis_info", {}).setdefault("activity_timeline", {})["visual"] = visual_curve
            non_gameplay_curve = [round(float(x), 3) for x in ng_c]
            project.setdefault("analysis_info", {}).setdefault("activity_timeline", {})["non_gameplay"] = non_gameplay_curve
        except Exception:
            non_gameplay_curve = []

    effective_hint = (user_context or "").strip() or str((project.get("story_context") or {}).get("user_hint") or "").strip()
    eff_profile_id = game_profile_id if (game_profile_id and game_profile_id != "auto") else str(
        (project.get("story_context") or {}).get("profile_id") or "auto"
    )
    story_context = analyze_video_narrative_context(
        transcript=transcript,
        duration=duration,
        video_name=video_name,
        llm_config=llm_config,
        user_hint=effective_hint,
        game_profile_id=eff_profile_id,
    )
    ctx_kws = story_context.get("context_keywords") or []
    stakes_kws = story_context.get("high_stakes_terms") or []
    exclusions = _parse_user_clip_exclusions(effective_hint, project.get("clips") or [], explicit_mode=clip_reuse_mode)
    excluded_ranges: list[tuple[float, float]] = exclusions["excluded_ranges"]

    if (not timeline.get("hud_scanned")) and project.get("video_path") and Path(str(project["video_path"])).is_file():
        try:
            hud_sample_txt = f"{video_name} {effective_hint} " + " ".join(
                str(s.get("text") or "") for s in transcript[:180]
            )
            hud_prof = detect_game_profile(
                hud_sample_txt,
                preferred_profile_id=str(story_context.get("profile_id") or eff_profile_id),
            )
            hud_scan = detect_hud_and_banner_events(
                video_path=Path(str(project["video_path"])),
                duration=duration,
                profile=hud_prof,
                temp_dir=Path(str(project["video_path"])).parent,
                audio_curve=audio_curve,
                visual_curve=visual_curve,
                non_gameplay_curve=non_gameplay_curve,
            )
            hud_events = list(hud_scan.get("events") or [])
            raw_hc = hud_scan.get("event_curve")
            hud_curve = [round(float(x), 3) for x in raw_hc] if raw_hc is not None else []
            a_info_ref = project.setdefault("analysis_info", {})
            a_info_ref["hud_events"] = hud_events
            tl_ref = a_info_ref.setdefault("activity_timeline", {})
            tl_ref["hud"] = hud_curve
            tl_ref["hud_scanned"] = True
        except Exception:
            pass

    # Capítulos más continuos (90-130s brutos -> 45-85s netos) para evitar saltos bruscos de contexto
    chapter_raw_len = min(130.0, max(55.0, target_total_sec * 0.14)) if duration > 420 else min(55.0, max(5.0, duration * 0.28))
    t_early_end = min(duration * 0.22, max(4.0, min(180.0, duration * 0.14)))
    t_late_start = max(t_early_end + 4.0, min(duration - 4.0, duration * 0.78))

    def _window_audio(s_t: float, e_t: float) -> float:
        if not audio_curve:
            return 0.35
        i0 = max(0, int(math.floor(s_t)))
        i1 = min(len(audio_curve), max(i0 + 1, int(math.ceil(e_t))))
        return max(audio_curve[i0:i1], default=0.3)

    def _window_non_gameplay(s_t: float, e_t: float) -> float:
        if not non_gameplay_curve:
            return 0.0
        i0 = max(0, int(math.floor(s_t)))
        i1 = min(len(non_gameplay_curve), max(i0 + 1, int(math.ceil(e_t))))
        sl = non_gameplay_curve[i0:i1]
        return float(sum(sl) / len(sl)) if sl else 0.0

    pool: list[dict[str, Any]] = []
    cid = 1

    def _push_candidate(
        s_t: float,
        e_t: float,
        title: str,
        base_rate: int,
        clip_type: str,
        reason: str,
        arc_role: str,
    ) -> None:
        nonlocal cid
        s_c = max(0.0, float(s_t))
        e_c = min(duration, float(e_t))
        if e_c - s_c < 3.5:
            return
        exc = _scene_excerpt(transcript, s_c, e_c)
        low = exc.lower()
        ng_mean = _window_non_gameplay(s_c, e_c)
        ng_pen, is_non_gp, ng_reason = _evaluate_non_gameplay_penalty(exc, ng_mean, stakes_terms=stakes_kws)
        matched_hud = [ev for ev in hud_events if s_c - 4.0 <= float(ev.get("time", -1.0)) <= e_c + 3.0]
        if matched_hud:
            is_non_gp = False

        ctx_bonus = min(22, _count_kw_hits(low, ctx_kws) * 5)
        clip_trig_bonus = min(24, _count_kw_hits(low, CLIP_TRIGGER_PHRASES) * 14)
        stakes_bonus = min(18, _count_kw_hits(low, stakes_kws) * 7)
        hud_bonus = min(28, 16 + len(matched_hud) * 6) if matched_hud else 0
        prem_bonus = min(24, _count_kw_hits(low, PREMISE_KEYWORDS) * 6) if arc_role == "inicio" else 0
        end_bonus = min(28, _count_kw_hits(low, ENDING_KEYWORDS) * 7) if arc_role == "desenlace" else 0
        speech_bonus = 8 if len(exc) >= 35 else 0
        ng_deduction = int(round(ng_pen * 38)) if (is_non_gp or (ng_pen >= 0.40 and not matched_hud)) else 0
        excl_ov = _overlap_ratio_with_ranges(s_c, e_c, excluded_ranges)
        excl_deduction = int(round(excl_ov * 65)) if excl_ov >= 0.22 else 0
        final_rate = min(100, max(4, int(base_rate + ctx_bonus + clip_trig_bonus + stakes_bonus + hud_bonus + prem_bonus + end_bonus + speech_bonus - ng_deduction - excl_deduction)))

        pool.append({
            "cand_id": f"rc_{cid:02d}",
            "title": title,
            "start": round(s_c, 2),
            "end": round(e_c, 2),
            "rate": final_rate,
            "clip_type": clip_type,
            "reason": ng_reason if is_non_gp else reason,
            "arc_role": arc_role,
            "non_gameplay_ratio": round(ng_mean, 3),
            "is_non_gameplay": is_non_gp,
            "excluded_overlap": round(excl_ov, 3),
            "overlaps_excluded": excl_ov >= 0.22,
            "hud_events": matched_hud,
            "excerpt": exc[:900],
        })
        cid += 1

    # 1. Clips virales existentes (solo si NO fueron excluidos por el usuario o Contexto)
    for c in (project.get("clips") or []):
        cs = float(c.get("start", 0.0))
        ce = float(c.get("end", cs + 30.0))
        if _overlap_ratio_with_ranges(cs, ce, excluded_ranges) >= 0.22:
            continue
        role = "inicio" if cs <= t_early_end else ("desenlace" if ce >= t_late_start else "desarrollo")
        _push_candidate(
            cs, ce,
            c.get("title") or "Momento destacado",
            int(c.get("rate") or 72),
            c.get("clip_type") or "Momento",
            c.get("reason") or "Momento viral detectado",
            role,
        )

    # 2. Acto 1: INICIO / PREMISA (saltando pantallas de carga o lobby inicial largo si hay gameplay activo)
    early_segs = [s for s in transcript if float(s.get("start", 0.0)) <= t_early_end]
    early_anchor = float(early_segs[0]["start"]) if early_segs else 0.0
    if non_gameplay_curve and duration > 40.0 and _window_non_gameplay(early_anchor, min(duration, early_anchor + chapter_raw_len)) >= 0.58:
        search_limit = min(int(duration * 0.45), len(non_gameplay_curve) - 1)
        for sec_s in range(max(0, int(early_anchor)), max(1, search_limit)):
            if non_gameplay_curve[sec_s] < 0.42:
                early_anchor = float(sec_s)
                break
    early_end = min(max(t_early_end, early_anchor + chapter_raw_len), duration)
    if early_end - early_anchor < min(duration, 10.0):
        early_anchor = 0.0
        early_end = min(duration, max(min(duration, chapter_raw_len), t_early_end))
    es_s, es_e = _snap_chapter_boundaries(early_anchor, early_end, duration, transcript)
    _push_candidate(
        es_s,
        es_e,
        f"Inicio: Premisa ({story_context.get('game', 'Gameplay')})",
        78,
        "Premisa / Inicio",
        "Presenta el objetivo, reglas o contexto del video",
        "inicio",
    )

    # 3. Acto 3: DESENLACE / CLÍMAX FINAL (~22% del presupuesto con capítulos conectados hasta el cierre)
    late_span = max(0.0, duration - t_late_start)
    if duration - t_late_start >= 3.5:
        n_end_bins = max(2, min(6, int(math.ceil((target_total_sec * 0.25) / max(30.0, chapter_raw_len * 0.55))))) if duration > 240 else 1
        end_bin_w = late_span / float(n_end_bins)
        for eb in range(n_end_bins):
            ez0 = t_late_start + eb * end_bin_w
            ez1 = min(duration, ez0 + max(end_bin_w, chapter_raw_len))
            if eb == n_end_bins - 1:
                cs_e, ce_e = max(t_late_start, duration - chapter_raw_len), duration
                cs_e, ce_e = _snap_chapter_boundaries(cs_e, ce_e, duration, transcript)
                lbl = "Desenlace: Clímax y final del reto"
                b_rate = int(round(82 + min(1.0, _window_audio(cs_e, ce_e)) * 16))
            else:
                cs_e, ce_e, pk = _find_peak_cluster_window(
                    ez0, ez1, chapter_raw_len, duration, audio_curve, transcript, ctx_kws,
                    non_gameplay_curve=non_gameplay_curve,
                    hud_curve=hud_curve,
                    excluded_ranges=excluded_ranges,
                )
                lbl = f"Recta final ({_fmt_mmss(cs_e)})"
                b_rate = int(round(70 + min(1.0, pk) * 20))
            _push_candidate(
                cs_e, ce_e, lbl, b_rate, "Desenlace / Final",
                "Progresión directa hacia el clímax y resolución final", "desenlace",
            )

    # 4. Acto 2: DESARROLLO en capítulos agrupados (sin límite fijo de 14 para poder cubrir 15-30 min)
    mid_span = max(0.0, t_late_start - t_early_end)
    if duration > 30 and mid_span >= 10.0:
        est_ratio = 0.52
        needed_raw = (target_total_sec * 1.45) / est_ratio
        n_bins = min(56, max(4, int(math.ceil(needed_raw / max(28.0, chapter_raw_len)))))
        bin_w = mid_span / float(n_bins)
        for b in range(n_bins):
            bs = t_early_end + b * bin_w
            be = min(t_late_start + 5.0, bs + max(bin_w, chapter_raw_len))
            if be - bs < 5.0:
                continue
            cs_m, ce_m, pk = _find_peak_cluster_window(
                bs, be, chapter_raw_len, duration, audio_curve, transcript, ctx_kws,
                non_gameplay_curve=non_gameplay_curve,
                hud_curve=hud_curve,
                excluded_ranges=excluded_ranges,
            )
            _push_candidate(
                cs_m,
                ce_m,
                f"Desarrollo ({_fmt_mmss(cs_m)})",
                int(round(54 + min(1.0, pk) * 34)),
                "Desarrollo",
                "Capítulo de progresión y acción continua",
                "desarrollo",
            )

    # Inyectar capítulos dedicados para eventos HUD/Banners críticos aún no cubiertos
    for ev in sorted(hud_events, key=lambda e: float(e.get("weight", 0.0)), reverse=True)[:8]:
        t_ev = float(ev.get("time", 0.0))
        already_cov = any(
            float(it["start"]) - 2.0 <= t_ev <= float(it["end"]) + 2.0 and not it.get("is_non_gameplay")
            for it in pool
        )
        if already_cov:
            continue
        lead_s = float(ev.get("lead_s", 60.0))
        tail_s = float(ev.get("tail_s", 10.0))
        ev_s = max(0.0, t_ev - max(lead_s, 60.0))
        ev_e = min(duration, t_ev + max(tail_s, 10.0))
        ev_s, ev_e = _snap_chapter_boundaries(ev_s, ev_e, duration, transcript)
        role_ev = "inicio" if ev_s <= t_early_end else ("desenlace" if ev_e >= t_late_start else "desarrollo")
        ev_label = str(ev.get("label") or ev.get("type") or "Evento crítico HUD")
        _push_candidate(
            ev_s,
            ev_e,
            f"Momento clave: {ev_label}"[:72],
            int(round(78 + min(1.0, float(ev.get("weight", 0.9))) * 16)),
            "HUD / Banner IA",
            f"Detectado en pantalla: {ev_label}",
            role_ev,
        )

    # Verificación visual opcional en candidatos dudosos si el modelo soporta visión
    if project.get("video_path") and Path(str(project["video_path"])).is_file():
        vis_res = _verify_screens_with_vision_llm(
            Path(str(project["video_path"])), pool, str(story_context.get("profile_id") or "auto"), llm_config
        )
        if vis_res:
            for item in pool:
                st = vis_res.get(str(item["cand_id"]))
                if st in ("loading_screen", "main_menu", "lobby_queue"):
                    item["is_non_gameplay"] = True
                    item["non_gameplay_ratio"] = max(float(item.get("non_gameplay_ratio", 0.0)), 0.92)
                    item["rate"] = max(8, int(item["rate"]) - 32)

    # Curación narrativa con LLM local si está disponible
    llm_picks = _curate_recap_with_llm(pool, story_context, target_total_sec, llm_config or {}, exclusions_info=exclusions)
    if llm_picks:
        for item in pool:
            pk = llm_picks.get(item["cand_id"])
            if pk:
                bonus_llm = 4 if item.get("is_non_gameplay") else 18
                item["rate"] = min(100, item["rate"] + bonus_llm)
                item["llm_picked"] = True
                role_p = str(pk.get("arc_role") or "").strip().lower()
                if role_p in ("inicio", "desarrollo", "desenlace"):
                    item["arc_role"] = role_p
                if pk.get("titulo"):
                    item["title"] = str(pk["titulo"]).strip()[:72]
                if pk.get("motivo"):
                    item["reason"] = str(pk["motivo"]).strip()[:140]

    # Selección estructurada en 3 actos garantizados + cumplimiento de duración objetivo
    chosen: list[dict[str, Any]] = []
    acc_net = 0.0
    hook_est = 9.0 if include_hook else 0.0

    def _effective_total() -> float:
        ov = max(0, len(chosen)) * (0.0 if default_transition == "cut" else 0.45)
        return max(0.0, acc_net + hook_est - ov)

    def _try_add(item: dict[str, Any]) -> bool:
        nonlocal acc_net
        s_t = max(0.0, float(item["start"]))
        e_t = min(duration, float(item["end"]))
        if e_t - s_t < 3.5:
            return False
        if _overlaps_chosen(s_t, e_t, chosen):
            return False
        kept, net_dur, cuts = trim_internal_silences(
            s_t,
            e_t,
            transcript,
            audio_curve,
            visual_curve,
            silence_threshold=silence_threshold,
            hud_curve=hud_curve,
        )
        chosen.append({
            **item,
            "start": round(s_t, 2),
            "end": round(e_t, 2),
            "kept_ranges": kept,
            "net_duration": net_dur,
            "silence_cuts": cuts,
        })
        acc_net += net_dur
        return True

    inicio_cands = sorted(
        [c for c in pool if c["arc_role"] == "inicio"],
        key=lambda x: (not bool(x.get("overlaps_excluded")), not bool(x.get("is_non_gameplay")), bool(x.get("llm_picked")), x["rate"], -x["start"]),
        reverse=True,
    )
    desenlace_cands = sorted(
        [c for c in pool if c["arc_role"] == "desenlace"],
        key=lambda x: (not bool(x.get("overlaps_excluded")), not bool(x.get("is_non_gameplay")), bool(x.get("llm_picked")), x["rate"], x["end"]),
        reverse=True,
    )
    dev_cands = sorted(
        [c for c in pool if c["arc_role"] == "desarrollo"],
        key=lambda x: (not bool(x.get("overlaps_excluded")), not bool(x.get("is_non_gameplay")), bool(x.get("llm_picked")), x["rate"]),
        reverse=True,
    )

    # Reservar Inicio (1, evitando que pantallas estáticas consuman minutos) y Desenlace (~22% activo)
    for ic in inicio_cands:
        if _try_add(ic):
            break

    end_budget = max(25.0, target_total_sec * 0.22)
    end_acc = 0.0
    for dc in [c for c in desenlace_cands if not c.get("is_non_gameplay")] + [c for c in desenlace_cands if c.get("is_non_gameplay")]:
        if end_acc >= end_budget and len([c for c in chosen if c["arc_role"] == "desenlace"]) >= 1:
            break
        if dc.get("is_non_gameplay") and end_acc >= 20.0:
            continue
        if _try_add(dc):
            end_acc += chosen[-1]["net_duration"]

    # Llenar primero exclusivamente con capítulos NUEVOS de GAMEPLAY ACTIVO (sin clips excluidos ni pantallas de carga/lobby)
    fresh_active_fill = [
        c for c in (dev_cands + desenlace_cands + inicio_cands)
        if not c.get("is_non_gameplay") and not c.get("overlaps_excluded")
    ]
    for cand in fresh_active_fill:
        if _effective_total() >= target_total_sec and len(chosen) >= 3:
            break
        _try_add(cand)

    # Si no alcanza la duración deseada, llenar primero con gameplay activo restante (solo si <75% sin exclusión o <55% con exclusión)
    fill_floor = 0.55 if excluded_ranges else 0.85
    if _effective_total() < target_total_sec * fill_floor:
        rem_active = [c for c in (dev_cands + desenlace_cands + inicio_cands) if not c.get("is_non_gameplay") and c.get("overlaps_excluded")]
        for cand in rem_active:
            if _effective_total() >= target_total_sec and len(chosen) >= 3:
                break
            _try_add(cand)

    # Solo usar candidatos con pantalla estática/lobby como último recurso si aún falta
    if _effective_total() < target_total_sec * 0.70:
        fallback_fill = [c for c in (dev_cands + desenlace_cands) if c.get("is_non_gameplay") and not c.get("overlaps_excluded")]
        for cand in fallback_fill:
            if _effective_total() >= target_total_sec and len(chosen) >= 3:
                break
            _try_add(cand)

    # Pase de cumplimiento de duración: si aún falta (>8% debajo del objetivo) y el video original es más largo,
    # expandir capítulos existentes hacia los lados sin solapar vecinos (mejora además la continuidad narrativa)
    if _effective_total() < target_total_sec * 0.92 and duration > target_total_sec * 1.05 and chosen:
        chosen.sort(key=lambda x: x["start"])
        for round_i in range(3):
            if _effective_total() >= target_total_sec * 0.96:
                break
            grew = False
            for idx_c, ch in enumerate(chosen):
                if _effective_total() >= target_total_sec * 0.98:
                    break
                prev_end = (chosen[idx_c - 1]["end"] + 2.0) if idx_c > 0 else 0.0
                next_start = (chosen[idx_c + 1]["start"] - 2.0) if idx_c + 1 < len(chosen) else duration
                ns = max(prev_end, ch["start"] - 25.0)
                ne = min(next_start, ch["end"] + 30.0)
                if ne - ns > (ch["end"] - ch["start"]) + 6.0:
                    ns_s, ne_s = _snap_chapter_boundaries(ns, ne, duration, transcript)
                    ns_s = max(prev_end, ns_s)
                    ne_s = min(next_start, ne_s)
                    kept, net_dur, cuts = trim_internal_silences(
                        ns_s, ne_s, transcript, audio_curve, visual_curve, silence_threshold=silence_threshold
                    )
                    if net_dur > ch["net_duration"] + 2.0:
                        acc_net += (net_dur - ch["net_duration"])
                        ch["start"] = round(ns_s, 2)
                        ch["end"] = round(ne_s, 2)
                        ch["kept_ranges"] = kept
                        ch["net_duration"] = net_dur
                        ch["silence_cuts"] = cuts
                        grew = True
            if not grew:
                break

    # Ordenar cronológicamente: Inicio -> Desarrollo -> Desenlace
    chosen.sort(key=lambda x: x["start"])

    arc_labels = {
        "inicio": "INICIO · Premisa",
        "desarrollo": "DESARROLLO",
        "desenlace": "DESENLACE · Final",
    }

    scenes: list[dict[str, Any]] = []
    if include_hook and chosen:
        hook_pool = (
            [c for c in chosen if c["arc_role"] != "inicio" and not c.get("is_non_gameplay")]
            or [c for c in chosen if not c.get("is_non_gameplay")]
            or chosen
        )
        best_clip = max(hook_pool, key=lambda x: x["rate"])
        hk_start = best_clip["start"]
        if best_clip["kept_ranges"]:
            r0 = best_clip["kept_ranges"][len(best_clip["kept_ranges"]) // 2]
            hk_start = r0[0]
        hk_end = min(best_clip["end"], hk_start + 9.0)
        if hk_end - hk_start < 4.0:
            hk_end = min(best_clip["end"], hk_start + 6.0)
        scenes.append({
            "id": "recap_hook_00",
            "title": f"🔥 Hook: {best_clip['title'][:44]}",
            "is_hook": True,
            "arc_role": "hook",
            "arc_label": "HOOK · Teaser",
            "start": round(hk_start, 2),
            "end": round(hk_end, 2),
            "trim_silences": False,
            "kept_ranges": [[round(hk_start, 2), round(hk_end, 2)]],
            "net_duration": round(hk_end - hk_start, 2),
            "silence_cuts": 0,
            "rate": best_clip["rate"],
            "clip_type": "Hook Inicial",
            "transition": _pick_scene_transition(default_transition if default_transition != "cut" else "fadewhite", False, ""),
            "transition_dur": 0.45,
            "transition_sfx": None,
            "hooks": [],
            "images": [],
            "titles": [{"text": "MÁS ADELANTE EN ESTE VIDEO...", "start": 0.3, "end": max(2.5, round(hk_end - hk_start - 0.5, 1)), "x_pct": 50, "y_pct": 14, "font": "Arial Black", "size": 52, "color": "#FACC15", "bg_color": "#051424", "bg_opacity": 80}],
            "sfx": [],
        })

    prev_tr = scenes[-1]["transition"] if scenes else ""
    for idx, ch in enumerate(chosen, start=1):
        role = ch.get("arc_role") or "desarrollo"
        tr_sc = _pick_scene_transition(default_transition, idx >= len(chosen), prev_tr)
        prev_tr = tr_sc
        scenes.append({
            "id": f"recap_sc_{idx:02d}",
            "title": ch["title"],
            "is_hook": False,
            "arc_role": role,
            "arc_label": arc_labels.get(role, "DESARROLLO"),
            "start": ch["start"],
            "end": ch["end"],
            "trim_silences": True,
            "kept_ranges": ch["kept_ranges"],
            "net_duration": ch["net_duration"],
            "silence_cuts": ch["silence_cuts"],
            "rate": ch["rate"],
            "clip_type": ch["clip_type"],
            "transition": tr_sc,
            "transition_dur": 0.45,
            "transition_sfx": None,
            "hooks": [],
            "images": [],
            "titles": [],
            "sfx": [],
        })

    return {
        "target_duration": int(target_total_sec),
        "silence_threshold": float(silence_threshold),
        "include_hook": bool(include_hook),
        "default_transition": default_transition,
        "auto_play": True,
        "sub_mode": "catchy",
        "sub_style": "dinamico",
        "sub_override": {},
        "music": None,
        "orig_volume": 1.0,
        "exported_path": "",
        "game_profile_id": story_context.get("profile_id", "auto"),
        "user_context": effective_hint,
        "clip_reuse_mode": exclusions["mode"],
        "excluded_clips_count": len(excluded_ranges),
        "story_context": story_context,
        "scenes": scenes,
    }
