import json
import math
import re
import wave
from pathlib import Path
from typing import Any

import numpy as np

BASE_DIR = Path(__file__).resolve().parent
SFX_PRESETS_DIR = BASE_DIR / "sfx_presets"
MODELS_DIR = BASE_DIR / "models"


def ensure_builtin_sfx_presets() -> dict[str, Path]:
    """Genera SFX locales limpios (whoosh, pop, impact, chime) en WAV si no existen."""
    SFX_PRESETS_DIR.mkdir(parents=True, exist_ok=True)
    sr = 44100
    specs: dict[str, Path] = {}

    def _write_wav(path: Path, samples: np.ndarray) -> None:
        if path.is_file() and path.stat().st_size > 1000:
            return
        clipped = np.clip(samples, -0.95, 0.95)
        pcm = (clipped * 32767.0).astype(np.int16)
        stereo = np.column_stack((pcm, pcm)).ravel()
        with wave.open(str(path), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(stereo.tobytes())

    # 1. Whoosh (barrido de ruido filtrado suave)
    p_whoosh = SFX_PRESETS_DIR / "whoosh.wav"
    n_w = int(sr * 0.42)
    t_w = np.linspace(0.0, 0.42, n_w, dtype=np.float32)
    rng = np.random.default_rng(42)
    noise = rng.normal(0.0, 1.0, n_w).astype(np.float32)
    env_w = np.sin(np.pi * (t_w / 0.42)) ** 1.4
    tone_w = np.sin(2.0 * np.pi * (180.0 + 420.0 * (t_w / 0.42)) * t_w) * 0.18
    _write_wav(p_whoosh, (np.convolve(noise, np.ones(18) / 18.0, mode="same") * 0.55 + tone_w) * env_w)
    specs["whoosh"] = p_whoosh

    # 2. Pop (acento rápido para subtítulos/stickers/tarjetas)
    p_pop = SFX_PRESETS_DIR / "pop.wav"
    n_p = int(sr * 0.16)
    t_p = np.linspace(0.0, 0.16, n_p, dtype=np.float32)
    freq_p = 520.0 + 440.0 * np.exp(-t_p * 26.0)
    env_p = np.exp(-t_p * 22.0) * np.minimum(1.0, t_p * 180.0)
    _write_wav(p_pop, np.sin(2.0 * np.pi * freq_p * t_p) * env_p * 0.65)
    specs["pop"] = p_pop

    # 3. Impact (golpe grave para Hooks y clímax)
    p_imp = SFX_PRESETS_DIR / "impact.wav"
    n_i = int(sr * 0.55)
    t_i = np.linspace(0.0, 0.55, n_i, dtype=np.float32)
    freq_i = 135.0 * np.exp(-t_i * 6.5) + 42.0
    env_i = np.exp(-t_i * 6.0) * np.minimum(1.0, t_i * 220.0)
    sub_i = np.sin(2.0 * np.pi * freq_i * t_i) * 0.78
    hit_i = rng.normal(0.0, 0.25, n_i).astype(np.float32) * np.exp(-t_i * 28.0)
    _write_wav(p_imp, (sub_i + hit_i) * env_i)
    specs["impact"] = p_imp

    # 4. Chime (brillo suave para Smart Overlays)
    p_ch = SFX_PRESETS_DIR / "chime.wav"
    n_c = int(sr * 0.35)
    t_c = np.linspace(0.0, 0.35, n_c, dtype=np.float32)
    env_c = np.exp(-t_c * 9.5) * np.minimum(1.0, t_c * 140.0)
    tone_c = (np.sin(2.0 * np.pi * 880.0 * t_c) * 0.5 + np.sin(2.0 * np.pi * 1320.0 * t_c) * 0.35) * env_c
    _write_wav(p_ch, tone_c * 0.5)
    specs["chime"] = p_ch

    return specs


def _hex_bgr(hex_color: str, fallback: str = "FFFFFF") -> str:
    h = (hex_color or "").strip().lstrip("#")
    if len(h) == 6 and all(c in "0123456789abcdefABCDEF" for c in h):
        r, g, b = h[0:2], h[2:4], h[4:6]
        return f"{b}{g}{r}".upper()
    return fallback


def _fmt_ass_t(sec: float) -> str:
    sec = max(0.0, float(sec))
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - math.floor(sec)) * 100))
    if cs >= 100:
        cs = 99
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _esc_ass(txt: str) -> str:
    return (txt or "").replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}").replace("\n", "\\N")


def _rounded_rect_ass(w: int, h: int, r: int = 26) -> str:
    """Genera un dibujo vectorial ASS \\p1 centrado en (0,0) de ancho w y alto h con esquinas redondeadas."""
    hw = w / 2.0
    hh = h / 2.0
    rr = max(4.0, min(float(r), hw * 0.45, hh * 0.45))
    k = rr * 0.55228
    x0, y0 = -hw, -hh
    x1, y1 = hw, hh
    return (
        f"m {x0 + rr:.1f} {y0:.1f} "
        f"l {x1 - rr:.1f} {y0:.1f} "
        f"b {x1 - rr + k:.1f} {y0:.1f} {x1:.1f} {y0 + rr - k:.1f} {x1:.1f} {y0 + rr:.1f} "
        f"l {x1:.1f} {y1 - rr:.1f} "
        f"b {x1:.1f} {y1 - rr + k:.1f} {x1 - rr + k:.1f} {y1:.1f} {x1 - rr:.1f} {y1:.1f} "
        f"l {x0 + rr:.1f} {y1:.1f} "
        f"b {x0 + rr - k:.1f} {y1:.1f} {x0:.1f} {y1 - rr + k:.1f} {x0:.1f} {y1 - rr:.1f} "
        f"l {x0:.1f} {y0 + rr:.1f} "
        f"b {x0:.1f} {y0 + rr - k:.1f} {x0 + rr - k:.1f} {y0:.1f} {x0 + rr:.1f} {y0:.1f}"
    )


def build_viro_ass_events(
    mm_cfg: dict[str, Any],
    clip_dur: float,
    play_w: int = 1080,
    play_h: int = 1920,
    ref_h: int | None = None,
    y_offset_px: float = 0.0,
) -> tuple[list[str], list[str]]:
    """Construye estilos y eventos ASS para Hooks de 3 líneas, Smart Overlays y Motion Graphics cinéticos."""
    styles: list[str] = []
    events: list[str] = []
    coord_h = ref_h if ref_h is not None else play_h

    # 1. Hooks compuestos de 3 líneas (estilo Viro: arriba itálica / centro gigante neón / abajo itálica)
    for h in (mm_cfg.get("hooks_mixtos") or []):
        if not isinstance(h, dict):
            continue
        top_t = str(h.get("top") or "").strip()
        mid_t = str(h.get("mid") or "").strip()
        bot_t = str(h.get("bot") or "").strip()
        if not (top_t or mid_t or bot_t):
            continue
        s_t = max(0.0, float(h.get("start", 0.0)))
        e_t = min(clip_dur, float(h.get("end", min(clip_dur, s_t + 3.2))))
        if e_t <= s_t + 0.1:
            continue
        cx = int(round((float(h.get("x_pct", 50.0)) / 100.0) * play_w))
        cy = int(round((float(h.get("y_pct", 31.0)) / 100.0) * coord_h - y_offset_px))
        accent_bgr = _hex_bgr(str(h.get("accent_color", "#ef4444")), "4444EF")
        sz_mid = max(36, min(120, int(h.get("size", 74))))
        sz_side = max(24, int(round(sz_mid * 0.62)))
        line_gap = int(round(sz_mid * 0.92))

        if top_t:
            events.append(
                f"Dialogue: 8,{_fmt_ass_t(s_t)},{_fmt_ass_t(e_t)},Default,,0,0,0,,"
                f"{{\\an5\\pos({cx},{cy - line_gap})\\fnGeorgia\\fs{sz_side}\\b1\\i1\\c&H00FFFFFF&\\3c&H00000000&\\bord4\\shad3\\fad(120,160)\\fscx92\\fscy92\\t(0,140,\\fscx100\\fscy100)}}"
                f"{_esc_ass(top_t)}"
            )
        if mid_t:
            events.append(
                f"Dialogue: 9,{_fmt_ass_t(s_t)},{_fmt_ass_t(e_t)},Default,,0,0,0,,"
                f"{{\\an5\\pos({cx},{cy})\\fnImpact\\fs{sz_mid}\\b1\\i0\\c&H00{accent_bgr}&\\3c&H000A0A28&\\bord6\\blur5\\shad4\\fad(100,160)\\fscx86\\fscy86\\t(0,150,\\fscx103\\fscy103)\\t(150,240,\\fscx100\\fscy100)}}"
                f"{_esc_ass(mid_t.upper())}"
            )
        if bot_t:
            events.append(
                f"Dialogue: 8,{_fmt_ass_t(s_t)},{_fmt_ass_t(e_t)},Default,,0,0,0,,"
                f"{{\\an5\\pos({cx},{cy + line_gap})\\fnGeorgia\\fs{sz_side}\\b1\\i1\\c&H00FFFFFF&\\3c&H00000000&\\bord4\\shad3\\fad(140,160)}}"
                f"{_esc_ass(bot_t)}"
            )

    # 2. Smart Overlays (Apple Glass / Neon Glow / Editorial Mono)
    for ov in (mm_cfg.get("smart_overlays") or []):
        if not isinstance(ov, dict):
            continue
        title = str(ov.get("title") or "").strip()
        kicker = str(ov.get("kicker") or "").strip()
        tags = [str(t).strip() for t in (ov.get("tags") or []) if str(t).strip()][:4]
        stat_val = str(ov.get("stat") or "").strip()
        if not (title or kicker or tags or stat_val):
            continue
        s_t = max(0.0, float(ov.get("start", 1.0)))
        e_t = min(clip_dur, float(ov.get("end", min(clip_dur, s_t + 3.4))))
        if e_t <= s_t + 0.2:
            continue

        theme = str(ov.get("theme", "apple_glass")).lower()
        cx = int(round((float(ov.get("x_pct", 50.0)) / 100.0) * play_w))
        cy = int(round((float(ov.get("y_pct", 34.0)) / 100.0) * play_h))
        card_w = int(min(play_w - 80, max(540, int(ov.get("width", 780)))))
        card_h = 190 if (tags or stat_val) else 135

        if theme == "neon_glow":
            fill_col, fill_alpha = "3A124C", "22"
            border_col, title_col, acc_col = "D946EF", "FFFFFF", "22D3EE"
        elif theme == "editorial_mono":
            fill_col, fill_alpha = "121212", "18"
            border_col, title_col, acc_col = "E5E7EB", "FFFFFF", "EF4444"
        elif theme == "apple_light":
            fill_col, fill_alpha = "F1F5F9", "16"
            border_col, title_col, acc_col = "CBD5E1", "0F172A", "2563EB"
        else:  # apple_glass oscuro translúcido
            fill_col, fill_alpha = "18202C", "28"
            border_col, title_col, acc_col = "7C8B9E", "FFFFFF", "4EDEA3"

        rect_draw = _rounded_rect_ass(card_w, card_h, r=28)
        events.append(
            f"Dialogue: 7,{_fmt_ass_t(s_t)},{_fmt_ass_t(e_t)},Default,,0,0,0,,"
            f"{{\\an5\\pos({cx},{cy})\\p1\\c&H00{fill_col}&\\1a&H{fill_alpha}&\\3c&H00{border_col}&\\3a&H55&\\bord3\\shad6\\blur1.2\\fad(160,180)}}"
            f"{rect_draw}{{\\p0}}"
        )
        text_left = cx - card_w // 2 + 42
        y_top = cy - card_h // 2 + 36
        if kicker:
            events.append(
                f"Dialogue: 8,{_fmt_ass_t(s_t)},{_fmt_ass_t(e_t)},Default,,0,0,0,,"
                f"{{\\an4\\pos({text_left},{y_top})\\fnArial Black\\fs22\\b1\\c&H00{acc_col}&\\bord0\\shad0\\fad(160,180)}}"
                f"● {_esc_ass(kicker.upper())}"
            )
        if title:
            events.append(
                f"Dialogue: 8,{_fmt_ass_t(s_t)},{_fmt_ass_t(e_t)},Default,,0,0,0,,"
                f"{{\\an4\\pos({text_left},{y_top + 48})\\fnArial Black\\fs36\\b1\\c&H00{title_col}&\\bord0\\shad0\\fad(160,180)}}"
                f"{_esc_ass(title[:42])}"
            )
        if stat_val:
            events.append(
                f"Dialogue: 8,{_fmt_ass_t(s_t)},{_fmt_ass_t(e_t)},Default,,0,0,0,,"
                f"{{\\an6\\pos({cx + card_w // 2 - 38},{cy - 10})\\fnImpact\\fs54\\b1\\c&H00{acc_col}&\\bord0\\shad0\\fad(160,180)}}"
                f"{_esc_ass(stat_val)}"
            )
        if tags:
            pills = "   ·   ".join(tags)
            events.append(
                f"Dialogue: 8,{_fmt_ass_t(s_t)},{_fmt_ass_t(e_t)},Default,,0,0,0,,"
                f"{{\\an4\\pos({text_left},{cy + card_h // 2 - 38})\\fnArial\\fs24\\b1\\c&H00{acc_col}&\\bord0\\shad0\\fad(160,180)}}"
                f"{_esc_ass(pills)}"
            )

    # 3. Motion Graphics cinéticos a pantalla completa (Editorial B/N, Cinemático Negro, Gráfico Stat)
    for mg in (mm_cfg.get("motion_graphics") or []):
        if not isinstance(mg, dict):
            continue
        headline = str(mg.get("headline") or "").strip()
        badge = str(mg.get("badge") or "").strip()
        sub = str(mg.get("subtext") or "").strip()
        if not (headline or badge):
            continue
        s_t = max(0.0, float(mg.get("start", 2.0)))
        e_t = min(clip_dur, float(mg.get("end", min(clip_dur, s_t + 2.4))))
        if e_t <= s_t + 0.25:
            continue

        style_mg = str(mg.get("style", "editorial_bn")).lower()
        if style_mg == "cinematic_dark":
            bg_hex, txt_hex, pill_hex = "0A0F1A", "F8FAFC", "2563EB"
        else:  # editorial_bn (estilo exacto Viro Editorial B/N con acento rojo)
            bg_hex, txt_hex, pill_hex = "E5E7EB", "111827", "E11D48"

        bg_rect = _rounded_rect_ass(play_w + 20, play_h + 20, r=0)
        events.append(
            f"Dialogue: 10,{_fmt_ass_t(s_t)},{_fmt_ass_t(e_t)},Default,,0,0,0,,"
            f"{{\\an5\\pos({play_w // 2},{play_h // 2})\\p1\\c&H00{bg_hex}&\\1a&H08&\\bord0\\shad0\\fad(110,140)}}"
            f"{bg_rect}{{\\p0}}"
        )
        # Elemento geométrico sutil estilo editorial
        deco = _rounded_rect_ass(420, 12, r=6)
        events.append(
            f"Dialogue: 11,{_fmt_ass_t(s_t)},{_fmt_ass_t(e_t)},Default,,0,0,0,,"
            f"{{\\an5\\pos({play_w // 2},{play_h // 2 - 220})\\p1\\c&H00{pill_hex}&\\bord0\\shad0\\fad(120,140)}}"
            f"{deco}{{\\p0}}"
        )
        if sub:
            events.append(
                f"Dialogue: 12,{_fmt_ass_t(s_t)},{_fmt_ass_t(e_t)},Default,,0,0,0,,"
                f"{{\\an5\\pos({play_w // 2},{play_h // 2 - 140})\\fnArial\\fs44\\b0\\c&H00{txt_hex}&\\bord0\\shad0\\fad(120,140)}}"
                f"{_esc_ass(sub[:34])}"
            )
        if headline:
            events.append(
                f"Dialogue: 12,{_fmt_ass_t(s_t)},{_fmt_ass_t(e_t)},Default,,0,0,0,,"
                f"{{\\an5\\pos({play_w // 2},{play_h // 2 - 45})\\fnArial Black\\fs72\\b1\\c&H00{txt_hex}&\\bord0\\shad0\\fad(100,140)\\fscx92\\fscy92\\t(0,160,\\fscx100\\fscy100)}}"
                f"{_esc_ass(headline[:28])}"
            )
        if badge:
            pw = min(play_w - 140, max(360, len(badge) * 34 + 90))
            pill_draw = _rounded_rect_ass(pw, 108, r=24)
            events.append(
                f"Dialogue: 11,{_fmt_ass_t(s_t)},{_fmt_ass_t(e_t)},Default,,0,0,0,,"
                f"{{\\an5\\pos({play_w // 2},{play_h // 2 + 88})\\p1\\c&H00{pill_hex}&\\bord0\\shad4\\fad(120,140)}}"
                f"{pill_draw}{{\\p0}}"
            )
            events.append(
                f"Dialogue: 12,{_fmt_ass_t(s_t)},{_fmt_ass_t(e_t)},Default,,0,0,0,,"
                f"{{\\an5\\pos({play_w // 2},{play_h // 2 + 88})\\fnArial Black\\fs54\\b1\\c&H00FFFFFF&\\bord0\\shad0\\fad(120,140)}}"
                f"{_esc_ass(badge[:28])}"
            )

    return styles, events


def _pick_voice_climax_and_cues(
    segs_rel: list[dict[str, Any]],
    dur: float,
    ctx: dict[str, Any],
    audio_energy: list[float] | None = None,
    c_start_abs: float = 0.0,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Analiza la transcripción (voz + palabras clave de perfil) y energía de audio para ubicar clímax e hitos."""
    jargon = tuple(str(k).lower() for k in (ctx.get("jargon_keywords") or ()))
    stakes = tuple(str(k).lower() for k in (ctx.get("high_stakes_terms") or ()))
    conclusion_cues = (
        "por último", "por ultimo", "para concluir", "al final", "para terminar",
        "terminamos", "con esto queda", "así queda", "asi queda", "así funciona",
        "asi funciona", "ganamos", "clutch", "no puede ser", "no mames", "mira esto",
        "cuidado", "me muero", "explotó", "exploto", "victoria", "logramos",
    )

    scored: list[dict[str, Any]] = []
    for seg in segs_rel:
        s_t = max(0.0, float(seg.get("start", 0.0)))
        e_t = min(dur, max(s_t + 0.3, float(seg.get("end", s_t + 1.0))))
        txt = str(seg.get("text") or "").strip()
        low = txt.lower()
        score = 1.0
        reasons: list[str] = []

        if "!" in txt or "¡" in txt:
            score += 3.0
            reasons.append("exclamación en voz")
        if "?" in txt:
            score += 1.6
            reasons.append("pregunta/intriga")
        for c in conclusion_cues:
            if c in low:
                score += 4.5
                reasons.append(f"frase clave '{c}'")
                break
        for kw in stakes:
            if kw and kw in low:
                score += 3.5
                reasons.append(f"alto riesgo ({kw})")
                break
        for kw in jargon:
            if kw and kw in low:
                score += 1.8
                if not reasons:
                    reasons.append(f"jerga {ctx.get('game', 'juego')} ({kw})")
                break

        # Energía de audio relativa al clip (1 bin por segundo dentro de [0..dur])
        e_peak = 0.0
        if audio_energy:
            i0 = max(0, int(s_t))
            i1 = min(len(audio_energy), int(e_t) + 1)
            if i1 > i0:
                e_peak = max(audio_energy[i0:i1])
                score += e_peak * 4.0
                if e_peak >= 0.65:
                    reasons.append("pico de volumen")

        # Favorecer momentos después de los primeros segundos para el clímax / adelanto
        if dur >= 8.0 and s_t >= max(2.2, dur * 0.35):
            score += 1.8

        scored.append({
            "start": s_t,
            "end": e_t,
            "text": txt,
            "score": score,
            "energy": e_peak,
            "reason": ", ".join(reasons[:2]) or "frase principal de voz",
        })

    if scored:
        climax = max(scored, key=lambda x: x["score"])
    else:
        # Sin subtítulos: elegir segundo de mayor energía de audio en la segunda mitad
        peak_rel = round(min(max(2.0, dur * 0.68), max(2.0, dur - 0.6)), 2)
        if audio_energy and dur >= 4.0:
            s_idx = min(len(audio_energy) - 1, int(max(1.8, dur * 0.35)))
            e_idx = min(len(audio_energy), int(dur) + 1)
            if e_idx > s_idx >= 0:
                best_i = max(range(s_idx, e_idx), key=lambda idx: audio_energy[idx])
                peak_rel = max(1.8, min(dur - 0.4, float(best_i)))
        climax = {
            "start": max(0.0, peak_rel - 1.5),
            "end": min(dur, peak_rel + 0.15),
            "text": "",
            "score": 2.0,
            "energy": 0.7,
            "reason": "pico máximo de energía de audio",
        }
    return climax, scored


def build_viro_auto_edit_plan(
    clip: dict[str, Any],
    transcript: list[dict[str, Any]],
    story_context: dict[str, Any] | None = None,
    options: dict[str, Any] | None = None,
    audio_energy: list[float] | None = None,
) -> dict[str, Any]:
    """Genera un Storyboard estilo Viro guiado por voz/subtítulos, energía de audio y perfil de juego."""
    opts = options or {}
    c_start = float(clip.get("start", 0.0))
    c_end = float(clip.get("end", c_start + 30.0))
    dur = max(4.0, c_end - c_start)
    ctx = story_context or {}
    game_name = str(ctx.get("game") or "Gaming")
    mode_name = str(ctx.get("mode") or "Gameplay")
    pid = str(ctx.get("profile_id") or "")
    user_goal = str(opts.get("user_goal") or "").strip()

    segs_rel: list[dict[str, Any]] = []
    for s in (transcript or []):
        ss = float(s.get("start", 0.0))
        ee = float(s.get("end", 0.0))
        if ee >= c_start and ss <= c_end and str(s.get("text") or "").strip():
            segs_rel.append({
                "start": max(0.0, ss - c_start),
                "end": min(dur, ee - c_start),
                "text": str(s.get("text") or "").strip(),
            })

    sfx_presets = ensure_builtin_sfx_presets()
    climax, scored_segs = _pick_voice_climax_and_cues(
        segs_rel, dur, ctx, audio_energy=audio_energy, c_start_abs=c_start
    )
    climax_anchor = min(dur, max(1.6, climax["end"] if climax["start"] >= 1.8 else min(dur, max(2.5, dur * 0.72))))

    mm = dict(clip.get("multimedia") or {})
    mm.setdefault("images", [])
    mm.setdefault("titles", [])
    mm.setdefault("sfx", [])
    mm.setdefault("smart_overlays", [])
    mm.setdefault("motion_graphics", [])
    mm.setdefault("hooks_mixtos", [])
    mm.setdefault("zooms", [])

    # Limpiar auto_tag previos antes de regenerar storyboard
    mm["sfx"] = [s for s in mm["sfx"] if not str(s.get("auto_tag") or "").startswith("viro_")]
    storyboard: list[dict[str, str]] = []

    # 1. Cold-Open Hook Video+Audio (1.5s justo antes del clímax) + Hook textual 3 líneas
    hook_dur = 0.0
    if opts.get("hook_cold_open", True) and dur >= 5.0:
        t_end = min(dur, max(1.75, climax_anchor))
        t_start = max(0.0, t_end - 1.65)
        hook_dur = round(max(1.2, t_end - t_start), 2)
        hook_zoom = str(opts.get("hook_zoom") or "zoom_in")
        hook_trans = str(opts.get("hook_transition") or "fadewhite")
        mm["hook_clip"] = {
            "enabled": True,
            "src_start": round(t_start, 2),
            "src_end": round(t_end, 2),
            "zoom": hook_zoom,
            "transition": hook_trans,
            "sfx": "impact",
            "cue_text": climax["text"][:64] or "Clímax / Conclusión del clip",
            "reason": climax["reason"],
        }
        storyboard.append({
            "time": f"0.0s → {hook_dur:.1f}s (Cold Open)",
            "kind": "hook_clip",
            "label": f"Adelanto clímax ({t_start:.1f}s–{t_end:.1f}s) · {hook_zoom}",
            "voice_cue": climax["text"][:54] or "(pico de audio)",
            "reason": climax["reason"],
        })
        if opts.get("sfx", True):
            mm["sfx"].append({
                "path": str(sfx_presets["whoosh"]),
                "name": "Whoosh (Corte a Intro)",
                "start": max(0.0, round(hook_dur - 0.12, 2)),
                "volume": 0.72,
                "auto_tag": "viro_hook_cut",
            })
    else:
        mm["hook_clip"] = {"enabled": False, "src_start": 0.0, "src_end": 1.6, "zoom": "zoom_in", "transition": "fadewhite"}

    if opts.get("hook_mixto", True):
        raw_title = user_goal or str(clip.get("title") or "").strip()
        if not raw_title and segs_rel:
            raw_title = segs_rel[0]["text"]
        words = [w for w in raw_title.split() if w]
        is_tut = ("tutorial" in pid) or ("tutorial" in (user_goal or "").lower()) or any(
            k in (climax["text"] or "").lower() for k in ("por último", "por ultimo", "granja", "concluir")
        )
        if is_tut:
            top_line = "Así es como se logra"
            mid_phrase = (" ".join(words[:4]) if words else f"TU {game_name.upper()} PERFECTA")
            bot_line = "mira el resultado final..." if hook_dur > 0 else "paso a paso"
        else:
            top_line = f"En {game_name} ({mode_name.split('(')[0].strip()})"
            mid_phrase = " ".join(words[:4]) if words else "NADIE SE ESPERABA ESTO"
            bot_line = "y termina así..." if hook_dur > 0 else "mira lo que pasó..."

        hk_start = 0.08 if hook_dur > 0 else 0.15
        hk_end = min(dur + hook_dur, (hook_dur + 1.8) if hook_dur > 0 else min(dur, 3.2))
        mm["hooks_mixtos"] = [{
            "top": top_line,
            "mid": mid_phrase.upper()[:26],
            "bot": bot_line,
            "start": hk_start,
            "end": round(hk_end, 2),
            "x_pct": 50,
            "y_pct": 19 if opts.get("text_behind", False) else 30,
            "size": 66 if opts.get("text_behind", False) else 70,
            "accent_color": "#ef4444",
        }]
        storyboard.append({
            "time": f"{hk_start:.1f}s → {hk_end:.1f}s",
            "kind": "hooks_mixtos",
            "label": f"Hook 3L: {mid_phrase.upper()[:24]}",
            "voice_cue": segs_rel[0]["text"][:48] if segs_rel else raw_title[:48],
            "reason": "Introducción acorde al perfil " + (ctx.get("label") or game_name),
        })
        if opts.get("sfx", True):
            mm["sfx"].append({
                "path": str(sfx_presets["impact"]),
                "name": "Impacto (Hook)",
                "start": hk_start,
                "volume": 0.65,
                "auto_tag": "viro_hook",
            })
    else:
        mm["hooks_mixtos"] = []

    # 2. Motion Graphics cinético alineado a la frase de clímax de la transcripción
    mg_window: tuple[float, float] | None = None
    if opts.get("motion_graphics", True) and dur >= 7.0:
        mg_style = str(opts.get("mg_style", "editorial_bn"))
        mg_start = round(max(2.6, min(dur - 2.4, climax["start"])), 2)
        mg_end = round(min(dur, max(mg_start + 1.7, min(mg_start + 2.2, climax["end"]))), 2)
        mg_window = (mg_start, mg_end)
        climax_txt = climax["text"] or str(clip.get("hook") or clip.get("title") or "MOMENTO CRÍTICO")
        words_c = climax_txt.split()
        headline = " ".join(words_c[:3]) if words_c else "MOMENTO CRÍTICO"
        badge = " ".join(words_c[3:6]) if len(words_c) > 3 else str(clip.get("clip_type") or "¡MIRA ESTO!").upper()
        mm["motion_graphics"] = [{
            "style": mg_style,
            "subtext": f"{game_name} · Clímax",
            "headline": headline[:26],
            "badge": badge[:26],
            "start": mg_start,
            "end": mg_end,
        }]
        storyboard.append({
            "time": f"{mg_start:.1f}s → {mg_end:.1f}s",
            "kind": "motion_graphics",
            "label": f"MG ({mg_style}): {headline[:22]}",
            "voice_cue": climax_txt[:52],
            "reason": climax["reason"],
        })
        if opts.get("sfx", True):
            mm["sfx"].append({
                "path": str(sfx_presets["whoosh"]),
                "name": "Whoosh (Motion Graphic)",
                "start": max(0.0, round(mg_start - 0.1, 2)),
                "volume": 0.68,
                "auto_tag": "viro_mg",
            })
    else:
        mm["motion_graphics"] = []

    # 3. Smart Overlays guiados por frases habladas y perfil del juego
    if opts.get("smart_overlays", True):
        ov_theme = str(opts.get("overlay_theme", "apple_glass"))
        candidates = [
            s for s in sorted(scored_segs, key=lambda x: x["score"], reverse=True)
            if abs(s["start"] - climax["start"]) >= 2.2
        ]
        if not candidates and segs_rel:
            candidates = [scored_segs[min(len(scored_segs) - 1, 0)]]

        overlays: list[dict[str, Any]] = []
        used_times: list[float] = []
        for idx_ov, cand in enumerate(candidates[:2]):
            ov_s = round(max(1.8, min(dur - 2.6, cand["start"])), 2)
            if any(abs(ov_s - ut) < 3.4 for ut in used_times):
                continue
            if mg_window and not (ov_s + 2.4 < mg_window[0] or ov_s > mg_window[1] + 0.3):
                continue
            used_times.append(ov_s)
            ov_e = round(min(dur, ov_s + 2.8), 2)
            snippet = cand["text"][:36] or str(clip.get("clip_type") or "Momento Clave")
            overlays.append({
                "theme": ov_theme,
                "kicker": f"{game_name} · {ctx.get('genre') or 'Gameplay'}",
                "title": snippet,
                "tags": [mode_name.split("·")[0].strip()[:18], f"{int(cand['score'] * 10)}% relevancia"],
                "stat": f"{min(99, max(78, int(clip.get('rate') or 88)))}%" if idx_ov == 0 else "",
                "start": ov_s,
                "end": ov_e,
                "x_pct": 50,
                "y_pct": 36,
                "width": 780,
            })
            storyboard.append({
                "time": f"{ov_s:.1f}s → {ov_e:.1f}s",
                "kind": "smart_overlays",
                "label": f"Card {ov_theme}: {snippet[:22]}",
                "voice_cue": cand["text"][:52],
                "reason": cand["reason"],
            })
            if opts.get("sfx", True) and idx_ov == 0:
                mm["sfx"].append({
                    "path": str(sfx_presets["pop"]),
                    "name": "Pop (Smart Overlay)",
                    "start": ov_s,
                    "volume": 0.58,
                    "auto_tag": "viro_ov",
                })
        if not overlays:
            ov_s = round(min(max(2.2, dur * 0.25), max(2.2, dur - 2.8)), 1)
            ov_e = round(min(dur, ov_s + 2.8), 1)
            overlays.append({
                "theme": ov_theme,
                "kicker": f"{game_name} · {ctx.get('genre') or 'Gameplay'}",
                "title": str(clip.get("clip_type") or "Momento Clave"),
                "tags": [mode_name.split("·")[0].strip()[:18]],
                "stat": f"{int(clip.get('rate') or 88)}%",
                "start": ov_s,
                "end": ov_e,
                "x_pct": 50,
                "y_pct": 36,
                "width": 780,
            })
        mm["smart_overlays"] = overlays
    else:
        mm["smart_overlays"] = []

    # 4. Zooms In/Out dinámicos sobre picos de voz o energía
    if opts.get("auto_zooms", True):
        zooms: list[dict[str, Any]] = []
        z_candidates = [
            s for s in sorted(scored_segs, key=lambda x: x["score"], reverse=True)
            if s["start"] >= 1.2 and (not mg_window or (s["start"] + 1.5 < mg_window[0] or s["start"] > mg_window[1]))
        ]
        for idx_z, zc in enumerate(z_candidates[:2]):
            zs = round(zc["start"], 2)
            ze = round(min(dur, max(zs + 1.6, min(zs + 2.4, zc["end"] + 0.6))), 2)
            if any(abs(zs - float(ez["start"])) < 3.0 for ez in zooms):
                continue
            direction = "in" if idx_z % 2 == 0 else "out"
            zooms.append({
                "start": zs,
                "end": ze,
                "zoom": 1.24 if direction == "in" else 1.22,
                "direction": direction,
                "focus_x_pct": 50,
                "focus_y_pct": 28 if idx_z == 0 else 44,
            })
            storyboard.append({
                "time": f"{zs:.1f}s → {ze:.1f}s",
                "kind": "zooms",
                "label": f"Zoom {direction.upper()} {1.24 if direction == 'in' else 1.22}×",
                "voice_cue": zc["text"][:52] or "(énfasis de audio)",
                "reason": zc["reason"],
            })
        if not zooms:
            zs = round(min(dur - 1.8, max(1.5, dur * 0.28)), 1)
            zooms.append({"start": zs, "end": round(min(dur, zs + 2.0), 1), "zoom": 1.24, "direction": "in", "focus_x_pct": 50, "focus_y_pct": 30})
        mm["zooms"] = zooms
    else:
        mm["zooms"] = []

    mm["storyboard"] = storyboard
    mm["text_behind"] = bool(opts.get("text_behind", False))
    return mm


def render_webcam_alpha_matte(
    video_in: Path,
    cam_crop: str,
    start_s: float,
    dur_s: float,
    out_w: int,
    out_h: int,
    out_matte_mp4: Path,
) -> bool:
    """Genera máscara de primer plano (blanco=hablante, negro=fondo) para 'Texto detrás de ti'.
    Usa onnxruntime (`models/selfie_segmenter.onnx`) si existe, o silueta elíptica suave como fallback."""
    try:
        import av
    except Exception:
        return False

    parts = [int(float(x)) for x in (cam_crop or "600:410:12:632").split(":")]
    if len(parts) != 4:
        return False
    cw, ch, cx, cy = parts

    model_path = MODELS_DIR / "selfie_segmenter.onnx"
    sess = None
    if model_path.is_file():
        try:
            import onnxruntime as ort
            sess = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])
        except Exception:
            sess = None

    container = av.open(str(video_in))
    v_stream = container.streams.video[0]
    fps = float(v_stream.average_rate or 30.0)
    fps = max(15.0, min(60.0, fps))

    container.seek(int(max(0.0, start_s) * av.time_base))
    out_c = av.open(str(out_matte_mp4), mode="w")
    out_s = out_c.add_stream("h264", rate=int(round(fps)))
    out_s.width = out_w
    out_s.height = out_h
    out_s.pix_fmt = "yuv420p"

    yy, xx = np.mgrid[0:out_h, 0:out_w].astype(np.float32)
    head_d = ((xx - out_w * 0.50) / (out_w * 0.21)) ** 2 + ((yy - out_h * 0.42) / (out_h * 0.28)) ** 2
    torso_d = ((xx - out_w * 0.50) / (out_w * 0.36)) ** 2 + ((yy - out_h * 0.90) / (out_h * 0.40)) ** 2
    soft_fg = np.clip(np.maximum(1.35 - head_d, 1.35 - torso_d), 0.0, 1.0)
    fallback_u8 = (soft_fg * 255.0).astype(np.uint8)
    fallback_rgb = np.stack((fallback_u8, fallback_u8, fallback_u8), axis=-1)

    max_frames = int(round(dur_s * fps))
    written = 0
    for frame in container.decode(video=0):
        pts_sec = float(frame.pts * frame.time_base) if frame.pts is not None else 0.0
        if pts_sec < start_s - 0.05:
            continue
        if written >= max_frames:
            break

        matte_rgb = fallback_rgb
        if sess is not None:
            try:
                rgb = frame.to_ndarray(format="rgb24")
                h_src, w_src, _ = rgb.shape
                x0 = max(0, min(w_src - 8, cx))
                y0 = max(0, min(h_src - 8, cy))
                x1 = max(x0 + 8, min(w_src, x0 + cw))
                y1 = max(y0 + 8, min(h_src, y0 + ch))
                crop_arr = rgb[y0:y1, x0:x1]
                inp_name = sess.get_inputs()[0].name
                in_shape = sess.get_inputs()[0].shape
                mh = int(in_shape[1]) if len(in_shape) == 4 and isinstance(in_shape[1], int) else 256
                mw = int(in_shape[2]) if len(in_shape) == 4 and isinstance(in_shape[2], int) else 256
                f_m = av.VideoFrame.from_ndarray(crop_arr, format="rgb24").reformat(width=mw, height=mh, format="rgb24")
                m_in = (f_m.to_ndarray(format="rgb24").astype(np.float32) / 255.0)[None, ...]
                pred = sess.run(None, {inp_name: m_in})[0][0, :, :, 0]
                g_u8 = np.clip(pred * 255.0, 0, 255).astype(np.uint8)
                m_img = av.VideoFrame.from_ndarray(g_u8, format="gray").reformat(width=out_w, height=out_h, format="rgb24")
                matte_rgb = m_img.to_ndarray(format="rgb24")
            except Exception:
                matte_rgb = fallback_rgb

        out_frame = av.VideoFrame.from_ndarray(matte_rgb, format="rgb24")
        for pkt in out_s.encode(out_frame):
            out_c.mux(pkt)
        written += 1

    for pkt in out_s.encode():
        out_c.mux(pkt)
    out_c.close()
    container.close()
    return written > 0
