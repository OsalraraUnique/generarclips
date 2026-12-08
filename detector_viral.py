import gc
import json
import math
import random
import re
import subprocess
import urllib.error
import urllib.request
import wave
from pathlib import Path
from typing import Any, Callable

import numpy as np
from faster_whisper import WhisperModel
from game_profiles import CLIP_TRIGGER_PHRASES, detect_game_profile
from proyectos import DEFAULT_EDITORIAL_PROMPT, DEFAULT_RECAP_PROMPT, registrar_cuda_dlls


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


def _extract_audio_wav(video_path: Path, wav_path: Path) -> float:
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(video_path),
            "-vn",
            "-ac", "1",
            "-ar", "16000",
            "-c:a", "pcm_s16le",
            str(wav_path),
        ],
        capture_output=True,
        check=True,
    )
    with wave.open(str(wav_path), "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate() or 16000
        return frames / float(rate)


def _compute_audio_energy(wav_path: Path, bin_sec: float = 0.5) -> tuple[np.ndarray, np.ndarray]:
    """Calcula envolvente RMS por ventana y picos súbitos (burst) respecto al contexto reciente."""
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate() or 16000
        n_frames = wf.getnframes()
        raw = wf.readframes(n_frames)

    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    step = max(1, int(sr * bin_sec))
    total_bins = max(1, math.ceil(len(samples) / step))
    pad = total_bins * step - len(samples)
    if pad > 0:
        samples = np.pad(samples, (0, pad))

    blocks = samples.reshape(total_bins, step)
    rms = np.sqrt(np.mean(blocks * blocks, axis=1) + 1e-10)

    # Normalización robusta con percentiles para no depender del volumen base del micrófono
    p10 = float(np.percentile(rms, 10))
    p95 = float(np.percentile(rms, 95))
    span = max(1e-4, p95 - p10)
    norm_energy = np.clip((rms - p10) / span, 0.0, 1.5)

    # Contraste contra mediana móvil de ~6 segundos previos (detecta gritos/explosiones tras silencio)
    win = max(4, int(6.0 / bin_sec))
    burst = np.zeros_like(norm_energy)
    for i in range(len(norm_energy)):
        start_i = max(0, i - win)
        baseline = float(np.median(norm_energy[start_i:i + 1]))
        burst[i] = max(0.0, float(norm_energy[i]) - baseline)

    return norm_energy, burst


def _compute_visual_activity(video_path: Path, duration: float, bin_sec: float = 1.0) -> np.ndarray:
    """Detecta cambios visuales bruscos usando solo keyframes para mantenerse muy rápido en VODs largos."""
    n_bins = max(1, int(math.ceil(duration / bin_sec)))
    activity = np.zeros(n_bins, dtype=np.float32)
    try:
        proc = subprocess.run(
            [
                "ffmpeg",
                "-skip_frame", "nokey",
                "-i", str(video_path),
                "-vf", "scale=160:90,select='gt(scene,0.22)',showinfo",
                "-an",
                "-f", "null",
                "-",
            ],
            capture_output=True,
            text=True,
            errors="ignore",
            timeout=90,
        )
        for line in proc.stderr.splitlines():
            if "pts_time:" in line:
                m = re.search(r"pts_time:([0-9]+(?:\.[0-9]+)?)", line)
                if m:
                    t = float(m.group(1))
                    idx = min(n_bins - 1, max(0, int(t / bin_sec)))
                    activity[idx] += 1.0
    except Exception:
        return activity

    if np.max(activity) > 0:
        activity = np.clip(activity / max(1.0, float(np.percentile(activity[activity > 0], 90))), 0.0, 1.5)
    return activity


def _fmt_mmss(sec: float) -> str:
    s = max(0, int(sec))
    if s >= 3600:
        return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}"
    return f"{s // 60:02d}:{s % 60:02d}"


def _transcribe_full_video(
    wav_path: Path,
    duration: float,
    idioma: str = "es",
    whisper_size: str = "small",
    on_progress: Callable[[str, int], None] | None = None,
) -> tuple[list[dict[str, Any]], str]:
    registrar_cuda_dlls()
    device_used = "cuda/float16"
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
    try:
        model = WhisperModel(whisper_size, device="cuda", compute_type="float16")
    except Exception as e:
        cuda_error = str(e)
        device_used = "cpu/int8"
        if on_progress:
            on_progress(f"CUDA no disponible ({cuda_error[:80]}), usando CPU/int8...", 45)
        model = WhisperModel(whisper_size, device="cpu", compute_type="int8")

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
                model = WhisperModel(whisper_size, device="cpu", compute_type="int8")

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
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Construye curvas por segundo (0..duration) de energía, ritmo/emoción verbal, jerga del modo y pedidos de clip."""
    n_sec = max(1, int(math.ceil(duration)))
    audio_curve = np.zeros(n_sec, dtype=np.float32)
    speech_curve = np.zeros(n_sec, dtype=np.float32)
    hype_curve = np.zeros(n_sec, dtype=np.float32)
    visual_curve = np.zeros(n_sec, dtype=np.float32)

    jargon_l = [k.lower() for k in (profile_jargon or []) if k]
    stakes_l = [k.lower() for k in (high_stakes_terms or []) if k]

    # Remuestrear energía de 0.5s a 1.0s tomando el máximo por segundo
    for s in range(n_sec):
        b0 = min(len(norm_energy) - 1, s * 2)
        b1 = min(len(norm_energy) - 1, s * 2 + 1)
        e_val = max(float(norm_energy[b0]), float(norm_energy[b1]))
        b_val = max(float(burst[b0]), float(burst[b1]))
        audio_curve[s] = min(1.5, e_val * 0.65 + b_val * 0.95)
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
) -> tuple[int, int]:
    """Construye una mini-historia Setup -> Tensión -> Payoff (priorizando 60-90s y gancho en los primeros 3s)."""
    eff_min = min(min_dur, max(10, int(duration)))
    eff_target = min(max_dur, max(eff_min, target_dur))

    # Si el pico coincide con un pedido explícito de clip ("¿lo grabaste?", "clip"), capturar más tramo previo a la reacción
    near_trigger = any(
        abs(float(seg.get("start", 0)) - center_t) <= 6.0 and any(ph in str(seg.get("text", "")).lower() for ph in CLIP_TRIGGER_PHRASES)
        for seg in transcript
    )
    anchor_ratio = 0.72 if near_trigger else 0.62
    raw_start = max(0.0, center_t - eff_target * anchor_ratio)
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
        best_end = min(duration, best_start + eff_target)
        best_end_score = 999.0
        for seg in transcript:
            cand_end = min(duration, seg["end"] + 0.5)
            span = cand_end - best_start
            if eff_min <= span <= max_dur and cand_end >= center_t + 6.0:
                dist = abs(span - eff_target)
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
) -> dict[str, str]:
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

    title = _build_heuristic_title(excerpt, tags, rank)
    alt_title = f"[{clip_type.upper()}] {title}"[:68]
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


def _rerank_with_local_llm(
    candidates: list[dict[str, Any]],
    llm_config: dict[str, Any],
    story_context: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], bool, str]:
    """Envía los candidatos a un LLM local (Ollama u OpenAI-compatible) usando el prompt editorial."""
    if not llm_config.get("enabled", True):
        return candidates, False, "LLM local desactivado en configuración."

    model = str(llm_config.get("model", "qwen2.5:7b")).strip() or "qwen2.5:7b"
    editorial_prompt = str(llm_config.get("editorial_prompt") or DEFAULT_EDITORIAL_PROMPT).strip()
    ctx_block = ""
    if story_context:
        ctx_block = (
            f"Contexto del video detectado -> Juego: {story_context.get('game', '')} | "
            f"Categoría: {story_context.get('genre', '')} | Modalidad: {story_context.get('mode', '')}\n"
            f"Reglas y jerga del modo: {story_context.get('rules_summary', '')}\n"
            f"Premisa: {story_context.get('premise', '')} | Desenlace: {story_context.get('ending', '')}\n"
            "Nota: Si el jugador menciona 'clip', 'lo grabaste', 'estás grabando', 'para TikTok' o similar, priorízalo altamente.\n\n"
        )

    def _evaluar_lote(lote: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
        compact_cands = [
            {
                "id": c["id"],
                "inicio_seg": c["start"],
                "fin_seg": c["end"],
                "duracion_seg": c["duration"],
                "score_senales": c["signal_score"],
                "senales": c["tags"],
                "transcripcion": c["excerpt"][:850],
            }
            for c in lote
        ]

        prompt = (
            f"{editorial_prompt}\n\n"
            f"{ctx_block}"
            "Evalúa cada candidato y devuelve EXCLUSIVAMENTE un JSON válido con esta estructura exacta:\n"
            '{"clips": [{"id": "...", "llm_score": 0-100, "tipo": "Clutch|Fail|Bug|Reto|Troleo|Rage|Reacción|Secreto|Noob vs Pro|Historia", '
            '"titulo": "título viral corto en español (máx 58 chars)", '
            '"titulo_clickbait": "título alternativo gaming clickbait", '
            '"hook": "frase o acción exacta de entrada (primeros 3s)", '
            '"final": "frase o remate de cierre", '
            '"estructura": "Setup -> Tensión -> Payoff breve", '
            '"razon": "emoción que activa y por qué viraliza", '
            '"frase_subtitulo": "frase corta para subtítulo grande en pantalla", '
            '"riesgo": "Bajo|Medio|Alto", '
            '"necesita_contexto": false, '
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
        # Procesar en lotes de 10 para mantener respuestas JSON estables en modelos 7B locales
        for i in range(0, len(candidates), 10):
            lote_res = _evaluar_lote(candidates[i : i + 10])
            evaluations.update(lote_res)

        if not evaluations:
            return candidates, False, "El LLM local no devolvió evaluaciones válidas; se usó score de señales."

        for c in candidates:
            ev = evaluations.get(str(c["id"]))
            if not ev:
                continue
            try:
                llm_score = max(0, min(100, int(round(float(ev.get("llm_score", c["signal_score"]))))))
            except Exception:
                llm_score = c["signal_score"]
            c["llm_score"] = llm_score
            c["rate"] = int(round(0.40 * c["signal_score"] + 0.60 * llm_score))
            if ev.get("titulo"):
                c["title"] = str(ev["titulo"]).strip()[:72]
            if ev.get("titulo_clickbait"):
                c["alt_title"] = str(ev["titulo_clickbait"]).strip()[:80]
            if ev.get("tipo"):
                c["clip_type"] = str(ev["tipo"]).strip()[:24]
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
            if ev.get("riesgo"):
                c["risk"] = str(ev["riesgo"]).strip()[:16]
            if ev.get("prioridad"):
                c["priority_tag"] = str(ev["prioridad"]).strip()[:32]
            if "necesita_contexto" in ev:
                c["needs_context"] = bool(ev.get("necesita_contexto"))
            if "payoff_visual" in ev:
                c["has_payoff"] = bool(ev.get("payoff_visual"))

        return candidates, True, f"Evaluación editorial híbrida completada con {model}."
    except Exception as e:
        return candidates, False, f"LLM local no disponible ({e}); usando análisis editorial por señales locales."


def _build_heuristic_title(excerpt: str, tags: list[str], rank: int) -> str:
    if excerpt:
        sentences = [s.strip() for s in re.split(r"[.!?¡¿\n]+", excerpt) if len(s.strip()) >= 6]
        best = ""
        for s in sentences:
            if not _es_intro_debil(s) and any(kw in s.lower() for kw in GAMING_HYPE_KEYWORDS):
                best = s
                break
        if not best and sentences:
            best = max(sentences, key=lambda x: min(len(x), 48))
        if best:
            clean = best[:56].strip()
            if len(best) > 56:
                clean = clean.rsplit(" ", 1)[0] + "..."
            return clean
    if tags:
        return f"Momento destacado #{rank}: {tags[0]}"
    return f"Clip viral #{rank}"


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
    on_progress: Callable[[str, int], None] | None = None,
) -> dict[str, Any]:
    """Ejecuta el pipeline completo de detección viral y devuelve transcripción + clips rankeados."""
    def report(msg: str, pct: int) -> None:
        if on_progress:
            on_progress(msg, pct)

    temp_dir.mkdir(parents=True, exist_ok=True)
    wav_path = temp_dir / "analysis_audio.wav"

    report("Extrayendo pista de audio completa...", 10)
    duration = _extract_audio_wav(video_path, wav_path)

    report("Analizando picos de energía y reacciones de audio...", 24)
    norm_energy, burst = _compute_audio_energy(wav_path, bin_sec=0.5)

    report("Escaneando intensidad visual y cambios de escena...", 34)
    visual = _compute_visual_activity(video_path, duration, bin_sec=1.0)

    report(f"Transcribiendo con Whisper ({whisper_size})...", 45)
    transcript, device_used = _transcribe_full_video(
        wav_path,
        duration=duration,
        idioma=idioma,
        whisper_size=whisper_size,
        on_progress=on_progress,
    )

    sample_text = f"{video_path.name} " + " ".join(str(s.get("text") or "") for s in transcript[:180])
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
    )

    n_sec = len(audio_curve)
    # Suavizado por ventana de ~18s para hallar zonas sostenidas de acción/diálogo + pico
    win_r = 9
    combined = (
        audio_curve * 0.36
        + speech_curve * 0.24
        + hype_curve * 0.28
        + visual_curve * 0.12
    )
    smoothed = np.convolve(combined, np.ones(win_r * 2 + 1) / (win_r * 2 + 1), mode="same")
    instant_score = combined * 0.55 + smoothed * 0.45

    # Ordenar segundos candidatos de mayor a menor y construir ventanas no solapadas
    order = np.argsort(-instant_score)
    max_candidates_for_llm = min(24, max(num_clips + 5, num_clips))
    selected_windows: list[tuple[int, int, float]] = []

    for sec_idx in order:
        if len(selected_windows) >= max_candidates_for_llm:
            break
        s_t, e_t = _snap_window_to_transcript(
            float(sec_idx), duration, transcript, audio_curve, min_dur, target_dur, max_dur
        )
        # Evitar solapamiento > 25% con clips ya elegidos
        overlaps = False
        for prev_s, prev_e, _ in selected_windows:
            inter = max(0, min(e_t, prev_e) - max(s_t, prev_s))
            shortest = max(1, min(e_t - s_t, prev_e - prev_s))
            if inter / float(shortest) > 0.25 or abs(s_t - prev_s) < 15:
                overlaps = True
                break
        if not overlaps:
            selected_windows.append((s_t, e_t, float(instant_score[sec_idx])))

    if not selected_windows and duration > 0:
        selected_windows.append((0, max(1, min(max_dur, int(duration))), 0.5))

    max_raw = max((w[2] for w in selected_windows), default=1.0) or 1.0
    base_settings = dict(default_clip_settings or {})

    candidates: list[dict[str, Any]] = []
    for idx, (s_t, e_t, raw_val) in enumerate(selected_windows, start=1):
        sl = slice(max(0, s_t), min(n_sec, max(s_t + 1, e_t)))
        a_peak = float(np.max(audio_curve[sl]))
        s_mean = float(np.mean(speech_curve[sl]))
        h_peak = float(np.max(hype_curve[sl]))
        v_peak = float(np.max(visual_curve[sl]))

        tags: list[str] = []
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

        # Normalizar score de señales en escala 48..96 para mantener diferenciación clara
        rel = min(1.0, raw_val / max_raw)
        sig_score = int(round(48 + rel * 47))

        clip_segs = [
            seg for seg in transcript
            if seg["end"] >= s_t and seg["start"] <= e_t
        ]
        excerpt = " ".join(seg["text"] for seg in clip_segs).strip()
        ex_low = excerpt.lower()
        if any(ph in ex_low for ph in CLIP_TRIGGER_PHRASES):
            tags.insert(0, "Clip Pedido")
            sig_score = min(99, sig_score + 8)
        elif any(sk in ex_low for sk in (pre_profile.get("high_stakes_terms") or ())):
            tags.append(pre_profile.get("game", "Modo"))
            sig_score = min(98, sig_score + 4)
        meta_ed = _classify_clip_heuristically(clip_segs, tags, idx)
        reason = f"Detectado por: {', '.join(tags)}."

        candidates.append({
            "id": f"clip_{idx:02d}",
            "title": meta_ed["title"],
            "alt_title": meta_ed["alt_title"],
            "clip_type": meta_ed["clip_type"],
            "hook": meta_ed["hook"],
            "end_line": meta_ed["end_line"],
            "narrative": meta_ed["narrative"],
            "big_caption": meta_ed["big_caption"],
            "risk": meta_ed["risk"],
            "priority_tag": meta_ed["priority_tag"],
            "needs_context": meta_ed["risk"] != "Bajo",
            "has_payoff": a_peak >= 0.65 or h_peak >= 0.4,
            "start": s_t,
            "end": e_t,
            "duration": e_t - s_t,
            "rate": sig_score,
            "signal_score": sig_score,
            "llm_score": None,
            "tags": tags,
            "reason": reason,
            "excerpt": excerpt[:1200],
            "exported_path": "",
            # Config editable por clip
            "settings": dict(base_settings),
        })

    report("Analizando contexto narrativo del video (juego, modalidad e historia)...", 80)
    story_context = analyze_video_narrative_context(
        transcript=transcript,
        duration=duration,
        video_name=video_path.name,
        llm_config=llm_config,
        game_profile_id=game_profile_id,
    )

    report("Evaluando títulos y ranking con LLM local (si está activo)...", 86)
    candidates, llm_used, llm_status = _rerank_with_local_llm(
        candidates, llm_config or {}, story_context=story_context
    )

    # Ordenar por rate descendente y recortar a num_clips
    candidates.sort(key=lambda c: (c["rate"], c["signal_score"]), reverse=True)
    final_clips = candidates[: max(1, int(num_clips))]
    for rank, clip in enumerate(final_clips, start=1):
        clip["rank"] = rank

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
            "llm_used": llm_used,
            "llm_status": llm_status,
            "segments_count": len(transcript),
            "story_context": story_context,
            "activity_timeline": {
                "audio": [round(float(x), 3) for x in audio_curve],
                "visual": [round(float(x), 3) for x in visual_curve],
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
) -> tuple[list[list[float]], float, int]:
    """Recorta silencios internos mayores a silence_threshold (s), conservando voz y picos de acción del juego."""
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

    # Conservar también acción del juego; si no hay transcripción todavía, bajar umbral para no cortar voz normal
    a_thr = 0.50 if has_speech_in_window else 0.20
    v_thr = 0.60 if has_speech_in_window else 0.45
    for sec in range(int(math.floor(s0)), min(len(audio_curve), int(math.ceil(e0)))):
        a_val = float(audio_curve[sec]) if sec < len(audio_curve) else 0.0
        v_val = float(visual_curve[sec]) if sec < len(visual_curve) else 0.0
        if a_val >= a_thr or v_val >= v_thr:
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
) -> dict[str, dict[str, Any]]:
    """Pide al LLM local que elija las escenas que mejor cuentan Inicio, Desarrollo y Desenlace."""
    if not llm_config.get("enabled", True) or not candidates:
        return {}

    recap_prompt = str(llm_config.get("recap_prompt") or DEFAULT_RECAP_PROMPT).strip()
    compact = [
        {
            "cand_id": c["cand_id"],
            "inicio_mmss": _fmt_mmss(c["start"]),
            "fin_mmss": _fmt_mmss(c["end"]),
            "dur_seg": round(c["end"] - c["start"], 1),
            "acto_sugerido": c["arc_role"],
            "score": c["rate"],
            "transcripcion": c["excerpt"][:360],
        }
        for c in candidates[:24]
    ]
    prompt = (
        f"{recap_prompt}\n\n"
        f"CONTEXTO DETECTADO:\n"
        f"- Juego: {story_context.get('game')} ({story_context.get('genre')})\n"
        f"- Modalidad: {story_context.get('mode')}\n"
        f"- Reglas del modo: {story_context.get('rules_summary', '')}\n"
        f"- Premisa: {story_context.get('premise')}\n"
        f"- Desarrollo: {story_context.get('development')}\n"
        f"- Desenlace: {story_context.get('ending')}\n"
        f"- Duración objetivo total: ~{max(1, target_total_sec // 60)} minutos.\n\n"
        "Selecciona los candidatos que construyen el mejor resumen cronológico con INICIO (premisa/reglas), "
        "DESARROLLO (mejores momentos, pedidos de 'clip/grabaste' e hitos del modo) y DESENLACE (cierre/resultado real).\n"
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
) -> tuple[float, float, float]:
    """Localiza el clúster narrativo con mayor densidad de historia/acción dentro de una zona."""
    z0 = max(0.0, float(zone_s))
    z1 = min(duration, float(zone_e))
    if z1 - z0 <= target_raw_len:
        s_snapped, e_snapped = _snap_chapter_boundaries(z0, z1, duration, transcript)
        return s_snapped, e_snapped, 0.55

    step = max(8.0, min(20.0, (z1 - z0) / 8.0))
    best_center = (z0 + z1) / 2.0
    best_score = -1.0
    t_cur = z0 + target_raw_len * 0.35
    while t_cur <= z1 - target_raw_len * 0.25:
        ws = max(z0, t_cur - target_raw_len * 0.5)
        we = min(z1, t_cur + target_raw_len * 0.5)
        a_peak = 0.35
        if audio_curve:
            i0 = max(0, int(math.floor(ws)))
            i1 = min(len(audio_curve), max(i0 + 1, int(math.ceil(we))))
            sl = audio_curve[i0:i1]
            if sl:
                a_peak = float(max(sl) * 0.6 + (sum(sl) / len(sl)) * 0.4)
        exc = _scene_excerpt(transcript, ws, we)
        low = exc.lower()
        sp_score = min(1.0, len(exc) / 260.0)
        kw_score = min(1.0, (
            _count_kw_hits(low, ctx_kws) * 0.18
            + _count_kw_hits(low, CLIP_TRIGGER_PHRASES) * 0.45
            + _count_kw_hits(low, tuple(GAMING_HYPE_KEYWORDS)) * 0.16
        ))
        sc = a_peak * 0.43 + sp_score * 0.28 + kw_score * 0.29
        if sc > best_score:
            best_score = sc
            best_center = t_cur
        t_cur += step

    ws = max(0.0, best_center - target_raw_len * 0.52)
    we = min(duration, ws + target_raw_len)
    if we - ws < target_raw_len and ws > 0:
        ws = max(0.0, we - target_raw_len)
    ws_s, we_s = _snap_chapter_boundaries(ws, we, duration, transcript)
    return ws_s, we_s, max(0.2, best_score)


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
) -> dict[str, Any]:
    """Construye un guion cronológico 16:9 por capítulos narrativos respetando duración objetivo y arco de 3 actos."""
    meta = project.get("video_meta") or {}
    duration = max(10.0, float(meta.get("duration") or 0.0))
    transcript = project.get("transcript") or []
    a_info = project.get("analysis_info") or {}
    timeline = a_info.get("activity_timeline") or {}
    audio_curve = timeline.get("audio") or []
    visual_curve = timeline.get("visual") or []
    video_name = str(project.get("video_name") or Path(str(project.get("video_path") or "video.mp4")).name)

    # Si no hay curvas guardadas, reconstruir audio rápido si el video existe y persistir en el objeto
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
        ctx_bonus = min(22, _count_kw_hits(low, ctx_kws) * 5)
        clip_trig_bonus = min(24, _count_kw_hits(low, CLIP_TRIGGER_PHRASES) * 14)
        stakes_bonus = min(18, _count_kw_hits(low, stakes_kws) * 7)
        prem_bonus = min(24, _count_kw_hits(low, PREMISE_KEYWORDS) * 6) if arc_role == "inicio" else 0
        end_bonus = min(28, _count_kw_hits(low, ENDING_KEYWORDS) * 7) if arc_role == "desenlace" else 0
        speech_bonus = 8 if len(exc) >= 35 else 0
        final_rate = min(100, max(20, int(base_rate + ctx_bonus + clip_trig_bonus + stakes_bonus + prem_bonus + end_bonus + speech_bonus)))

        pool.append({
            "cand_id": f"rc_{cid:02d}",
            "title": title,
            "start": round(s_c, 2),
            "end": round(e_c, 2),
            "rate": final_rate,
            "clip_type": clip_type,
            "reason": reason,
            "arc_role": arc_role,
            "excerpt": exc[:900],
        })
        cid += 1

    # 1. Clips virales existentes (asignados a su acto según posición temporal)
    for c in (project.get("clips") or []):
        cs = float(c.get("start", 0.0))
        ce = float(c.get("end", cs + 30.0))
        role = "inicio" if cs <= t_early_end else ("desenlace" if ce >= t_late_start else "desarrollo")
        _push_candidate(
            cs, ce,
            c.get("title") or "Momento destacado",
            int(c.get("rate") or 72),
            c.get("clip_type") or "Momento",
            c.get("reason") or "Momento viral detectado",
            role,
        )

    # 2. Acto 1: INICIO / PREMISA (explicación del reto, reglas o arranque)
    early_segs = [s for s in transcript if float(s.get("start", 0.0)) <= t_early_end]
    early_anchor = float(early_segs[0]["start"]) if early_segs else 0.0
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
                cs_e, ce_e, pk = _find_peak_cluster_window(ez0, ez1, chapter_raw_len, duration, audio_curve, transcript, ctx_kws)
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
            cs_m, ce_m, pk = _find_peak_cluster_window(bs, be, chapter_raw_len, duration, audio_curve, transcript, ctx_kws)
            _push_candidate(
                cs_m,
                ce_m,
                f"Desarrollo ({_fmt_mmss(cs_m)})",
                int(round(54 + min(1.0, pk) * 34)),
                "Desarrollo",
                "Capítulo de progresión y acción continua",
                "desarrollo",
            )

    # Curación narrativa con LLM local si está disponible
    llm_picks = _curate_recap_with_llm(pool, story_context, target_total_sec, llm_config or {})
    if llm_picks:
        for item in pool:
            pk = llm_picks.get(item["cand_id"])
            if pk:
                item["rate"] = min(100, item["rate"] + 18)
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
            s_t, e_t, transcript, audio_curve, visual_curve, silence_threshold=silence_threshold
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
        key=lambda x: (bool(x.get("llm_picked")), x["rate"], -x["start"]),
        reverse=True,
    )
    desenlace_cands = sorted(
        [c for c in pool if c["arc_role"] == "desenlace"],
        key=lambda x: (bool(x.get("llm_picked")), x["rate"], x["end"]),
        reverse=True,
    )
    dev_cands = sorted(
        [c for c in pool if c["arc_role"] == "desarrollo"],
        key=lambda x: (bool(x.get("llm_picked")), x["rate"]),
        reverse=True,
    )

    # Reservar Inicio (1) y Desenlace (hasta ~22% del objetivo)
    for ic in inicio_cands:
        if _try_add(ic):
            break

    end_budget = max(25.0, target_total_sec * 0.22)
    end_acc = 0.0
    for dc in desenlace_cands:
        if end_acc >= end_budget and len([c for c in chosen if c["arc_role"] == "desenlace"]) >= 1:
            break
        if _try_add(dc):
            end_acc += chosen[-1]["net_duration"]

    # Llenar el resto de duración objetivo con capítulos de Desarrollo y complementarios
    for cand in dev_cands + inicio_cands + desenlace_cands:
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
        hook_pool = [c for c in chosen if c["arc_role"] != "inicio"] or chosen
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
        "story_context": story_context,
        "scenes": scenes,
    }
