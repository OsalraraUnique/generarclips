import argparse
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any
from faster_whisper import WhisperModel
from proyectos import registrar_cuda_dlls
from viro_effects import build_viro_ass_events, ensure_builtin_sfx_presets, render_webcam_alpha_matte

registrar_cuda_dlls()

FONTS_DIR = Path(__file__).resolve().parent / "fonts"


def _cargar_font_aliases() -> dict[str, str]:
    p = FONTS_DIR / "font_aliases.json"
    if p.is_file():
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(d, dict):
                return {str(k): str(v) for k, v in d.items()}
        except Exception:
            pass
    return {}


_FONT_ALIASES = _cargar_font_aliases()


def _resolver_fuente_ass(nombre: str) -> str:
    n = str(nombre or "Arial Black").strip()
    return _FONT_ALIASES.get(n, n)


def _ass_filter_expr(ass_escapado: Path | str) -> str:
    if isinstance(ass_escapado, Path):
        ass_escapado = escapar_ruta_ffmpeg(ass_escapado)
    if FONTS_DIR.is_dir():
        return f"ass='{ass_escapado}':fontsdir='{escapar_ruta_ffmpeg(FONTS_DIR)}'"
    return f"ass='{ass_escapado}'"


ESTILOS_BASE = {
    # (Fontname, TamNormal, TamEnfasis, PrimaryColour, SecondaryColour, Outline, Shadow, MarginV)
    "dinamico": ("Arial Black", 64, 76, "&H0000FFFF", "&H00FFFFFF", 4, 2, 280),
    "hormozi": ("Impact", 74, 84, "&H00FFFFFF", "&H0000E5FF", 5, 3, 300),
    "bounce_pop": ("Montserrat", 66, 78, "&H00FFFFFF", "&H0015CCFA", 5, 3, 295),
    "zoom_punch": ("Anton", 74, 88, "&H00FFFFFF", "&H0022E5FF", 6, 3, 300),
    "glitch_cyber": ("Orbitron", 56, 68, "&H00FFE522", "&H00B672F4", 4, 3, 290),
    "wave_rgb": ("Rubik", 64, 76, "&H00FFFFFF", "&H00A3DE4E", 5, 2, 295),
    "highlight_pill": ("Plus Jakarta Sans", 62, 74, "&H00FFFFFF", "&H004EDEA3", 4, 2, 285),
    "mrbeast_bold": ("Bangers", 74, 86, "&H00FFFFFF", "&H0047E0FD", 6, 4, 305),
    "arcade_pixel": ("Press Start 2P", 42, 48, "&H0047E0FD", "&H0022D3EE", 4, 2, 290),
    "horror_shake": ("Creepster", 68, 80, "&H00FFFFFF", "&H004444EF", 5, 4, 295),
    "comic_slam": ("Luckiest Guy", 66, 78, "&H00FFF9C4", "&H0079F2FF", 5, 3, 295),
    "minimal_blur": ("Outfit", 60, 70, "&H00FFFFFF", "&H00ADC6FF", 3, 2, 275),
    "podcast_pro": ("Inter", 56, 64, "&H00FFFFFF", "&H00A3DE4E", 9, 0, 275),
    "storytelling": ("Georgia", 62, 74, "&H00FFFFFF", "&H004444EF", 4, 3, 290),
    "editorial": ("Arial Black", 60, 72, "&H00FFFFFF", "&H001E1EE1", 5, 2, 285),
    "marca": ("Arial", 58, 68, "&H00F8FAFC", "&H004EDEA3", 3, 2, 275),
    "caja": ("Arial Black", 58, 66, "&H00FFFFFF", "&H0022D3EE", 10, 0, 280),
    "karaoke": ("Arial Black", 64, 72, "&H0038BDF8", "&H00FFFFFF", 4, 2, 280),
    "pop": ("Arial Black", 66, 78, "&H00FACC15", "&H00FFFFFF", 5, 3, 290),
    "neon": ("Arial Black", 62, 74, "&H00FF79F2", "&H00FFF9C4", 5, 4, 280),
    "limpio": ("Arial", 58, 68, "&H00FFFFFF", "&H00E2E8F0", 3, 2, 260),
    "impacto": ("Impact", 72, 84, "&H00F6AD55", "&H00FFFFFF", 5, 3, 280),
    "sunset": ("Arial Black", 66, 78, "&H003882FF", "&H007CE4FF", 4, 2, 280),
    "typer": ("Consolas", 58, 68, "&H0072F5A6", "&H00FFFFFF", 3, 2, 280),
    "crafty": ("Comic Sans MS", 62, 72, "&H0060A5FA", "&H00FDE047", 5, 3, 280),
    "minecraft": ("Minecraftia", 58, 70, "&H0055FFFF", "&H00FFFFFF", 5, 3, 285),
}


def parse_tiempo_a_segundos(valor: str | float | int) -> float:
    if isinstance(valor, (int, float)):
        return max(0.0, float(valor))
    txt = str(valor).strip()
    if re.fullmatch(r"\d+(?:\.\d+)?", txt):
        return max(0.0, float(txt))
    partes = txt.split(":")
    try:
        if len(partes) == 3:
            return max(0.0, int(partes[0]) * 3600 + int(partes[1]) * 60 + float(partes[2]))
        if len(partes) == 2:
            return max(0.0, int(partes[0]) * 60 + float(partes[1]))
    except Exception:
        pass
    return 0.0


def formato_ass(segundos: float) -> str:
    segundos = max(0.0, segundos)
    h = int(segundos // 3600)
    m = int((segundos % 3600) // 60)
    s = int(segundos % 60)
    cs = int(round((segundos - int(segundos)) * 100))
    if cs >= 100:
        cs = 99
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def escapar_ruta_ffmpeg(ruta: Path) -> str:
    texto = ruta.resolve().as_posix()
    texto = texto.replace(":", "\\:")
    texto = texto.replace("'", "\\'")
    return texto


def hex_a_ass_bgr(hex_color: str, fallback: str = "&H0000FFFF", alpha_hex: str = "00") -> str:
    limpio = (hex_color or "").strip().lstrip("#")
    if len(limpio) == 6 and re.fullmatch(r"[0-9a-fA-F]{6}", limpio):
        rr = limpio[0:2]
        gg = limpio[2:4]
        bb = limpio[4:6]
        return f"&H{alpha_hex}{bb}{gg}{rr}".upper()
    return fallback


def es_linea_importante(texto: str) -> bool:
    limpio = texto.strip()
    if not limpio:
        return False
    if "!" in limpio or "?" in limpio or "¡" in limpio or "¿" in limpio:
        return True
    palabras = re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9']+", limpio)
    if palabras and all(p.isupper() and len(p) > 1 for p in palabras):
        return True
    return len(limpio) <= 24


def _escapar_texto_ass(texto: str) -> str:
    return texto.replace("{", "\\{").replace("}", "\\}").strip()


def _transcribir_audio_a_segmentos(
    audio_path: Path,
    idioma: str = "es",
    umbral_silencio_seg: float = 0.45,
) -> list[dict[str, Any]]:
    vad_params = {
        "min_silence_duration_ms": int(umbral_silencio_seg * 1000),
        "speech_pad_ms": 110,
    }
    lang_arg = None if not idioma or idioma == "auto" else idioma

    try:
        model = WhisperModel("small", device="cuda", compute_type="float16")
        segments_gen, _ = model.transcribe(
            str(audio_path),
            language=lang_arg,
            vad_filter=True,
            vad_parameters=vad_params,
            word_timestamps=True,
        )
        raw_segments = list(segments_gen)
    except Exception as e:
        print(f"Aviso: no se pudo transcribir en CUDA ({e}), usando CPU/int8...")
        model = WhisperModel("small", device="cpu", compute_type="int8")
        segments_gen, _ = model.transcribe(
            str(audio_path),
            language=lang_arg,
            vad_filter=True,
            vad_parameters=vad_params,
            word_timestamps=True,
        )
        raw_segments = list(segments_gen)

    salida: list[dict[str, Any]] = []
    for seg in raw_segments:
        words_out: list[dict[str, Any]] = []
        for w in (getattr(seg, "words", None) or []):
            w_txt = (w.word or "").strip()
            if not w_txt:
                continue
            ws = max(0.0, float(w.start))
            we = max(ws + 0.06, float(w.end))
            words_out.append({"start": ws, "end": we, "word": w_txt})
        texto = " ".join(w["word"] for w in words_out).strip() if words_out else " ".join((seg.text or "").split())
        if not texto:
            continue
        s0 = words_out[0]["start"] if words_out else max(0.0, float(seg.start))
        e0 = words_out[-1]["end"] if words_out else max(s0 + 0.25, float(seg.end))
        salida.append({"start": s0, "end": e0, "text": texto, "words": words_out})
    return salida


def _dividir_en_bloques_voz(
    segmentos: list[dict[str, Any]],
    inicio_clip_seg: float,
    fin_clip_seg: float,
    umbral_silencio_seg: float = 0.45,
    max_palabras: int = 4,
    mayusculas: bool = False,
) -> list[tuple[float, float, str, list[tuple[float, float, str]], int]]:
    """Convierte segmentos (absolutos o relativos) en bloques ceñidos a tiempos de voz conservando speaker."""
    bloques: list[tuple[float, float, str, list[tuple[float, float, str]], int]] = []
    dur_clip = max(0.5, fin_clip_seg - inicio_clip_seg)

    for seg in segmentos:
        spk = max(0, min(3, int(seg.get("speaker", 0) or 0)))
        raw_words = seg.get("words") or []
        palabras_en_rango: list[tuple[float, float, str]] = []

        if raw_words:
            # Verificar si el usuario editó seg["text"] y las palabras coinciden o divergen
            texto_seg = " ".join(str(seg.get("text") or "").split())
            texto_palabras = " ".join(str(w.get("word") or "").strip() for w in raw_words).strip()

            if texto_seg and texto_palabras and texto_seg != texto_palabras:
                # Redistribuir el texto editado uniformemente en el rango del segmento
                s_abs = max(inicio_clip_seg, float(seg.get("start", 0.0)))
                e_abs = min(fin_clip_seg, float(seg.get("end", s_abs + 0.4)))
                if e_abs <= s_abs:
                    continue
                tokens = texto_seg.split()
                paso = (e_abs - s_abs) / max(1, len(tokens))
                for i, tok in enumerate(tokens):
                    tok_clean = _escapar_texto_ass(tok.upper() if mayusculas else tok)
                    if not tok_clean:
                        continue
                    ws = (s_abs - inicio_clip_seg) + i * paso
                    we = (s_abs - inicio_clip_seg) + (i + 1) * paso
                    palabras_en_rango.append((max(0.0, ws), max(ws + 0.06, we), tok_clean))
            else:
                for w in raw_words:
                    ws_abs = float(w.get("start", 0.0))
                    we_abs = float(w.get("end", ws_abs + 0.1))
                    if we_abs < inicio_clip_seg or ws_abs > fin_clip_seg:
                        continue
                    ws_rel = max(0.0, ws_abs - inicio_clip_seg)
                    we_rel = min(dur_clip, max(ws_rel + 0.06, we_abs - inicio_clip_seg))
                    txt = str(w.get("word") or "").strip()
                    if mayusculas:
                        txt = txt.upper()
                    tok = _escapar_texto_ass(txt)
                    if tok:
                        palabras_en_rango.append((ws_rel, we_rel, tok))
        else:
            s_abs = float(seg.get("start", 0.0))
            e_abs = float(seg.get("end", s_abs + 0.4))
            if e_abs < inicio_clip_seg or s_abs > fin_clip_seg:
                continue
            s_rel = max(0.0, s_abs - inicio_clip_seg)
            e_rel = min(dur_clip, max(s_rel + 0.25, e_abs - inicio_clip_seg))
            texto_seg = " ".join(str(seg.get("text") or "").split())
            if mayusculas:
                texto_seg = texto_seg.upper()
            tokens = texto_seg.split()
            if not tokens:
                continue
            paso = (e_rel - s_rel) / len(tokens)
            for i, tok in enumerate(tokens):
                tok_clean = _escapar_texto_ass(tok)
                if tok_clean:
                    ws = s_rel + i * paso
                    we = s_rel + (i + 1) * paso
                    palabras_en_rango.append((ws, max(ws + 0.06, we), tok_clean))

        if not palabras_en_rango:
            continue

        # Agrupar palabras por pausas de silencio y límite máximo de palabras por línea
        actual: list[tuple[float, float, str]] = []
        for item in palabras_en_rango:
            if not actual:
                actual.append(item)
                continue
            gap = item[0] - actual[-1][1]
            if gap >= umbral_silencio_seg or len(actual) >= max_palabras:
                texto_blk = " ".join(p[2] for p in actual).strip()
                if texto_blk:
                    bloques.append((actual[0][0], max(actual[-1][1], actual[0][0] + 0.16), texto_blk, list(actual), spk))
                actual = [item]
            else:
                actual.append(item)

        if actual:
            texto_blk = " ".join(p[2] for p in actual).strip()
            if texto_blk:
                bloques.append((actual[0][0], max(actual[-1][1], actual[0][0] + 0.16), texto_blk, list(actual), spk))

    # Evitar solapamientos entre bloques adyacentes manteniendo estricto silencio entre pausas
    bloques.sort(key=lambda b: b[0])
    for i in range(len(bloques) - 1):
        s0, e0, txt0, w0, spk0 = bloques[i]
        s1 = bloques[i + 1][0]
        if e0 > s1:
            e0 = max(s0 + 0.08, s1 - 0.01)
            bloques[i] = (s0, e0, txt0, w0, spk0)

    return bloques


DEFAULT_VOICE_COLORS = ["#FFFFFF", "#22D3EE", "#4EDEA3", "#F472B6"]


def generar_ass_desde_segmentos(
    segmentos: list[dict[str, Any]],
    ass_path: Path,
    inicio_clip_seg: float = 0.0,
    fin_clip_seg: float = 999999.0,
    estilo: str = "dinamico",
    umbral_silencio_seg: float = 0.45,
    override_estilo: dict[str, Any] | None = None,
    margin_v_override: int | None = None,
    margin_l_override: int | None = None,
    margin_r_override: int | None = None,
) -> None:
    fuente, tam_norm, tam_enf, col_norm, col_enf, borde, sombra, margin_v = ESTILOS_BASE.get(
        estilo, ESTILOS_BASE["dinamico"]
    )
    ov = override_estilo or {}

    if ov.get("fuente"):
        fuente = str(ov["fuente"]).strip()
    fuente_ass = _resolver_fuente_ass(fuente)
    if ov.get("tamano") is not None:
        tam_norm = max(24, min(140, int(ov["tamano"])))
        tam_enf = int(round(tam_norm * 1.16))
    if ov.get("color"):
        col_norm = hex_a_ass_bgr(str(ov["color"]), col_norm)
    if ov.get("color_activo"):
        col_enf = hex_a_ass_bgr(str(ov["color_activo"]), col_enf)
    elif ov.get("color") and estilo not in ("hormozi", "karaoke", "caja", "podcast_pro"):
        col_enf = col_norm
    if ov.get("contorno") is not None:
        borde = max(0, min(18, int(ov["contorno"])))
    if ov.get("sombra") is not None:
        sombra = max(0, min(18, int(ov["sombra"])))

    negrita = -1 if ov.get("negrita", True) else 0
    mayusculas = bool(ov.get("mayusculas", estilo in ("hormozi", "impacto", "zoom_punch", "mrbeast_bold", "comic_slam")))
    max_palabras = max(1, min(10, int(ov.get("max_palabras_linea", 4))))

    border_style = 3 if estilo in ("caja", "podcast_pro") else 1
    alpha_bg = "55"
    if ov.get("fondo_opacidad") is not None:
        op = max(0, min(100, int(ov["fondo_opacidad"])))
        alpha_val = int(round((100 - op) * 2.55))
        alpha_bg = f"{alpha_val:02X}"
        if op > 0 and border_style != 3:
            border_style = 3

    back_colour = hex_a_ass_bgr(str(ov.get("fondo_color", "#0F172A")), f"&H{alpha_bg}0F172A", alpha_hex=alpha_bg)
    outline_colour = back_colour if border_style == 3 else "&H00000000"

    final_margin_v = margin_v_override if margin_v_override is not None else margin_v
    final_margin_v = max(40, min(1760, int(final_margin_v)))
    margin_l = max(20, min(860, int(margin_l_override if margin_l_override is not None else 60)))
    margin_r = max(20, min(860, int(margin_r_override if margin_r_override is not None else 60)))
    margin_enf_l = max(20, margin_l - 8)
    margin_enf_r = max(20, margin_r - 8)

    italic_flag = -1 if estilo == "storytelling" else 0
    multi_voice = bool(ov.get("multi_voice", False))
    raw_spk_styles = ov.get("speaker_styles") if isinstance(ov.get("speaker_styles"), dict) else {}

    extra_voice_styles = ""
    voice_cols_ass: dict[int, str] = {}
    if multi_voice:
        lines_v: list[str] = []
        for spk_i in range(4):
            scfg = raw_spk_styles.get(str(spk_i)) or raw_spk_styles.get(spk_i) or {}
            v_col_hex = str(scfg.get("color") or DEFAULT_VOICE_COLORS[spk_i])
            v_col_ass = hex_a_ass_bgr(v_col_hex, col_norm)
            v_font = _resolver_fuente_ass(str(scfg.get("font") or fuente))
            voice_cols_ass[spk_i] = v_col_ass
            lines_v.append(
                f"Style: Voice_{spk_i},{v_font},{tam_norm},{v_col_ass},{col_enf},{outline_colour},{back_colour},{negrita},{italic_flag},0,0,100,100,0,0,{border_style},{borde},{sombra},2,{margin_l},{margin_r},{final_margin_v},1"
            )
        extra_voice_styles = "\n" + "\n".join(lines_v)

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Normal,{fuente_ass},{tam_norm},{col_norm},{col_enf},{outline_colour},{back_colour},{negrita},{italic_flag},0,0,100,100,0,0,{border_style},{borde},{sombra},2,{margin_l},{margin_r},{final_margin_v},1
Style: Enfasis,{fuente_ass},{tam_enf},{col_enf},{col_norm},{outline_colour},{back_colour},{negrita},{italic_flag},0,0,105,105,1,0,{border_style},{borde + 1},{sombra + 1},2,{margin_enf_l},{margin_enf_r},{final_margin_v + 12},1{extra_voice_styles}

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    bloques = _dividir_en_bloques_voz(
        segmentos=segmentos,
        inicio_clip_seg=inicio_clip_seg,
        fin_clip_seg=fin_clip_seg,
        umbral_silencio_seg=umbral_silencio_seg,
        max_palabras=max_palabras,
        mayusculas=mayusculas,
    )

    eventos: list[str] = []
    col_enf_tag = col_enf if col_enf.startswith("&H") else "&H0000E5FF"
    col_norm_tag = col_norm if col_norm.startswith("&H") else "&H00FFFFFF"
    rgb_palette = ("&H00F8BD38", "&H00B672F4", "&H00A3DE4E", "&H0015CCFA")

    word_highlight_styles = (
        "hormozi", "storytelling", "editorial", "bounce_pop", "zoom_punch",
        "glitch_cyber", "wave_rgb", "highlight_pill", "mrbeast_bold",
        "arcade_pixel", "comic_slam", "podcast_pro",
    )

    for blk_idx, (inicio_t, fin_t, texto, palabras_blk, spk) in enumerate(bloques):
        sname = f"Voice_{spk}" if multi_voice else "Normal"
        base_col_tag = voice_cols_ass.get(spk, col_norm_tag) if multi_voice else col_norm_tag

        if estilo == "typer" and palabras_blk:
            for idx, (w_start, w_end, _) in enumerate(palabras_blk):
                fin_paso = palabras_blk[idx + 1][0] if idx + 1 < len(palabras_blk) else max(w_end, fin_t)
                fin_paso = max(w_start + 0.06, fin_paso)
                parcial = " ".join(p[2] for p in palabras_blk[: idx + 1]).strip()
                eventos.append(
                    f"Dialogue: 0,{formato_ass(w_start)},{formato_ass(fin_paso)},{sname},,0,0,0,,{parcial}"
                )
            continue

        if estilo in word_highlight_styles and palabras_blk:
            blur_fx = "\\blur4" if estilo in ("storytelling", "glitch_cyber") else ""
            tilt_base = ""
            if estilo == "mrbeast_bold":
                ang = -3 if (blk_idx % 2 == 0) else 3
                tilt_base = f"\\frz{ang}"
            elif estilo == "comic_slam":
                tilt_base = "\\frz-2"

            for idx, (w_start, w_end, _) in enumerate(palabras_blk):
                fin_paso = palabras_blk[idx + 1][0] if idx + 1 < len(palabras_blk) else max(w_end, fin_t)
                fin_paso = max(w_start + 0.06, fin_paso)
                partes = []
                for j, (_, _, tok) in enumerate(palabras_blk):
                    if j == idx:
                        active_col = rgb_palette[j % len(rgb_palette)] if estilo == "wave_rgb" else col_enf_tag
                        if estilo == "bounce_pop":
                            anim = "\\fscx76\\fscy132\\t(0,75,\\fscx114\\fscy94)\\t(75,130,\\fscx108\\fscy108)"
                        elif estilo == "zoom_punch":
                            anim = "\\fscx134\\fscy134\\t(0,95,\\fscx110\\fscy110)"
                        elif estilo == "glitch_cyber":
                            jit = 4 if (j % 2 == 0) else -4
                            anim = f"\\frz{jit}\\blur3\\t(0,70,\\frz0\\blur0)\\fscx112\\fscy112"
                        elif estilo == "highlight_pill":
                            anim = "\\bord9\\3c&H004EDEA3&\\blur3\\fscx112\\fscy112"
                        elif estilo == "arcade_pixel":
                            anim = "\\fscx122\\fscy122\\t(0,60,\\fscx108\\fscy108)"
                        else:
                            anim = f"{blur_fx}\\fscx115\\fscy115"
                        partes.append(f"{{\\c{active_col}{anim}}}{tok}{{\\c{base_col_tag}\\blur0\\3c{outline_colour}\\bord{borde}\\fscx100\\fscy100}}")
                    else:
                        partes.append(tok)
                eventos.append(
                    f"Dialogue: 1,{formato_ass(w_start)},{formato_ass(fin_paso)},{sname},,0,0,0,,{{{tilt_base}}}{' '.join(partes)}"
                )
            continue

        if estilo == "karaoke" and palabras_blk:
            k_parts = []
            for idx, (w_start, w_end, tok) in enumerate(palabras_blk):
                next_s = palabras_blk[idx + 1][0] if idx + 1 < len(palabras_blk) else w_end
                dur_cs = max(6, int(round((max(w_end, next_s) - w_start) * 100)))
                k_parts.append(f"{{\\kf{dur_cs}}}{tok}")
            eventos.append(
                f"Dialogue: 0,{formato_ass(inicio_t)},{formato_ass(fin_t)},{sname},,0,0,0,,{' '.join(k_parts)}"
            )
            continue

        inicio_str = formato_ass(inicio_t)
        fin_str = formato_ass(fin_t)

        if estilo == "pop":
            texto_ass = f"{{\\fscx76\\fscy76\\t(0,85,\\fscx108\\fscy108)\\t(85,150,\\fscx100\\fscy100)}}{texto}"
            eventos.append(f"Dialogue: 1,{inicio_str},{fin_str},{sname},,0,0,0,,{texto_ass}")
        elif estilo == "horror_shake":
            texto_ass = f"{{\\frz-3\\t(0,60,\\frz3)\\t(60,120,\\frz-2)\\t(120,180,\\frz0)\\blur1.8}}{texto}"
            eventos.append(f"Dialogue: 1,{inicio_str},{fin_str},{sname},,0,0,0,,{texto_ass}")
        elif estilo == "minimal_blur":
            texto_ass = f"{{\\blur8\\t(0,140,\\blur0)\\fad(60,60)}}{texto}"
            eventos.append(f"Dialogue: 1,{inicio_str},{fin_str},{sname},,0,0,0,,{texto_ass}")
        elif estilo == "neon":
            texto_ass = f"{{\\fad(50,50)\\blur1.2}}{texto}"
            eventos.append(f"Dialogue: 1,{inicio_str},{fin_str},{sname},,0,0,0,,{texto_ass}")
        elif es_linea_importante(texto) and not multi_voice:
            texto_ass = f"{{\\fad(50,50)\\fscx110\\fscy110\\t(0,100,\\fscx100\\fscy100)}}{texto}"
            eventos.append(f"Dialogue: 1,{inicio_str},{fin_str},Enfasis,,0,0,0,,{texto_ass}")
        else:
            texto_ass = f"{{\\fad(45,45)}}{texto}"
            eventos.append(f"Dialogue: 0,{inicio_str},{fin_str},{sname},,0,0,0,,{texto_ass}")

    ass_path.write_text(header + "\n".join(eventos) + "\n", encoding="utf-8")


def generar_ass_dinamico(
    audio_path: Path,
    ass_path: Path,
    idioma: str = "es",
    estilo: str = "dinamico",
    umbral_silencio_seg: float = 0.45,
    override_estilo: dict[str, Any] | None = None,
    margin_v_override: int | None = None,
    margin_lr_override: int | None = None,
) -> None:
    segs = _transcribir_audio_a_segmentos(audio_path, idioma=idioma, umbral_silencio_seg=umbral_silencio_seg)
    if (override_estilo or {}).get("multi_voice") and segs:
        try:
            from detector_viral import diarizar_segmentos_por_voz
            diarizar_segmentos_por_voz(audio_path, segs, offset_seg=0.0, max_speakers=4)
        except Exception:
            pass
    generar_ass_desde_segmentos(
        segmentos=segs,
        ass_path=ass_path,
        inicio_clip_seg=0.0,
        fin_clip_seg=999999.0,
        estilo=estilo,
        umbral_silencio_seg=umbral_silencio_seg,
        override_estilo=override_estilo,
        margin_v_override=margin_v_override,
        margin_l_override=margin_lr_override,
        margin_r_override=margin_lr_override,
    )


def _par(valor: int) -> int:
    v = int(round(valor))
    return v if v % 2 == 0 else v - 1


def _tiene_pista_audio(video_path: Path, pista: int = 0) -> bool:
    try:
        proc = subprocess.run(
            ["ffprobe", "-v", "quiet", "-select_streams", "a", "-show_entries", "stream=index", "-of", "json", str(video_path)],
            capture_output=True, text=True, errors="ignore", timeout=10,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            streams = json.loads(proc.stdout).get("streams") or []
            return 0 <= pista < len(streams)
    except Exception:
        pass
    return True


def _probe_duration_fps(video_path: Path) -> tuple[float, float]:
    dur = 3.0
    fps = 30.0
    try:
        proc = subprocess.run(
            ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(video_path)],
            capture_output=True, text=True, errors="ignore", timeout=10,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            info = json.loads(proc.stdout)
            fmt = info.get("format") or {}
            if fmt.get("duration"):
                dur = max(0.2, float(fmt["duration"]))
            v_stream = next((s for s in (info.get("streams") or []) if s.get("codec_type") == "video"), None)
            if v_stream and v_stream.get("r_frame_rate") and "/" in str(v_stream["r_frame_rate"]):
                num, den = str(v_stream["r_frame_rate"]).split("/", 1)
                if float(den) > 0:
                    cand = float(num) / float(den)
                    if 15.0 <= cand <= 120.0:
                        fps = cand
    except Exception:
        pass
    return dur, fps


def _probe_video_dims(video_path: Path) -> tuple[int, int, float]:
    w, h, dur = 0, 0, 0.0
    try:
        proc = subprocess.run(
            ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(video_path)],
            capture_output=True, text=True, errors="ignore", timeout=10,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            info = json.loads(proc.stdout)
            fmt = info.get("format") or {}
            if fmt.get("duration"):
                dur = max(0.2, float(fmt["duration"]))
            v_stream = next((s for s in (info.get("streams") or []) if s.get("codec_type") == "video"), None)
            if v_stream:
                w = int(v_stream.get("width") or 0)
                h = int(v_stream.get("height") or 0)
    except Exception:
        pass
    return w, h, dur


def _clamp_crop_to_dims(crop_str: str, src_w: int, src_h: int) -> str:
    if src_w <= 2 or src_h <= 2 or not crop_str:
        return crop_str
    parts = str(crop_str).split(":")
    if len(parts) != 4:
        return crop_str
    try:
        cw, ch, cx, cy = [int(round(float(p))) for p in parts]
    except Exception:
        return crop_str
    cx = max(0, min(cx, max(0, src_w - 40)))
    cy = max(0, min(cy, max(0, src_h - 40)))
    cw = max(40, min(cw, src_w - cx))
    ch = max(40, min(ch, src_h - cy))
    return f"{cw}:{ch}:{cx}:{cy}"


def _rewrite_ffmpeg_cpu_cmd(cmd: list[str]) -> list[str]:
    out = list(cmd)
    preset = str(os.environ.get("FFMPEG_VIDEO_PRESET") or "veryfast").strip()
    threads = str(os.environ.get("FFMPEG_THREADS") or "").strip()
    if "h264_nvenc" in out:
        out[out.index("h264_nvenc")] = "libx264"
    if "-preset" in out:
        p_idx = out.index("-preset") + 1
        if p_idx < len(out) and out[p_idx].startswith("p"):
            out[p_idx] = preset
    if "-cq" in out:
        out[out.index("-cq")] = "-crf"
    if threads and threads.isdigit() and "-threads" not in out:
        # Insertar antes del archivo de salida
        out = out[:-1] + ["-threads", threads, out[-1]]
    return out


def _run_ffmpeg_encode(cmd_final: list[str]) -> None:
    force_cpu = str(os.environ.get("CLIPSBOT_FORCE_CPU") or "").strip().lower() in ("1", "true", "yes")
    headless_no_gpu = (
        str(os.environ.get("CLIPSBOT_HEADLESS") or "").strip().lower() in ("1", "true", "yes")
        and str(os.environ.get("CLIPSBOT_USE_GPU") or "").strip().lower() not in ("1", "true", "yes")
    )
    if (force_cpu or headless_no_gpu) and "h264_nvenc" in cmd_final:
        subprocess.run(_rewrite_ffmpeg_cpu_cmd(cmd_final), check=True)
        return
    try:
        subprocess.run(cmd_final, check=True)
    except subprocess.CalledProcessError:
        if "h264_nvenc" in cmd_final:
            print("Aviso: h264_nvenc falló o no está disponible, reintentando con libx264...")
            subprocess.run(_rewrite_ffmpeg_cpu_cmd(cmd_final), check=True)
        else:
            raise


def _concatenar_intro_outro(
    segmentos: list[Path],
    salida_final: Path,
    target_fps: float = 30.0,
) -> None:
    """Une intro + clip principal + salida normalizando resolución 1080x1920, FPS y audio."""
    cmd_inputs: list[str] = []
    filter_parts: list[str] = []
    concat_pairs: list[str] = []

    for i, seg_path in enumerate(segmentos):
        cmd_inputs.extend(["-i", str(seg_path)])
        dur_seg, _ = _probe_duration_fps(seg_path)
        has_a = _tiene_pista_audio(seg_path, 0)

        filter_parts.append(
            f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=decrease,"
            f"pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1,"
            f"fps={target_fps:.3f},format=yuv420p,setpts=PTS-STARTPTS[v{i}]"
        )
        if has_a:
            filter_parts.append(
                f"[{i}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
                f"aresample=async=1:first_pts=0,asetpts=PTS-STARTPTS[a{i}]"
            )
        else:
            filter_parts.append(
                f"anullsrc=channel_layout=stereo:sample_rate=44100:d={dur_seg:.3f}[a{i}]"
            )
        concat_pairs.append(f"[v{i}][a{i}]")

    n = len(segmentos)
    filter_parts.append(f"{''.join(concat_pairs)}concat=n={n}:v=1:a=1[catv][cata]")

    cmd = [
        "ffmpeg", "-y",
        *cmd_inputs,
        "-filter_complex", ";".join(filter_parts),
        "-map", "[catv]",
        "-map", "[cata]",
        "-c:v", "h264_nvenc",
        "-preset", "p5",
        "-cq", "20",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        str(salida_final),
    ]
    _run_ffmpeg_encode(cmd)


def _escribir_ass_documento(
    styles_lines: list[str],
    event_lines: list[str],
    ass_path: Path,
    play_w: int = 1080,
    play_h: int = 1920,
) -> None:
    """Escribe un documento ASS completo con resolución PlayRes configurable."""
    styles_txt = chr(10).join(styles_lines) if styles_lines else (
        "Style: Default,Arial Black,48,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,"
        "-1,0,0,0,100,100,0,0,1,3,1,5,20,20,20,1"
    )
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {play_w}
PlayResY: {play_h}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
{styles_txt}

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
{chr(10).join(event_lines)}
"""
    ass_path.write_text(header, encoding="utf-8")


def _construir_ass_titulos(
    titulos: list[dict[str, Any]],
    duracion_seg: float,
    ass_path: Path,
    play_w: int = 1080,
    play_h: int = 1920,
    ref_h: int | None = None,
    y_offset_px: float = 0.0,
) -> None:
    """Genera un archivo ASS independiente para títulos/textos flotantes."""
    styles_lines, event_lines = _eventos_ass_titulos(
        titulos, duracion_seg, play_w=play_w, play_h=play_h, ref_h=ref_h, y_offset_px=y_offset_px
    )
    _escribir_ass_documento(styles_lines, event_lines, ass_path, play_w=play_w, play_h=play_h)


def _eventos_ass_titulos(
    titulos: list[dict[str, Any]],
    duracion_seg: float,
    play_w: int = 1080,
    play_h: int = 1920,
    ref_h: int | None = None,
    y_offset_px: float = 0.0,
) -> tuple[list[str], list[str]]:
    styles_lines: list[str] = []
    event_lines: list[str] = []
    coord_h = ref_h if ref_h is not None else play_h

    for idx, t in enumerate(titulos):
        texto_raw = str(t.get("text") or "").strip()
        if not texto_raw:
            continue
        fuente = str(t.get("font") or "Arial Black").strip()
        tam = max(20, min(140, int(t.get("size", 56))))
        col = hex_a_ass_bgr(str(t.get("color", "#FFFFFF")), "&H00FFFFFF")
        bg_op = max(0, min(100, int(t.get("bg_opacity", 75))))
        alpha_val = int(round((100 - bg_op) * 2.55))
        alpha_hex = f"{alpha_val:02X}"
        bg_col = hex_a_ass_bgr(str(t.get("bg_color", "#0F172A")), f"&H{alpha_hex}0F172A", alpha_hex=alpha_hex)
        border_style = 3 if bg_op > 0 else 1
        outline_w = 10 if border_style == 3 else 4
        outline_col = bg_col if border_style == 3 else "&H00000000"

        sname = f"Title_{idx}"
        styles_lines.append(
            f"Style: {sname},{fuente},{tam},{col},{col},{outline_col},{bg_col},-1,0,0,0,100,100,0,0,{border_style},{outline_w},2,5,20,20,20,1"
        )

        s_t = max(0.0, float(t.get("start", 0.0)))
        e_t = min(duracion_seg, float(t.get("end", duracion_seg)))
        if e_t <= s_t:
            e_t = min(duracion_seg, s_t + 2.0)
        x_px = int(round((max(5.0, min(95.0, float(t.get("x_pct", 50.0)))) / 100.0) * play_w))
        y_px = int(round((max(2.0, min(98.0, float(t.get("y_pct", 14.0)))) / 100.0) * coord_h - y_offset_px))
        texto_esc = _escapar_texto_ass(texto_raw).replace("\n", "\\N")
        event_lines.append(
            f"Dialogue: 5,{formato_ass(s_t)},{formato_ass(e_t)},{sname},,0,0,0,,{{\\pos({x_px},{y_px})\\fad(120,120)}}{texto_esc}"
        )

    return styles_lines, event_lines


def construir_filtro_video(
    modo: str,
    cam_crop: str,
    game_crop: str,
    ass_escapado: str | None = None,
    titulos_ass_escapado: str | None = None,
    viro_ass_escapado: str | None = None,
    cam_behind_ass_escapado: str | None = None,
    cam_matte_inp_idx: int | None = None,
    cam_pos: str = "top",
    split_ratio: float = 0.333,
    blur_sigma: int = 24,
    blur_zoom: float = 1.0,
    blur_dim: float = -0.18,
    solo_multimedia: bool = False,
    image_overlays: list[tuple[int, dict[str, Any]]] | None = None,
    zooms: list[dict[str, Any]] | None = None,
    fade_in_white: float = 0.0,
    fade_out_white_at: float | None = None,
    fade_out_white_dur: float = 0.14,
) -> str:
    if modo == "split":
        ratio = max(0.20, min(0.50, float(split_ratio)))
        cam_h = max(200, _par(1920 * ratio))
        game_h = max(200, 1920 - cam_h)
        cam_chain = (
            f"[0:v]crop={cam_crop},scale=1080:{cam_h}:force_original_aspect_ratio=increase,"
            f"crop=1080:{cam_h},setsar=1"
        )
        if cam_behind_ass_escapado and cam_matte_inp_idx is not None:
            cam_part = (
                f"{cam_chain},split=2[cam_bg][cam_fg_src];"
                f"[cam_bg]{_ass_filter_expr(cam_behind_ass_escapado)}[cam_txt];"
                f"[{cam_matte_inp_idx}:v]scale=1080:{cam_h},format=gray[cam_alpha];"
                f"[cam_fg_src]format=rgba[cam_fg_rgba];"
                f"[cam_fg_rgba][cam_alpha]alphamerge[cam_fg];"
                f"[cam_txt][cam_fg]overlay=0:0:eof_action=pass,format=yuv420p[cam];"
            )
        else:
            cam_part = f"{cam_chain}[cam];"
        base_cadena = (
            f"{cam_part}"
            f"[0:v]crop={game_crop},scale=1080:{game_h}:force_original_aspect_ratio=increase,"
            f"crop=1080:{game_h},setsar=1[game];"
        )
        stack_in = "[cam][game]" if cam_pos != "bottom" else "[game][cam]"
        base_cadena += f"{stack_in}vstack=inputs=2,setsar=1[base]"
    elif modo == "gameplay_blur":
        sigma = max(4, min(60, int(blur_sigma)))
        zoom = max(0.65, min(1.6, float(blur_zoom)))
        dim = max(-0.5, min(0.0, float(blur_dim)))
        fg_w = max(320, _par(1080 * zoom))
        fg_crop = ",crop=min(iw\\,1080):min(ih\\,1920)" if fg_w > 1080 else ""
        base_src_fg = f"crop={game_crop}," if game_crop else ""
        base_src_bg = f"crop={game_crop}," if game_crop else ""
        base_cadena = (
            f"[0:v]split=2[bg_src][fg_src];"
            f"[bg_src]{base_src_bg}scale=1080:1920:force_original_aspect_ratio=increase,"
            f"crop=1080:1920,gblur=sigma={sigma},eq=brightness={dim:.2f},setsar=1[bg];"
            f"[fg_src]{base_src_fg}scale={fg_w}:-2{fg_crop},setsar=1[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1[base]"
        )
    else:
        base_src = f"[0:v]crop={game_crop}," if game_crop else "[0:v]"
        base_cadena = (
            f"{base_src}scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,setsar=1[base]"
        )

    parts = [base_cadena]
    cur_label = "base"

    for k, (inp_idx, img) in enumerate(image_overlays or []):
        width_px = max(40, min(1080, int(img.get("width", 320))))
        opacity = max(0.05, min(1.0, float(img.get("opacity", 1.0))))
        x_f = max(0.0, min(1.0, float(img.get("x_pct", 50.0)) / 100.0))
        y_f = max(0.0, min(1.0, float(img.get("y_pct", 25.0)) / 100.0))
        s_t = max(0.0, float(img.get("start", 0.0)))
        e_t = max(s_t + 0.1, float(img.get("end", 9999.0)))

        ov_lbl = f"ov{k}"
        next_lbl = f"v_img{k}"
        alpha_filter = f",colorchannelmixer=aa={opacity:.2f}" if opacity < 0.99 else ""
        parts.append(f"[{inp_idx}:v]scale={width_px}:-2,format=rgba{alpha_filter}[{ov_lbl}]")
        parts.append(
            f"[{cur_label}][{ov_lbl}]overlay=x=(W*{x_f:.3f}-w/2):y=(H*{y_f:.3f}-h/2):"
            f"shortest=1:enable='between(t\\,{s_t:.2f}\\,{e_t:.2f})'[{next_lbl}]"
        )
        cur_label = next_lbl

    valid_zooms = [
        z for z in (zooms or [])[:6]
        if isinstance(z, dict) and float(z.get("end", 0.0)) > float(z.get("start", 0.0)) + 0.15
    ]
    if valid_zooms:
        z_expr = "1"
        fx_expr = "0.5"
        fy_expr = "0.5"
        for zm in valid_zooms:
            zs = max(0.0, float(zm.get("start", 0.0)))
            ze = max(zs + 0.2, float(zm.get("end", zs + 2.0)))
            zmax = max(1.04, min(1.85, float(zm.get("zoom", 1.24))))
            dz = zmax - 1.0
            direction = str(zm.get("direction") or "in").lower()
            ramp = max(0.15, min(0.35, (ze - zs) / 3.0))
            fx = max(0.15, min(0.85, float(zm.get("focus_x_pct", 50.0)) / 100.0))
            fy = max(0.15, min(0.85, float(zm.get("focus_y_pct", 35.0)) / 100.0))
            if direction == "out":
                ramp_t = f"max(0\\,1-(t-{zs:.2f})/{max(0.25, ze - zs):.2f})"
            else:
                ramp_t = f"min(1\\,min((t-{zs:.2f})/{ramp:.2f}\\,({ze:.2f}-t)/{ramp:.2f}))"
            z_expr = f"if(between(t\\,{zs:.2f}\\,{ze:.2f})\\,1+{dz:.3f}*{ramp_t}\\,{z_expr})"
            fx_expr = f"if(between(t\\,{zs:.2f}\\,{ze:.2f})\\,{fx:.3f}\\,{fx_expr})"
            fy_expr = f"if(between(t\\,{zs:.2f}\\,{ze:.2f})\\,{fy:.3f}\\,{fy_expr})"
        parts.append(
            f"[{cur_label}]crop=w='iw/({z_expr})':h='ih/({z_expr})':"
            f"x='(iw-ow)*({fx_expr})':y='(ih-oh)*({fy_expr})':exact=1,"
            f"scale=1080:1920:eval=frame,setsar=1[v_zoom]"
        )
        cur_label = "v_zoom"

    if ass_escapado:
        next_lbl = "v_sub"
        parts.append(f"[{cur_label}]{_ass_filter_expr(ass_escapado)}[{next_lbl}]")
        cur_label = next_lbl

    if viro_ass_escapado:
        next_lbl = "v_viro"
        parts.append(f"[{cur_label}]{_ass_filter_expr(viro_ass_escapado)}[{next_lbl}]")
        cur_label = next_lbl

    if titulos_ass_escapado:
        next_lbl = "v_tit"
        parts.append(f"[{cur_label}]{_ass_filter_expr(titulos_ass_escapado)}[{next_lbl}]")
        cur_label = next_lbl

    fade_parts: list[str] = []
    if fade_in_white > 0.02:
        fade_parts.append(f"fade=t=in:st=0:d={fade_in_white:.2f}:color=white")
    if fade_out_white_at is not None and fade_out_white_dur > 0.02:
        fade_parts.append(f"fade=t=out:st={max(0.0, fade_out_white_at):.2f}:d={fade_out_white_dur:.2f}:color=white")
    if fade_parts:
        parts.append(f"[{cur_label}]{','.join(fade_parts)}[outv]")
    else:
        parts.append(f"[{cur_label}]copy[outv]")
    return ";".join(parts)


def crear_clip_vertical(
    video_entrada: Path,
    salida_final: Path,
    inicio: str,
    fin: str,
    pista_audio: int = 0,
    idioma: str = "es",
    modo: str = "gameplay",
    cam_crop: str = "600:410:12:632",
    game_crop: str = "1920:1080:0:0",
    estilo: str = "dinamico",
    incluir_subtitulos: bool = True,
    override_estilo: dict[str, Any] | None = None,
    sub_margin_v: int | None = None,
    sub_margin_lr: int | None = None,
    sub_margin_l: int | None = None,
    sub_margin_r: int | None = None,
    cam_pos: str = "top",
    split_ratio: float = 0.333,
    blur_sigma: int = 24,
    blur_zoom: float = 1.0,
    blur_dim: float = -0.18,
    transcripcion_segmentos: list[dict[str, Any]] | None = None,
    multimedia: dict[str, Any] | None = None,
    solo_multimedia: bool = False,
    out_resolution: str = "1080p",
    out_fps: int | None = None,
    watermark_text: str = "",
    _temp_subdir: Path | None = None,
    _is_hook_teaser: bool = False,
) -> None:
    carpeta_temp = _temp_subdir if _temp_subdir is not None else (salida_final.parent / "_temp_clip")
    if carpeta_temp.exists():
        shutil.rmtree(carpeta_temp, ignore_errors=True)
    carpeta_temp.mkdir(parents=True, exist_ok=True)
    salida_final.parent.mkdir(parents=True, exist_ok=True)

    src_w, src_h, src_dur = _probe_video_dims(video_entrada)
    if src_w > 0 and src_h > 0:
        if solo_multimedia and game_crop == "1920:1080:0:0" and (src_h > src_w or src_w < 1920 or src_h < 1080):
            game_crop = f"{src_w}:{src_h}:0:0"
        game_crop = _clamp_crop_to_dims(game_crop, src_w, src_h)
        cam_crop = _clamp_crop_to_dims(cam_crop, src_w, src_h)

    inicio_seg = parse_tiempo_a_segundos(inicio)
    fin_seg = parse_tiempo_a_segundos(fin)
    if solo_multimedia and not _is_hook_teaser and fin_seg <= 0.1:
        fin_seg = src_dur if src_dur > 0.2 else 60.0
    duracion_seg = max(0.8 if _is_hook_teaser else 1.0, fin_seg - inicio_seg)

    mm_raw = multimedia or {}
    hook_clip_cfg = mm_raw.get("hook_clip") if isinstance(mm_raw.get("hook_clip"), dict) else None
    if (not _is_hook_teaser) and hook_clip_cfg and hook_clip_cfg.get("enabled") and duracion_seg >= 3.5:
        hs_rel = max(0.0, min(duracion_seg - 1.0, float(hook_clip_cfg.get("src_start", 0.0))))
        he_rel = max(hs_rel + 0.8, min(duracion_seg, float(hook_clip_cfg.get("src_end", hs_rel + 1.6))))
        hook_dur = max(0.8, he_rel - hs_rel)
        hook_abs_s = inicio_seg + hs_rel
        hook_abs_e = inicio_seg + he_rel

        presets = ensure_builtin_sfx_presets()
        use_flash = str(hook_clip_cfg.get("transition") or "fadewhite") != "cut"
        hz = str(hook_clip_cfg.get("zoom") or "zoom_in").lower()

        hook_sfx: list[dict[str, Any]] = []
        if str(hook_clip_cfg.get("sfx") or "impact") != "none":
            hook_sfx.append({"path": str(presets["impact"]), "name": "impact", "start": 0.02, "volume": 0.68})
        if use_flash and hook_dur > 0.4:
            hook_sfx.append({"path": str(presets["whoosh"]), "name": "whoosh", "start": max(0.0, hook_dur - 0.16), "volume": 0.72})

        mm_hook: dict[str, Any] = {
            "images": [],
            "titles": [t for t in (mm_raw.get("titles") or []) if float(t.get("start", 99)) < hook_dur],
            "hooks_mixtos": [
                {**h, "start": 0.05, "end": min(hook_dur, max(0.8, float(h.get("end", hook_dur))))}
                for h in (mm_raw.get("hooks_mixtos") or []) if isinstance(h, dict)
            ],
            "smart_overlays": [],
            "motion_graphics": [],
            "zooms": (
                [{"start": 0.0, "end": hook_dur, "zoom": 1.26, "direction": "out" if "out" in hz else "in", "focus_x_pct": 50, "focus_y_pct": 30}]
                if hz != "none" else []
            ),
            "sfx": hook_sfx,
            "music": mm_raw.get("music"),
            "orig_volume": mm_raw.get("orig_volume", 1.0),
            "text_behind": mm_raw.get("text_behind", False),
            "_fade_out_white_at": max(0.0, hook_dur - 0.14) if use_flash else None,
        }
        hook_mp4 = carpeta_temp / "hook_teaser.mp4"
        crear_clip_vertical(
            video_entrada=video_entrada,
            salida_final=hook_mp4,
            inicio=f"{hook_abs_s:.3f}",
            fin=f"{hook_abs_e:.3f}",
            pista_audio=pista_audio,
            idioma=idioma,
            modo=modo,
            cam_crop=cam_crop,
            game_crop=game_crop,
            estilo=estilo,
            incluir_subtitulos=incluir_subtitulos,
            override_estilo=override_estilo,
            sub_margin_v=sub_margin_v,
            sub_margin_lr=sub_margin_lr,
            sub_margin_l=sub_margin_l,
            sub_margin_r=sub_margin_r,
            cam_pos=cam_pos,
            split_ratio=split_ratio,
            blur_sigma=blur_sigma,
            blur_zoom=blur_zoom,
            blur_dim=blur_dim,
            transcripcion_segmentos=transcripcion_segmentos,
            multimedia=mm_hook,
            solo_multimedia=solo_multimedia,
            _temp_subdir=carpeta_temp / "_sub_hook",
            _is_hook_teaser=True,
        )

        mm_main = dict(mm_raw)
        mm_main["hook_clip"] = {"enabled": False}
        mm_main["intro"] = None
        mm_main["outro"] = None
        mm_main["_fade_in_white"] = 0.14 if use_flash else 0.0
        mm_main["sfx"] = [
            s for s in (mm_raw.get("sfx") or [])
            if str(s.get("auto_tag") or "") not in ("viro_hook", "viro_hook_cut")
        ]
        main_mp4 = carpeta_temp / "main_body.mp4"
        crear_clip_vertical(
            video_entrada=video_entrada,
            salida_final=main_mp4,
            inicio=f"{inicio_seg:.3f}",
            fin=f"{fin_seg:.3f}",
            pista_audio=pista_audio,
            idioma=idioma,
            modo=modo,
            cam_crop=cam_crop,
            game_crop=game_crop,
            estilo=estilo,
            incluir_subtitulos=incluir_subtitulos,
            override_estilo=override_estilo,
            sub_margin_v=sub_margin_v,
            sub_margin_lr=sub_margin_lr,
            sub_margin_l=sub_margin_l,
            sub_margin_r=sub_margin_r,
            cam_pos=cam_pos,
            split_ratio=split_ratio,
            blur_sigma=blur_sigma,
            blur_zoom=blur_zoom,
            blur_dim=blur_dim,
            transcripcion_segmentos=transcripcion_segmentos,
            multimedia=mm_main,
            solo_multimedia=solo_multimedia,
            _temp_subdir=carpeta_temp / "_sub_main",
            _is_hook_teaser=True,
        )

        intro_cfg = mm_raw.get("intro") if isinstance(mm_raw.get("intro"), dict) else None
        outro_cfg = mm_raw.get("outro") if isinstance(mm_raw.get("outro"), dict) else None
        intro_path = Path(str(intro_cfg.get("path") or "")) if intro_cfg else None
        outro_path = Path(str(outro_cfg.get("path") or "")) if outro_cfg else None
        lista_concat: list[Path] = []
        if intro_path and intro_path.is_file():
            lista_concat.append(intro_path)
        lista_concat.append(hook_mp4)
        lista_concat.append(main_mp4)
        if outro_path and outro_path.is_file():
            lista_concat.append(outro_path)
        _, main_fps = _probe_duration_fps(main_mp4)
        print(f"Uniendo Cold-Open Hook Teaser ({hook_dur:.2f}s) + clip principal...")
        _concatenar_intro_outro(lista_concat, salida_final, target_fps=main_fps)
        print(f"Listo. Clip 1080x1920 generado en: {salida_final}")
        return

    wav_audio = carpeta_temp / "voz_clip.wav"
    ass_file = carpeta_temp / "subtitulos.ass"
    titulos_ass_file = carpeta_temp / "titulos.ass"

    margin_l_eff = sub_margin_l if sub_margin_l is not None else sub_margin_lr
    margin_r_eff = sub_margin_r if sub_margin_r is not None else sub_margin_lr

    ass_escapado: str | None = None
    if incluir_subtitulos:
        if transcripcion_segmentos is not None:
            print("Generando subtítulos (.ass) desde transcripción editada...")
            generar_ass_desde_segmentos(
                segmentos=transcripcion_segmentos,
                ass_path=ass_file,
                inicio_clip_seg=inicio_seg,
                fin_clip_seg=fin_seg,
                estilo=estilo,
                override_estilo=override_estilo,
                margin_v_override=sub_margin_v,
                margin_l_override=margin_l_eff,
                margin_r_override=margin_r_eff,
            )
        else:
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-ss", f"{inicio_seg:.3f}",
                    "-t", f"{duracion_seg:.3f}",
                    "-i", str(video_entrada),
                    "-vn",
                    "-map", f"0:a:{pista_audio}?",
                    "-ac", "1",
                    "-ar", "16000",
                    str(wav_audio),
                ],
                check=True,
            )
            print("Generando subtítulos dinámicos (.ass) con faster-whisper...")
            generar_ass_dinamico(
                wav_audio,
                ass_file,
                idioma=idioma,
                estilo=estilo,
                override_estilo=override_estilo,
                margin_v_override=sub_margin_v,
                margin_lr_override=margin_l_eff,
            )
        ass_escapado = escapar_ruta_ffmpeg(ass_file)
    else:
        print("Subtítulos omitidos para este render.")

    mm = multimedia or {}
    titulos_list = [t for t in (mm.get("titles") or []) if isinstance(t, dict) and str(t.get("text") or "").strip()]

    # Preparar entradas adicionales (imágenes, máscara cámara, música, efectos de sonido)
    cmd_inputs: list[str] = [
        "-ss", f"{inicio_seg:.3f}",
        "-i", str(video_entrada),
    ]
    next_input_idx = 1

    # Texto detrás de cámara en modo split
    use_text_behind = bool(mm.get("text_behind")) and modo == "split"
    cam_behind_ass_escapado: str | None = None
    cam_matte_inp_idx: int | None = None

    ratio_eff = max(0.20, min(0.50, float(split_ratio)))
    cam_h_eff = max(200, _par(1920 * ratio_eff))
    game_h_eff = max(200, 1920 - cam_h_eff)
    cam_offset_px = 0.0 if cam_pos != "bottom" else float(game_h_eff)

    def _in_cam_zone(y_pct_val: Any) -> bool:
        yp = float(y_pct_val if y_pct_val is not None else 25.0)
        if cam_pos != "bottom":
            return yp <= (ratio_eff * 100.0 + 4.0)
        return yp >= ((1.0 - ratio_eff) * 100.0 - 4.0)

    hooks_all = [h for h in (mm.get("hooks_mixtos") or []) if isinstance(h, dict)]
    if use_text_behind:
        cam_titles = [t for t in titulos_list if _in_cam_zone(t.get("y_pct", 14.0))]
        fg_titles = [t for t in titulos_list if not _in_cam_zone(t.get("y_pct", 14.0))]
        cam_hooks = [h for h in hooks_all if _in_cam_zone(h.get("y_pct", 31.0))]
        fg_hooks = [h for h in hooks_all if not _in_cam_zone(h.get("y_pct", 31.0))]
        if cam_titles or cam_hooks:
            cam_matte_file = carpeta_temp / "cam_matte.mp4"
            matte_ok = render_webcam_alpha_matte(
                video_entrada, cam_crop, inicio_seg, duracion_seg, 1080, cam_h_eff, cam_matte_file
            )
            if matte_ok and cam_matte_file.is_file():
                cb_styles, cb_events = _eventos_ass_titulos(
                    cam_titles, duracion_seg, play_w=1080, play_h=cam_h_eff, ref_h=1920, y_offset_px=cam_offset_px
                )
                vh_styles, vh_events = build_viro_ass_events(
                    {"hooks_mixtos": cam_hooks}, duracion_seg, play_w=1080, play_h=cam_h_eff, ref_h=1920, y_offset_px=cam_offset_px
                )
                cam_behind_ass_file = carpeta_temp / "cam_behind.ass"
                _escribir_ass_documento(
                    cb_styles + vh_styles, cb_events + vh_events, cam_behind_ass_file, play_w=1080, play_h=cam_h_eff
                )
                cam_behind_ass_escapado = escapar_ruta_ffmpeg(cam_behind_ass_file)
                cmd_inputs.extend(["-i", str(cam_matte_file)])
                cam_matte_inp_idx = next_input_idx
                next_input_idx += 1
            else:
                fg_titles = titulos_list
                fg_hooks = hooks_all
        else:
            fg_titles = titulos_list
            fg_hooks = hooks_all
    else:
        fg_titles = titulos_list
        fg_hooks = hooks_all

    titulos_ass_escapado: str | None = None
    if fg_titles:
        _construir_ass_titulos(fg_titles, duracion_seg, titulos_ass_file)
        titulos_ass_escapado = escapar_ruta_ffmpeg(titulos_ass_file)

    viro_ass_escapado: str | None = None
    mm_fg = dict(mm)
    mm_fg["hooks_mixtos"] = fg_hooks
    viro_styles, viro_events = build_viro_ass_events(mm_fg, duracion_seg, play_w=1080, play_h=1920)
    if viro_events:
        viro_ass_file = carpeta_temp / "viro_layers.ass"
        _escribir_ass_documento(viro_styles, viro_events, viro_ass_file, play_w=1080, play_h=1920)
        viro_ass_escapado = escapar_ruta_ffmpeg(viro_ass_file)

    image_overlays: list[tuple[int, dict[str, Any]]] = []
    for img in (mm.get("images") or []):
        if not isinstance(img, dict):
            continue
        p = Path(str(img.get("path") or ""))
        if not p.exists():
            continue
        if p.suffix.lower() == ".gif":
            cmd_inputs.extend(["-ignore_loop", "0", "-t", f"{duracion_seg:.3f}", "-i", str(p)])
        else:
            cmd_inputs.extend(["-loop", "1", "-t", f"{duracion_seg:.3f}", "-i", str(p)])
        image_overlays.append((next_input_idx, img))
        next_input_idx += 1

    audio_filter_parts: list[str] = []
    audio_mix_labels: list[str] = []
    has_orig_audio = _tiene_pista_audio(video_entrada, pista_audio)
    orig_vol = max(0.0, min(2.0, float(mm.get("orig_volume", 1.0))))

    music_cfg = mm.get("music") if isinstance(mm.get("music"), dict) else None
    sfx_list = [s for s in (mm.get("sfx") or []) if isinstance(s, dict) and Path(str(s.get("path") or "")).exists()]

    usa_audio_mix = bool((music_cfg and Path(str(music_cfg.get("path") or "")).exists()) or sfx_list or orig_vol != 1.0)

    if usa_audio_mix:
        if has_orig_audio:
            audio_filter_parts.append(
                f"[0:a:{pista_audio}]aformat=sample_rates=44100:channel_layouts=stereo,volume={orig_vol:.2f}[a_orig]"
            )
            audio_mix_labels.append("[a_orig]")

        if music_cfg and Path(str(music_cfg.get("path") or "")).exists():
            m_path = Path(str(music_cfg["path"]))
            m_vol = max(0.0, min(2.0, float(music_cfg.get("volume", 0.10))))
            m_off = max(0.0, float(music_cfg.get("offset", 0.0)))
            cmd_inputs.extend(["-stream_loop", "-1", "-t", f"{duracion_seg + m_off:.3f}", "-i", str(m_path)])
            fade_out = f",afade=t=out:st={max(0.0, duracion_seg - 0.8):.2f}:d=0.8" if duracion_seg > 1.5 else ""
            audio_filter_parts.append(
                f"[{next_input_idx}:a]atrim=start={m_off:.2f}:duration={duracion_seg:.3f},asetpts=PTS-STARTPTS,"
                f"aformat=sample_rates=44100:channel_layouts=stereo,volume={m_vol:.2f},afade=t=in:st=0:d=0.5{fade_out}[a_mus]"
            )
            audio_mix_labels.append("[a_mus]")
            next_input_idx += 1

        for idx_s, sfx in enumerate(sfx_list):
            s_path = Path(str(sfx["path"]))
            s_vol = max(0.0, min(2.5, float(sfx.get("volume", 0.9))))
            d_ms = max(0, int(round(float(sfx.get("start", 0.0)) * 1000)))
            cmd_inputs.extend(["-i", str(s_path)])
            lbl = f"a_sfx{idx_s}"
            audio_filter_parts.append(
                f"[{next_input_idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
                f"adelay={d_ms}|{d_ms},volume={s_vol:.2f}[{lbl}]"
            )
            audio_mix_labels.append(f"[{lbl}]")
            next_input_idx += 1

    filtro_video = construir_filtro_video(
        modo=modo,
        cam_crop=cam_crop,
        game_crop=game_crop,
        ass_escapado=ass_escapado,
        titulos_ass_escapado=titulos_ass_escapado,
        viro_ass_escapado=viro_ass_escapado,
        cam_behind_ass_escapado=cam_behind_ass_escapado,
        cam_matte_inp_idx=cam_matte_inp_idx,
        cam_pos=cam_pos,
        split_ratio=split_ratio,
        blur_sigma=blur_sigma,
        blur_zoom=blur_zoom,
        blur_dim=blur_dim,
        solo_multimedia=solo_multimedia,
        image_overlays=image_overlays,
        zooms=mm.get("zooms"),
        fade_in_white=float(mm.get("_fade_in_white", 0.0)),
        fade_out_white_at=mm.get("_fade_out_white_at"),
    )

    res_dims = {"720p": (720, 1280), "1080p": (1080, 1920), "1440p": (1440, 2560), "2160p": (2160, 3840)}
    tw, th = res_dims.get(str(out_resolution or "1080p").lower(), (1080, 1920))
    wm_clean = str(watermark_text or "").replace("'", "").replace(":", "").strip()
    if (tw, th) != (1080, 1920) or wm_clean:
        post_steps: list[str] = []
        if (tw, th) != (1080, 1920):
            post_steps.append(f"scale={tw}:{th}:flags=lanczos")
        if wm_clean:
            fs_wm = max(20, int(round(28 * (tw / 1080.0))))
            post_steps.append(
                f"drawtext=font='Arial':text='{wm_clean}':fontcolor=white@0.65:fontsize={fs_wm}:"
                f"box=1:boxcolor=black@0.42:boxborderw=8:x=w-tw-28:y=36"
            )
        base_v = filtro_video.rsplit("[outv]", 1)[0]
        filtro_video = f"{base_v}[outv_pre];[outv_pre]{','.join(post_steps)}[outv]"

    filtro_complejo = filtro_video
    audio_map_args = ["-map", f"0:a:{pista_audio}?"]
    if usa_audio_mix and audio_mix_labels:
        if len(audio_mix_labels) == 1:
            lbl_only = audio_mix_labels[0]
            audio_filter_parts.append(f"{lbl_only}atrim=duration={duracion_seg:.3f}[outa]")
        else:
            audio_filter_parts.append(
                f"{''.join(audio_mix_labels)}amix=inputs={len(audio_mix_labels)}:duration=longest:"
                f"dropout_transition=0:normalize=0,atrim=duration={duracion_seg:.3f}[outa]"
            )
        filtro_complejo = filtro_video + ";" + ";".join(audio_filter_parts)
        audio_map_args = ["-map", "[outa]"]

    intro_cfg = mm.get("intro") if isinstance(mm.get("intro"), dict) else None
    outro_cfg = mm.get("outro") if isinstance(mm.get("outro"), dict) else None
    intro_path = Path(str(intro_cfg.get("path") or "")) if intro_cfg else None
    outro_path = Path(str(outro_cfg.get("path") or "")) if outro_cfg else None
    has_intro = bool(intro_path and intro_path.is_file())
    has_outro = bool(outro_path and outro_path.is_file())

    destino_principal = (carpeta_temp / "clip_principal.mp4") if (has_intro or has_outro) else salida_final

    fps_args = ["-r", str(int(out_fps))] if out_fps and int(out_fps) in (24, 30, 50, 60) else []
    cmd_final = [
        "ffmpeg", "-y",
        *cmd_inputs,
        "-t", f"{duracion_seg:.3f}",
        "-filter_complex", filtro_complejo,
        "-map", "[outv]",
        *audio_map_args,
        *fps_args,
        "-c:v", "h264_nvenc",
        "-preset", "p5",
        "-cq", "20",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        str(destino_principal),
    ]
    _run_ffmpeg_encode(cmd_final)

    if has_intro or has_outro:
        _, main_fps = _probe_duration_fps(destino_principal)
        lista_concat: list[Path] = []
        if has_intro and intro_path:
            lista_concat.append(intro_path)
        lista_concat.append(destino_principal)
        if has_outro and outro_path:
            lista_concat.append(outro_path)
        print(f"Uniendo {len(lista_concat)} segmentos (intro/clip/salida)...")
        _concatenar_intro_outro(lista_concat, salida_final, target_fps=main_fps)

    print(f"Listo. Clip 1080x1920 generado en: {salida_final}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Genera un clip vertical 1080x1920 con subtítulos .ass dinámicos.")
    parser.add_argument("--video", required=True, help="Ruta al archivo de video de entrada (.mp4/.avi/.mkv)")
    parser.add_argument("--inicio", required=True, help="Tiempo de inicio, ej. 00:05:00")
    parser.add_argument("--fin", required=True, help="Tiempo de fin, ej. 00:05:45")
    parser.add_argument("--salida", default="clip_vertical.mp4", help="Ruta del archivo de salida")
    parser.add_argument("--pista", type=int, default=0, help="Índice de pista de audio")
    parser.add_argument("--idioma", default="es", help="Idioma para transcribir")
    parser.add_argument("--modo", choices=["gameplay", "split", "gameplay_blur"], default="gameplay", help="Encuadre vertical")
    parser.add_argument("--cam-crop", default="600:410:12:632", help="Recorte de cámara (w:h:x:y)")
    parser.add_argument("--game-crop", default="1920:1080:0:0", help="Recorte de juego (w:h:x:y)")
    parser.add_argument("--cam-pos", choices=["top", "bottom"], default="top", help="Posición de cámara en modo split")
    parser.add_argument("--split-ratio", type=float, default=0.333, help="Proporción de cámara en split (ej. 0.333 = 1/3)")
    parser.add_argument("--blur-sigma", type=int, default=24, help="Intensidad de desenfoque para gameplay_blur")
    parser.add_argument("--blur-zoom", type=float, default=1.0, help="Zoom del gameplay central en gameplay_blur")
    parser.add_argument("--blur-dim", type=float, default=-0.18, help="Oscurecimiento del fondo difuminado (-0.5 a 0)")
    parser.add_argument("--estilo", choices=list(ESTILOS_BASE.keys()), default="dinamico", help="Estilo de subtítulos")
    parser.add_argument("--sin-subtitulos", action="store_true", help="Genera el clip sin subtítulos")
    parser.add_argument("--estilo-json", default="", help="JSON con propiedades personalizadas del estilo")
    parser.add_argument("--transcripcion-json", default="", help="Ruta a JSON con segmentos editados de transcripción")
    parser.add_argument("--multimedia-json", default="", help="Ruta a JSON con imágenes, títulos, música y SFX")
    parser.add_argument("--solo-multimedia", action="store_true", help="Aplica overlays/audio sobre un clip ya recortado")
    parser.add_argument("--out-resolution", default="1080p", help="Resolución de salida: 720p, 1080p, 1440p, 2160p")
    parser.add_argument("--out-fps", type=int, default=0, help="FPS de salida (30 o 60; 0=original)")
    parser.add_argument("--watermark", default="", help="Texto opcional de marca de agua (ej. ClipsBot Free)")
    parser.add_argument("--sub-margin-v", type=int, default=None, help="Margen vertical de subtítulos en 1920px")
    parser.add_argument("--sub-margin-lr", type=int, default=None, help="Margen lateral uniforme de subtítulos")
    parser.add_argument("--sub-margin-l", type=int, default=None, help="Margen izquierdo en 1080px")
    parser.add_argument("--sub-margin-r", type=int, default=None, help="Margen derecho en 1080px")
    args = parser.parse_args()

    ov_estilo = None
    if args.estilo_json:
        try:
            parsed = json.loads(args.estilo_json)
            if isinstance(parsed, dict):
                ov_estilo = parsed
        except Exception:
            ov_estilo = None

    trans_segs = None
    if args.transcripcion_json:
        try:
            t_path = Path(args.transcripcion_json)
            if t_path.exists():
                loaded = json.loads(t_path.read_text(encoding="utf-8"))
                if isinstance(loaded, list):
                    trans_segs = loaded
        except Exception:
            trans_segs = None

    mm_data = None
    if args.multimedia_json:
        try:
            m_path = Path(args.multimedia_json)
            if m_path.exists():
                loaded_m = json.loads(m_path.read_text(encoding="utf-8"))
                if isinstance(loaded_m, dict):
                    mm_data = loaded_m
        except Exception:
            mm_data = None

    crear_clip_vertical(
        video_entrada=Path(args.video),
        salida_final=Path(args.salida),
        inicio=args.inicio,
        fin=args.fin,
        pista_audio=args.pista,
        idioma=args.idioma,
        modo=args.modo,
        cam_crop=args.cam_crop,
        game_crop=args.game_crop,
        estilo=args.estilo,
        incluir_subtitulos=not args.sin_subtitulos,
        override_estilo=ov_estilo,
        sub_margin_v=args.sub_margin_v,
        sub_margin_lr=args.sub_margin_lr,
        sub_margin_l=args.sub_margin_l,
        sub_margin_r=args.sub_margin_r,
        cam_pos=args.cam_pos,
        split_ratio=args.split_ratio,
        blur_sigma=args.blur_sigma,
        blur_zoom=args.blur_zoom,
        blur_dim=args.blur_dim,
        transcripcion_segmentos=trans_segs,
        multimedia=mm_data,
        solo_multimedia=bool(args.solo_multimedia),
        out_resolution=args.out_resolution,
        out_fps=args.out_fps if args.out_fps > 0 else None,
        watermark_text=args.watermark,
    )
