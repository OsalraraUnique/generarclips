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
    env_w = np.maximum(0.0, np.sin(np.pi * (t_w / 0.42))) ** 1.4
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

    # 5. Riser (subida de tensión previa al clímax / Motion Graphic)
    p_ris = SFX_PRESETS_DIR / "riser.wav"
    n_r = int(sr * 0.85)
    t_r = np.linspace(0.0, 0.85, n_r, dtype=np.float32)
    prog_r = t_r / 0.85
    freq_r = 160.0 * (2.0 ** (2.6 * prog_r))
    env_r = (prog_r ** 1.8) * np.minimum(1.0, (0.85 - t_r) * 35.0)
    noise_r = rng.normal(0.0, 0.22, n_r).astype(np.float32) * prog_r
    _write_wav(p_ris, (np.sin(2.0 * np.pi * freq_r * t_r) * 0.52 + noise_r) * env_r)
    specs["riser"] = p_ris

    # 6. Level Up (acento tipo logro / stat / victoria)
    p_lu = SFX_PRESETS_DIR / "level_up.wav"
    n_l = int(sr * 0.48)
    t_l = np.linspace(0.0, 0.48, n_l, dtype=np.float32)
    notes = np.where(t_l < 0.14, 523.25, np.where(t_l < 0.28, 659.25, 1046.50))
    env_l = np.exp(-np.mod(t_l, 0.14) * 10.0) * np.minimum(1.0, t_l * 160.0) * np.exp(-t_l * 2.5)
    _write_wav(p_lu, np.sin(2.0 * np.pi * notes * t_l) * env_l * 0.58)
    specs["level_up"] = p_lu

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
        elif style_mg == "cyber_neon":
            bg_hex, txt_hex, pill_hex = "140826", "F5F3FF", "D946EF"
        elif style_mg == "danger_red":
            bg_hex, txt_hex, pill_hex = "1F070A", "FEF2F2", "EF4444"
        elif style_mg == "gold_victory":
            bg_hex, txt_hex, pill_hex = "1A1304", "FEF9C3", "EAB308"
        elif style_mg == "tactical_hud":
            bg_hex, txt_hex, pill_hex = "041820", "ECFEFF", "06B6D4"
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


def _classify_clip_situation(
    clip: dict[str, Any],
    segs_rel: list[dict[str, Any]],
    ctx: dict[str, Any],
    user_goal: str,
) -> dict[str, Any]:
    """Identifica LORE, META y situación exacta del clip para elegir variedad real de hooks, MG, overlays y SFX."""
    blob = " ".join([
        str(clip.get("title") or ""),
        str(clip.get("hook") or ""),
        str(clip.get("clip_type") or ""),
        str(ctx.get("game") or ""),
        str(ctx.get("mode") or ""),
        str(ctx.get("profile_id") or ""),
        user_goal or "",
        " ".join(str(s.get("text") or "") for s in segs_rel[:24]),
    ]).lower()

    if any(k in blob for k in ("skyblock", "hypixel", "minion", "bazaar", "coins", "dwarven", "silverfish", "slayer", "dungeon", "mana", "fairy soul")):
        return {
            "id": "mc_skyblock_rpg",
            "kicker": "LORE SKYBLOCK",
            "mg_styles": ["gold_victory", "cyber_neon", "tactical_hud"],
            "ov_themes": ["neon_glow", "apple_glass"],
            "accents": ["#facc15", "#22d3ee", "#4edea3"],
            "top_lines": ["El drop que rompe el META", "Nadie farmea así en Skyblock", "De 0 a millonario en segundos"],
            "bot_lines": ["el loot final lo cambia todo...", "mira lo que salió del cofre", "puro RNG bendecido"],
            "tags": ["Skyblock RPG", "RNG / META"],
            "sfx_accent": "level_up",
        }
    if any(k in blob for k in ("hardcore", "totem", "tótem", "dragona", "end", "wither", "nether", "medio corazón", "1 vida", "un corazón")):
        return {
            "id": "mc_hardcore_danger",
            "kicker": "MODO HARDCORE · 1 VIDA",
            "mg_styles": ["danger_red", "cinematic_dark", "editorial_bn"],
            "ov_themes": ["editorial_mono", "neon_glow"],
            "accents": ["#ef4444", "#fb923c", "#facc15"],
            "top_lines": ["Si muere aquí SE ACABA EL MUNDO", "A medio corazón del desastre", "El susto más caro de Hardcore"],
            "bot_lines": ["un error y adiós serie...", "mira cómo se salva de milagro", "tensión al límite"],
            "tags": ["Hardcore 1 Vida", "Peligro Crítico"],
            "sfx_accent": "riser",
        }
    if any(k in blob for k in ("clutch", "ace", "spike", "defuse", "radiant", "1v4", "1v5", "1v3", "clutch_master", "valorant", "csgo", "headshot")):
        return {
            "id": "fps_clutch_ace",
            "kicker": "LECTURA TÁCTICA FPS",
            "mg_styles": ["tactical_hud", "danger_red", "cyber_neon"],
            "ov_themes": ["neon_glow", "apple_glass"],
            "accents": ["#22d3ee", "#ef4444", "#4edea3"],
            "top_lines": ["Todo el equipo muerto... queda él", "La lectura de ronda imposible", "1 vs TODOS en la última bala"],
            "bot_lines": ["mira ese flick final...", "cronómetro en 0.2s", "puro reflejo competitivo"],
            "tags": ["Clutch / ACE", "5v5 Táctico"],
            "sfx_accent": "impact",
        }
    if any(k in blob for k in ("victory royale", "winner", "chicken dinner", "squad", "último círculo", "ultimo circulo", "warzone", "fortnite", "pubg", "gulag")):
        return {
            "id": "br_victory_wipe",
            "kicker": "ZONA FINAL BR",
            "mg_styles": ["gold_victory", "tactical_hud", "danger_red"],
            "ov_themes": ["apple_glass", "neon_glow"],
            "accents": ["#facc15", "#4edea3", "#fb923c"],
            "top_lines": ["Último círculo y sin placas", "Borra a la squad entera en zona", "Así se cierra una Victoria Real"],
            "bot_lines": ["el cierre más cardiaco...", "ninguno se lo vio venir", "directo al lobby"],
            "tags": ["Battle Royale", "Cierre Final"],
            "sfx_accent": "level_up",
        }
    if any(k in blob for k in ("troll", "troleo", "traición", "señuelo", "trampa", "bait", "engaña", "karma")):
        return {
            "id": "troll_betrayal",
            "kicker": "PLAYBOOK / BAIT",
            "mg_styles": ["cyber_neon", "editorial_bn", "danger_red"],
            "ov_themes": ["neon_glow", "apple_light"],
            "accents": ["#d946ef", "#facc15", "#22d3ee"],
            "top_lines": ["Cayó redondo en la trampa", "200 IQ o pura maldad", "El karma instantáneo del stream"],
            "bot_lines": ["su cara al darse cuenta...", "no se lo perdona nunca", "jugada sucia 10/10"],
            "tags": ["Bait 200 IQ", "Karma"],
            "sfx_accent": "pop",
        }
    if any(k in blob for k in ("bug", "glitch", "volando", "roto", "física", "fisica", "crash", "lag")):
        return {
            "id": "bug_glitch_absurd",
            "kicker": "FÍSICA ROTA",
            "mg_styles": ["cyber_neon", "cinematic_dark", "editorial_bn"],
            "ov_themes": ["neon_glow", "editorial_mono"],
            "accents": ["#22d3ee", "#d946ef", "#facc15"],
            "top_lines": ["El juego acaba de colapsar", "La física dijo hasta luego", "Bug histórico en directo"],
            "bot_lines": ["ni los devs saben qué pasó...", "mira dónde terminó", "clip irrepetible"],
            "tags": ["Bug / Glitch", "Momento WTF"],
            "sfx_accent": "chime",
        }
    if any(k in blob for k in ("muri", "murió", "fail", "cayó", "caí", "derrota", "nos mat", "perdimos", "no puede ser")):
        return {
            "id": "death_fail_tragic",
            "kicker": "GIRO INESPERADO",
            "mg_styles": ["danger_red", "editorial_bn", "cinematic_dark"],
            "ov_themes": ["editorial_mono", "apple_glass"],
            "accents": ["#ef4444", "#fb923c", "#d946ef"],
            "top_lines": ["Todo iba perfecto hasta que...", "El peor timming de su vida", "A un píxel de sobrevivir"],
            "bot_lines": ["el silencio después lo dice todo...", "nadie en el chat lo creía", "desenlace brutal"],
            "tags": ["Fail Épico", "Giro Fatal"],
            "sfx_accent": "riser",
        }
    if any(k in blob for k in ("tutorial", "guía", "guia", "granja", "cómo hacer", "como hacer", "tip", "truco", "secreto", "config")):
        return {
            "id": "tutorial_meta",
            "kicker": "GUÍA / META ACTUAL",
            "mg_styles": ["tactical_hud", "editorial_bn", "gold_victory"],
            "ov_themes": ["apple_glass", "apple_light"],
            "accents": ["#4edea3", "#22d3ee", "#facc15"],
            "top_lines": ["El secreto que pocos dominan", "Deja de hacerlo mal con esto", "Así funciona el META real"],
            "bot_lines": ["guárdalo para tu partida...", "aplica este paso clave", "resultado inmediato"],
            "tags": ["Guía META", "Pro Tip"],
            "sfx_accent": "chime",
        }
    if any(k in blob for k in ("loot", "raid", "bunker", "búnker", "scum", "rust", "extracc", "palworld", "jefe", "boss")):
        return {
            "id": "loot_raid_extraction",
            "kicker": "SUPERVIVENCIA / RAID",
            "mg_styles": ["tactical_hud", "danger_red", "cinematic_dark"],
            "ov_themes": ["apple_glass", "editorial_mono"],
            "accents": ["#fb923c", "#4edea3", "#ef4444"],
            "top_lines": ["Con todo el loot encima y emboscados", "Entramos al raid más peligroso", "Si cae aquí se pierde todo"],
            "bot_lines": ["mira la salida de infarto...", "cada bala contaba", "tensión de supervivencia"],
            "tags": ["Survival / Raid", "Alto Riesgo"],
            "sfx_accent": "riser",
        }
    return {
        "id": "epic_reaction",
        "kicker": "HIGHLIGHT VIRAL",
        "mg_styles": ["cinematic_dark", "cyber_neon", "editorial_bn"],
        "ov_themes": ["apple_glass", "neon_glow", "editorial_mono"],
        "accents": ["#ef4444", "#4edea3", "#22d3ee", "#facc15"],
        "top_lines": ["Espera al segundo exacto", "Lo que acaba de pasar en vivo", "El clip que rompió el chat"],
        "bot_lines": ["mira cómo termina...", "el remate no tiene sentido", "pura adrenalina en directo"],
        "tags": ["Highlight", "Alta Retención"],
        "sfx_accent": "impact",
    }


def build_viro_auto_edit_plan(
    clip: dict[str, Any],
    transcript: list[dict[str, Any]],
    story_context: dict[str, Any] | None = None,
    options: dict[str, Any] | None = None,
    audio_energy: list[float] | None = None,
) -> dict[str, Any]:
    """Genera un Storyboard estilo Viro guiado por voz/subtítulos, LORE/META y alta variedad."""
    opts = options or {}
    c_start = float(clip.get("start", 0.0))
    c_end = float(clip.get("end", c_start + 30.0))
    dur = max(4.0, c_end - c_start)
    ctx = story_context or {}
    game_name = str(ctx.get("game") or "Gaming")
    mode_name = str(ctx.get("mode") or "Gameplay")
    pid = str(ctx.get("profile_id") or "")
    user_goal = str(opts.get("user_goal") or "").strip()
    intensity = str(opts.get("intensity") or "dinamico").lower()
    variant_seed = int(opts.get("variant_seed") or 0)
    seed_key = f"{clip.get('id', '')}|{clip.get('title', '')}|{int(c_start)}"
    base_hash = sum((i + 1) * ord(ch) for i, ch in enumerate(seed_key)) + variant_seed * 7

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
    sit = _classify_clip_situation(clip, segs_rel, ctx, user_goal)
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

    # 1. Cold-Open Hook Video+Audio (1.5s justo antes del clímax) + Hook textual 3 líneas con 3x variedad
    hook_dur = 0.0
    hook_zooms_cycle = ["zoom_in", "zoom_out", "zoom_in"]
    hook_trans_cycle = ["fadewhite", "wipeleft", "smoothleft", "zoomin"]
    if opts.get("hook_cold_open", True) and dur >= 5.0:
        t_end = min(dur, max(1.75, climax_anchor))
        t_start = max(0.0, t_end - 1.65)
        hook_dur = round(max(1.2, t_end - t_start), 2)
        req_hz = str(opts.get("hook_zoom") or "zoom_in")
        hook_zoom = hook_zooms_cycle[(base_hash + 1) % 2] if (variant_seed > 0 and req_hz != "none") else req_hz
        hook_trans = hook_trans_cycle[base_hash % len(hook_trans_cycle)]
        mm["hook_clip"] = {
            "enabled": True,
            "src_start": round(t_start, 2),
            "src_end": round(t_end, 2),
            "zoom": hook_zoom,
            "transition": hook_trans,
            "sfx": "impact",
            "cue_text": climax["text"][:64] or f"{sit['kicker']} · Clímax",
            "reason": f"{climax['reason']} ({sit['id']})",
        }
        storyboard.append({
            "time": f"0.0s → {hook_dur:.1f}s (Cold Open)",
            "kind": "hook_clip",
            "label": f"Adelanto ({t_start:.1f}s–{t_end:.1f}s) · {hook_zoom} + {hook_trans}",
            "voice_cue": climax["text"][:54] or "(pico de audio)",
            "reason": climax["reason"],
        })
        if opts.get("sfx", True):
            mm["sfx"].append({
                "path": str(sfx_presets["whoosh"]),
                "name": "Whoosh (Corte a Intro)",
                "start": max(0.0, round(hook_dur - 0.12, 2)),
                "volume": 0.70,
                "auto_tag": "viro_hook_cut",
            })
    else:
        mm["hook_clip"] = {"enabled": False, "src_start": 0.0, "src_end": 1.6, "zoom": "zoom_in", "transition": "fadewhite"}

    if opts.get("hook_mixto", True):
        raw_title = user_goal or str(clip.get("big_caption") or clip.get("title") or "").strip()
        if not raw_title and segs_rel:
            raw_title = segs_rel[0]["text"]
        words = [w for w in raw_title.split() if w]
        top_line = sit["top_lines"][base_hash % len(sit["top_lines"])]
        bot_line = sit["bot_lines"][(base_hash + 1) % len(sit["bot_lines"])]
        if len(words) > 5 and (base_hash % 2 == 1):
            mid_phrase = " ".join(words[:4])
        else:
            mid_phrase = (" ".join(words[:4]) if words else sit["kicker"])

        accent_hex = sit["accents"][base_hash % len(sit["accents"])]
        hk_start = 0.08 if hook_dur > 0 else 0.15
        hk_end = min(dur + hook_dur, (hook_dur + 2.0) if hook_dur > 0 else min(dur, 3.2))
        y_hook = 19 if opts.get("text_behind", False) else (28 if base_hash % 2 == 0 else 33)
        mm["hooks_mixtos"] = [{
            "top": top_line,
            "mid": mid_phrase.upper()[:26],
            "bot": bot_line,
            "start": hk_start,
            "end": round(hk_end, 2),
            "x_pct": 50,
            "y_pct": y_hook,
            "size": 66 if opts.get("text_behind", False) else 70,
            "accent_color": accent_hex,
        }]
        storyboard.append({
            "time": f"{hk_start:.1f}s → {hk_end:.1f}s",
            "kind": "hooks_mixtos",
            "label": f"Hook ({sit['id']}): {top_line[:22]}",
            "voice_cue": segs_rel[0]["text"][:48] if segs_rel else raw_title[:48],
            "reason": f"Gancho contextual {sit['kicker']} (var #{variant_seed + 1})",
        })
        if opts.get("sfx", True):
            hook_sfx_key = sit["sfx_accent"] if sit["sfx_accent"] in sfx_presets else "impact"
            mm["sfx"].append({
                "path": str(sfx_presets[hook_sfx_key]),
                "name": f"{hook_sfx_key.title()} (Hook)",
                "start": hk_start,
                "volume": 0.64,
                "auto_tag": "viro_hook",
            })
    else:
        mm["hooks_mixtos"] = []

    # 2. Motion Graphics cinéticos (1 en clips cortos, hasta 2-3 variados en clips largos)
    mg_windows: list[tuple[float, float]] = []
    if opts.get("motion_graphics", True) and dur >= 7.0:
        req_mg_style = str(opts.get("mg_style", "editorial_bn"))
        mg_pool = [req_mg_style] + [st for st in sit["mg_styles"] if st != req_mg_style]
        if variant_seed > 0:
            rot = variant_seed % len(mg_pool)
            mg_pool = mg_pool[rot:] + mg_pool[:rot]

        target_mgs = 1
        if dur >= 22.0 and intensity in ("dinamico", "hyper"):
            target_mgs = 2
        if dur >= 38.0 and intensity == "hyper":
            target_mgs = 3

        mg_items: list[dict[str, Any]] = []
        # Primer MG sobre el clímax real (sin inyectar descripciones genéricas de perfil)
        mg_anchors = [(climax, mg_pool[0], sit["kicker"])]
        if target_mgs >= 2:
            early_cands = [s for s in scored_segs if 3.2 <= s["start"] <= max(4.0, climax["start"] - 4.5)]
            mid_cand = max(early_cands, key=lambda x: x["score"]) if early_cands else {
                "start": max(3.5, dur * 0.30), "end": max(5.2, dur * 0.30 + 1.8),
                "text": str(clip.get("hook") or sit["top_lines"][0]), "reason": "giro de desarrollo"
            }
            sub_lbl = (sit["tags"][1] if len(sit["tags"]) > 1 else sit["tags"][0]).upper()
            mg_anchors.insert(0, (mid_cand, mg_pool[1 % len(mg_pool)], sub_lbl))
        if target_mgs >= 3:
            late_s = min(dur - 2.6, max(climax["end"] + 2.5, dur * 0.82))
            mg_anchors.append((
                {"start": late_s, "end": min(dur - 0.3, late_s + 1.7), "text": sit["bot_lines"][0].upper(), "reason": "cierre"},
                mg_pool[2 % len(mg_pool)],
                "DESENLACE",
            ))

        for m_idx, (anc, m_style, m_sub) in enumerate(mg_anchors):
            ms = round(max(2.6, min(dur - 2.2, float(anc["start"]))), 2)
            me = round(min(dur, max(ms + 1.45, min(ms + 2.0, float(anc.get("end", ms + 1.7))))), 2)
            if any(abs(ms - ex[0]) < 4.5 for ex in mg_windows):
                continue
            mg_windows.append((ms, me))
            t_txt = str(anc.get("text") or clip.get("title") or sit["kicker"]).strip()
            w_c = t_txt.split()
            headline = (" ".join(w_c[:3]) if w_c else sit["kicker"]).upper()
            badge = (" ".join(w_c[3:6]) if len(w_c) > 3 else sit["tags"][0]).upper()
            mg_items.append({
                "style": m_style,
                "subtext": m_sub[:28],
                "headline": headline[:26],
                "badge": badge[:26],
                "start": ms,
                "end": me,
            })
            storyboard.append({
                "time": f"{ms:.1f}s → {me:.1f}s",
                "kind": "motion_graphics",
                "label": f"MG {m_style}: {headline[:20]}",
                "voice_cue": t_txt[:52],
                "reason": str(anc.get("reason") or climax["reason"]),
            })
            if opts.get("sfx", True):
                if m_idx == len(mg_anchors) - 1 and "riser" in sfx_presets and ms >= 1.2:
                    mm["sfx"].append({
                        "path": str(sfx_presets["riser"]),
                        "name": "Riser (Clímax MG)",
                        "start": max(0.0, round(ms - 0.75, 2)),
                        "volume": 0.56,
                        "auto_tag": f"viro_mg_riser_{m_idx}",
                    })
                mm["sfx"].append({
                    "path": str(sfx_presets["whoosh"]),
                    "name": "Whoosh (Motion Graphic)",
                    "start": max(0.0, round(ms - 0.08, 2)),
                    "volume": 0.66,
                    "auto_tag": f"viro_mg_{m_idx}",
                })
        mm["motion_graphics"] = mg_items
    else:
        mm["motion_graphics"] = []

    # 3. Smart Overlays guiados por LORE/META y frases habladas (2 a 4 tarjetas)
    if opts.get("smart_overlays", True):
        req_theme = str(opts.get("overlay_theme", "apple_glass"))
        theme_pool = [req_theme] + [th for th in sit["ov_themes"] if th != req_theme]
        if variant_seed > 0:
            rot = variant_seed % len(theme_pool)
            theme_pool = theme_pool[rot:] + theme_pool[:rot]

        target_ovs = 2 if intensity == "sutil" else (4 if intensity == "hyper" and dur >= 35.0 else 3)
        candidates = sorted(scored_segs, key=lambda x: x["score"], reverse=True)
        # Complementar con puntos rítmicos si hay pocos segmentos hablados o colisionan con MG
        ov_step = max(4.5, dur / (target_ovs + 2))
        fallback_titles = [
            str(clip.get("hook") or sit["top_lines"][0])[:36],
            sit["top_lines"][(base_hash + 1) % len(sit["top_lines"])][:36],
            sit["bot_lines"][base_hash % len(sit["bot_lines"])][:36],
            str(clip.get("title") or sit["kicker"])[:36],
        ]
        for o_i in range(1, target_ovs + 3):
            ot = round(min(dur - 2.8, max(2.0, o_i * ov_step + ((base_hash % 3) * 0.4))), 2)
            candidates.append({
                "start": ot,
                "end": min(dur, ot + 2.7),
                "text": fallback_titles[(o_i - 1) % len(fallback_titles)],
                "score": 4.0,
                "reason": f"ancla visual {sit['kicker']}",
            })
        overlays: list[dict[str, Any]] = []
        used_times: list[float] = []
        clean_type = str(clip.get("clip_type") or sit["tags"][0]).strip()[:18]
        y_positions = [32, 37, 29, 39]

        for idx_ov, cand in enumerate(candidates):
            if len(overlays) >= target_ovs:
                break
            ov_s = round(max(2.0, min(dur - 2.6, cand["start"])), 2)
            if any(abs(ov_s - ut) < 3.6 for ut in used_times):
                continue
            if any(not (ov_s + 2.4 < mw[0] or ov_s > mw[1] + 0.3) for mw in mg_windows):
                continue
            used_times.append(ov_s)
            ov_e = round(min(dur, ov_s + 2.7), 2)
            ov_t = theme_pool[len(overlays) % len(theme_pool)]
            snippet = cand["text"][:36] or clean_type
            kicker_lbl = sit["kicker"] if len(overlays) == 0 else (sit["tags"][len(overlays) % len(sit["tags"])].upper())
            overlays.append({
                "theme": ov_t,
                "kicker": kicker_lbl[:24],
                "title": snippet,
                "tags": sit["tags"][:2] + [f"{min(99, max(74, int(cand['score'] * 10)))}% energía"],
                "stat": f"{min(99, max(82, int(clip.get('rate') or 90)))}%" if len(overlays) in (0, 2) else "",
                "start": ov_s,
                "end": ov_e,
                "x_pct": 50,
                "y_pct": y_positions[(len(overlays) + base_hash) % len(y_positions)],
                "width": 780,
            })
            storyboard.append({
                "time": f"{ov_s:.1f}s → {ov_e:.1f}s",
                "kind": "smart_overlays",
                "label": f"Card {ov_t}: {snippet[:22]}",
                "voice_cue": cand["text"][:52],
                "reason": cand["reason"],
            })
            if opts.get("sfx", True):
                ov_sfx_key = "level_up" if len(overlays) == 1 else ("chime" if len(overlays) % 2 == 0 else "pop")
                mm["sfx"].append({
                    "path": str(sfx_presets.get(ov_sfx_key, sfx_presets["pop"])),
                    "name": f"{ov_sfx_key.title()} (Smart Overlay)",
                    "start": ov_s,
                    "volume": 0.54,
                    "auto_tag": f"viro_ov_{len(overlays)}",
                })
        if not overlays:
            ov_s = round(min(max(2.2, dur * 0.25), max(2.2, dur - 2.8)), 1)
            ov_e = round(min(dur, ov_s + 2.7), 1)
            overlays.append({
                "theme": theme_pool[0],
                "kicker": sit["kicker"],
                "title": clean_type,
                "tags": sit["tags"][:2],
                "stat": f"{int(clip.get('rate') or 90)}%",
                "start": ov_s,
                "end": ov_e,
                "x_pct": 50,
                "y_pct": 34,
                "width": 780,
            })
        mm["smart_overlays"] = overlays
    else:
        mm["smart_overlays"] = []

    # 4. Zooms In/Out dinámicos rítmicos (3 a 7 golpes visuales distribuidos por voz + ritmo)
    if opts.get("auto_zooms", True):
        target_zooms = 3 if intensity == "sutil" else (7 if intensity == "hyper" else 5)
        zooms: list[dict[str, Any]] = []
        z_candidates = sorted(scored_segs, key=lambda x: x["score"], reverse=True)
        # Rellenar beats distribuidos si hay pocos segmentos hablados
        beat_step = max(3.0, (dur - 2.0) / (target_zooms + 4))
        for b_i in range(1, target_zooms + 5):
            bt = round(min(dur - 1.8, 1.5 + b_i * beat_step + ((base_hash % 3) * 0.25)), 2)
            if bt >= 1.6:
                z_candidates.append({"start": bt, "end": min(dur, bt + 1.8), "text": "(ritmo de edición)", "score": 1.0, "reason": "pulso de retención visual"})

        min_z_gap = 2.4 if intensity == "hyper" else 2.8
        focus_y_cycle = [26, 46, 32, 54]
        zoom_scales = [1.22, 1.28, 1.20, 1.32]
        for zc in z_candidates:
            if len(zooms) >= target_zooms:
                break
            zs = round(float(zc["start"]), 2)
            if zs < 1.3 or zs > dur - 1.4:
                continue
            if any(not (zs + 1.4 < mw[0] or zs > mw[1]) for mw in mg_windows):
                continue
            if any(abs(zs - float(ez["start"])) < min_z_gap for ez in zooms):
                continue
            ze = round(min(dur, max(zs + 1.45, min(zs + 2.3, float(zc.get("end", zs + 1.9)) + 0.45))), 2)
            z_idx = len(zooms)
            direction = "in" if (z_idx + variant_seed) % 2 == 0 else "out"
            z_mag = zoom_scales[(z_idx + base_hash) % len(zoom_scales)]
            if intensity == "hyper":
                z_mag = round(min(1.36, z_mag + 0.05), 2)
            zooms.append({
                "start": zs,
                "end": ze,
                "zoom": z_mag,
                "direction": direction,
                "focus_x_pct": 50,
                "focus_y_pct": focus_y_cycle[(z_idx + base_hash) % len(focus_y_cycle)],
            })
            storyboard.append({
                "time": f"{zs:.1f}s → {ze:.1f}s",
                "kind": "zooms",
                "label": f"Zoom {direction.upper()} {z_mag}×",
                "voice_cue": str(zc.get("text") or "(énfasis)")[:52],
                "reason": str(zc.get("reason") or "énfasis dinámico"),
            })
        mm["zooms"] = sorted(zooms, key=lambda x: float(x["start"]))
    else:
        mm["zooms"] = []

    mm["storyboard"] = storyboard
    mm["situation_id"] = sit["id"]
    mm["intensity"] = intensity
    mm["variant_seed"] = variant_seed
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
