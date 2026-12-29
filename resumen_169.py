import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Callable

from detector_viral import GAMING_HYPE_KEYWORDS
from game_profiles import CLIP_TRIGGER_PHRASES
from hacer_clip import (
    ESTILOS_BASE,
    _ass_filter_expr,
    _dividir_en_bloques_voz,
    _escapar_texto_ass,
    _probe_duration_fps,
    _resolver_fuente_ass,
    _run_ffmpeg_encode,
    _tiene_pista_audio,
    escapar_ruta_ffmpeg,
    formato_ass,
    hex_a_ass_bgr,
)


TRANSITION_OPTIONS = {
    "cut": "cut",
    "fade": "fade",
    "fadewhite": "fadewhite",
    "slideleft": "slideleft",
    "slideright": "slideright",
    "wipeleft": "wipeleft",
    "circleopen": "circleopen",
    "dissolve": "dissolve",
}


def _probe_av_durations(video_path: Path) -> tuple[float, float]:
    """Devuelve (video_duration, audio_duration) exactos vía ffprobe para evitar desfases en xfade."""
    v_dur = 0.0
    a_dur = 0.0
    fmt_dur = 0.0
    try:
        proc = subprocess.run(
            ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(video_path)],
            capture_output=True, text=True, errors="ignore", timeout=15,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            info = json.loads(proc.stdout)
            fmt_dur = float((info.get("format") or {}).get("duration") or 0.0)
            for st in (info.get("streams") or []):
                ctype = st.get("codec_type")
                sdur = float(st.get("duration") or 0.0)
                if ctype == "video" and v_dur <= 0.0:
                    v_dur = sdur
                elif ctype == "audio" and a_dur <= 0.0:
                    a_dur = sdur
    except Exception:
        pass
    v_eff = v_dur if v_dur > 0.1 else fmt_dur
    a_eff = a_dur if a_dur > 0.1 else v_eff
    return max(0.2, v_eff), max(0.2, a_eff)


def _es_frase_llamativa(texto: str) -> bool:
    """Filtra frases con gancho, emoción o palabras clave para subtítulos selectivos 16:9."""
    limpio = (texto or "").strip()
    if not limpio:
        return False
    low = limpio.lower()
    if "!" in limpio or "¡" in limpio or "?" in limpio or "¿" in limpio:
        return True
    if re.search(r"(ja){2,}|(ha){2,}", low):
        return True
    if any(ph in low for ph in CLIP_TRIGGER_PHRASES):
        return True
    return any(kw in low for kw in GAMING_HYPE_KEYWORDS)


def _mapear_segmentos_a_escena(
    transcript: list[dict[str, Any]],
    kept_ranges: list[list[float]],
    sub_mode: str = "catchy",
) -> list[dict[str, Any]]:
    """Proyecta marcas de tiempo absolutas de Whisper a la línea temporal continua de la escena."""
    if sub_mode == "off" or not transcript:
        return []

    proyectados: list[dict[str, Any]] = []
    offset_acc = 0.0

    for r_s, r_e in kept_ranges:
        r_len = max(0.0, float(r_e) - float(r_s))
        if r_len <= 0.05:
            continue
        for seg in transcript:
            ss = float(seg.get("start", 0.0))
            ee = float(seg.get("end", 0.0))
            if ee < r_s or ss > r_e:
                continue
            txt = str(seg.get("text") or "").strip()
            if sub_mode == "catchy" and not _es_frase_llamativa(txt):
                continue

            new_words: list[dict[str, Any]] = []
            for w in (seg.get("words") or []):
                ws = float(w.get("start", 0.0))
                we = float(w.get("end", ws + 0.08))
                if we < r_s or ws > r_e:
                    continue
                nws = offset_acc + max(0.0, ws - r_s)
                nwe = offset_acc + min(r_len, max(0.06, we - r_s))
                new_words.append({"start": round(nws, 3), "end": round(max(nws + 0.06, nwe), 3), "word": w.get("word", "")})

            ns = offset_acc + max(0.0, ss - r_s)
            ne = offset_acc + min(r_len, max(0.2, ee - r_s))
            proyectados.append({
                "start": round(ns, 3),
                "end": round(max(ns + 0.2, ne), 3),
                "text": txt,
                "words": new_words,
            })
        offset_acc += r_len

    return proyectados


def _generar_ass_escena_169(
    segmentos_rel: list[dict[str, Any]],
    titulos: list[dict[str, Any]],
    hooks: list[dict[str, Any]],
    dur_escena: float,
    ass_path: Path,
    estilo: str = "dinamico",
    override_estilo: dict[str, Any] | None = None,
) -> bool:
    """Genera un único ASS 1920x1080 con subtítulos llamativos, títulos y checklists animados."""
    fuente, tam_norm, tam_enf, col_norm, col_enf, borde, sombra, _ = ESTILOS_BASE.get(
        estilo, ESTILOS_BASE["dinamico"]
    )
    ov = override_estilo or {}
    if ov.get("fuente"):
        fuente = str(ov["fuente"]).strip()
    fuente = _resolver_fuente_ass(fuente)
    if ov.get("tamano") is not None:
        tam_norm = max(24, min(110, int(ov["tamano"])))
        tam_enf = int(round(tam_norm * 1.15))
    else:
        tam_norm = max(36, int(round(tam_norm * 0.86)))
        tam_enf = int(round(tam_norm * 1.15))
    if ov.get("color"):
        col_norm = hex_a_ass_bgr(str(ov["color"]), col_norm)
    if ov.get("color_activo"):
        col_enf = hex_a_ass_bgr(str(ov["color_activo"]), col_enf)
    if ov.get("contorno") is not None:
        borde = max(0, min(15, int(ov["contorno"])))
    if ov.get("sombra") is not None:
        sombra = max(0, min(15, int(ov["sombra"])))

    mayusculas = bool(ov.get("mayusculas", estilo in ("hormozi", "impacto")))
    max_pal = max(2, min(10, int(ov.get("max_palabras_linea", 6))))
    margin_v = max(30, min(500, int(ov.get("margin_v_169", 72))))
    border_style = 3 if estilo == "caja" else 1
    back_col = hex_a_ass_bgr(str(ov.get("fondo_color", "#051424")), "&H55051424", alpha_hex="44")
    outline_col = back_col if border_style == 3 else "&H00000000"

    styles: list[str] = [
        f"Style: Normal,{fuente},{tam_norm},{col_norm},{col_enf},{outline_col},{back_col},-1,0,0,0,100,100,0,0,{border_style},{borde},{sombra},2,120,120,{margin_v},1",
        f"Style: Enfasis,{fuente},{tam_enf},{col_enf},{col_norm},{outline_col},{back_col},-1,0,0,0,105,105,1,0,{border_style},{borde + 1},{sombra + 1},2,110,110,{margin_v + 8},1",
        "Style: ChecklistHead,Arial Black,40,&H00A3DE4E,&H00FFFFFF,&H22051424,&H40051424,-1,0,0,0,100,100,0,0,3,12,0,7,40,40,40,1",
        "Style: ChecklistItem,Arial Black,34,&H00FFFFFF,&H00A3DE4E,&H330D1C2D,&H450D1C2D,-1,0,0,0,100,100,0,0,3,10,0,7,40,40,40,1",
    ]
    events: list[str] = []

    # 1. Subtítulos
    bloques = _dividir_en_bloques_voz(
        segmentos=segmentos_rel,
        inicio_clip_seg=0.0,
        fin_clip_seg=dur_escena,
        umbral_silencio_seg=0.45,
        max_palabras=max_pal,
        mayusculas=mayusculas,
    )
    col_enf_tag = col_enf if col_enf.startswith("&H") else "&H0000E5FF"
    col_norm_tag = col_norm if col_norm.startswith("&H") else "&H00FFFFFF"

    for s_t, e_t, texto, palabras_blk, _spk in bloques:
        if estilo == "hormozi" and palabras_blk:
            for idx, (w_s, w_e, _) in enumerate(palabras_blk):
                fin_p = palabras_blk[idx + 1][0] if idx + 1 < len(palabras_blk) else max(w_e, e_t)
                fin_p = max(w_s + 0.06, fin_p)
                partes = [
                    f"{{\\c{col_enf_tag}\\fscx110\\fscy110}}{tok}{{\\c{col_norm_tag}\\fscx100\\fscy100}}"
                    if j == idx else tok
                    for j, (_, _, tok) in enumerate(palabras_blk)
                ]
                events.append(f"Dialogue: 1,{formato_ass(w_s)},{formato_ass(fin_p)},Normal,,0,0,0,,{' '.join(partes)}")
        else:
            events.append(
                f"Dialogue: 1,{formato_ass(s_t)},{formato_ass(e_t)},Enfasis,,0,0,0,,{{\\fad(55,55)\\fscx108\\fscy108\\t(0,100,\\fscx100\\fscy100)}}{texto}"
            )

    # 2. Títulos en pantalla
    for idx, t in enumerate(titulos):
        txt = str(t.get("text") or "").strip()
        if not txt:
            continue
        f_t = str(t.get("font") or "Arial Black").strip()
        sz = max(24, min(120, int(t.get("size", 52))))
        c_t = hex_a_ass_bgr(str(t.get("color", "#FFFFFF")), "&H00FFFFFF")
        bg_op = max(0, min(100, int(t.get("bg_opacity", 80))))
        a_hex = f"{int(round((100 - bg_op) * 2.55)):02X}"
        bg_c = hex_a_ass_bgr(str(t.get("bg_color", "#051424")), f"&H{a_hex}051424", alpha_hex=a_hex)
        bs = 3 if bg_op > 0 else 1
        st_name = f"Tit169_{idx}"
        styles.append(f"Style: {st_name},{f_t},{sz},{c_t},{c_t},{bg_c if bs == 3 else '&H00000000'},{bg_c},-1,0,0,0,100,100,0,0,{bs},10,2,5,20,20,20,1")
        s_t = max(0.0, float(t.get("start", 0.0)))
        e_t = min(dur_escena, float(t.get("end", dur_escena)))
        if e_t <= s_t:
            e_t = min(dur_escena, s_t + 2.5)
        x_px = int(round((max(5.0, min(95.0, float(t.get("x_pct", 50.0)))) / 100.0) * 1920))
        y_px = int(round((max(5.0, min(95.0, float(t.get("y_pct", 14.0)))) / 100.0) * 1080))
        events.append(
            f"Dialogue: 5,{formato_ass(s_t)},{formato_ass(e_t)},{st_name},,0,0,0,,{{\\pos({x_px},{y_px})\\fad(120,120)}}{_escapar_texto_ass(txt)}"
        )

    # 3. Hooks Checklist animados (listas/checkmarks progresivos para tutoriales/explicaciones)
    for h in hooks:
        if h.get("type") != "checklist":
            continue
        items = [str(it).strip() for it in (h.get("items") or []) if str(it).strip()]
        head_txt = str(h.get("title") or "PASOS CLAVE").strip()
        if not items and not head_txt:
            continue
        s_t = max(0.0, float(h.get("start", 0.5)))
        e_t = min(dur_escena, float(h.get("end", min(dur_escena, s_t + 6.0))))
        if e_t <= s_t + 0.3:
            continue
        x_px = int(round((max(4.0, min(75.0, float(h.get("x_pct", 6.0)))) / 100.0) * 1920))
        y_px = int(round((max(5.0, min(75.0, float(h.get("y_pct", 18.0)))) / 100.0) * 1080))
        delay = max(0.25, float(h.get("step_delay", 0.65)))

        events.append(
            f"Dialogue: 6,{formato_ass(s_t)},{formato_ass(e_t)},ChecklistHead,,0,0,0,,{{\\pos({x_px},{y_px})\\fad(140,140)}}{_escapar_texto_ass(head_txt)}"
        )
        for i, it_txt in enumerate(items[:6]):
            it_start = min(e_t - 0.3, s_t + 0.35 + i * delay)
            it_y = y_px + 62 + i * 54
            line = f"{{\\pos({x_px},{it_y})\\fad(120,120)\\fscx90\\fscy90\\t(0,110,\\fscx100\\fscy100)}}{{\\c&H00A3DE4E&}}[✓]{{\\c&H00FFFFFF&}} {_escapar_texto_ass(it_txt)}"
            events.append(f"Dialogue: 6,{formato_ass(it_start)},{formato_ass(e_t)},ChecklistItem,,0,0,0,,{line}")

    if not events:
        return False

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
{chr(10).join(styles)}

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
{chr(10).join(events)}
"""
    ass_path.write_text(header, encoding="utf-8")
    return True


def _render_escena_169(
    video_entrada: Path,
    scene: dict[str, Any],
    transcript: list[dict[str, Any]],
    sub_mode: str,
    sub_style: str,
    sub_override: dict[str, Any] | None,
    orig_volume: float,
    pista_audio: int,
    target_fps: float,
    work_dir: Path,
    out_mp4: Path,
) -> float:
    """Renderiza una escena 16:9 1080p aplicando recorte de silencios internos, hooks visuales, subtítulos y SFX."""
    work_dir.mkdir(parents=True, exist_ok=True)
    ranges = scene.get("kept_ranges") if scene.get("trim_silences", True) else None
    if not ranges:
        ranges = [[float(scene.get("start", 0.0)), float(scene.get("end", 10.0))]]
    ranges = [[float(r[0]), float(r[1])] for r in ranges if float(r[1]) - float(r[0]) >= 0.35]
    if not ranges:
        ranges = [[float(scene.get("start", 0.0)), float(scene.get("start", 0.0)) + 2.0]]

    dur_escena = sum(r[1] - r[0] for r in ranges)
    has_orig_audio = _tiene_pista_audio(video_entrada, pista_audio)

    cmd_inputs: list[str] = []
    filter_parts: list[str] = []
    seg_pairs: list[str] = []

    # 1. Entradas de sub-rangos de la escena (recorte de silencios internos con trim exacto A/V)
    for k, (r_s, r_e) in enumerate(ranges):
        r_dur = max(0.35, r_e - r_s)
        cmd_inputs.extend(["-ss", f"{r_s:.3f}", "-t", f"{r_dur:.3f}", "-i", str(video_entrada)])
        filter_parts.append(
            f"[{k}:v]scale=1920:1080:force_original_aspect_ratio=decrease,"
            f"pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={target_fps:.3f},"
            f"trim=duration={r_dur:.3f},setpts=PTS-STARTPTS,format=yuv420p[sv{k}]"
        )
        if has_orig_audio:
            filter_parts.append(
                f"[{k}:a:{pista_audio}]aresample=44100:async=1,aformat=sample_rates=44100:channel_layouts=stereo,"
                f"apad,atrim=duration={r_dur:.3f},asetpts=PTS-STARTPTS[sa{k}]"
            )
        else:
            filter_parts.append(f"anullsrc=channel_layout=stereo:sample_rate=44100:d={r_dur:.3f}[sa{k}]")
        seg_pairs.append(f"[sv{k}][sa{k}]")

    next_inp = len(ranges)
    if len(ranges) == 1:
        cur_v = "sv0"
        cur_a = "sa0"
    else:
        filter_parts.append(f"{''.join(seg_pairs)}concat=n={len(ranges)}:v=1:a=1[catv][cata]")
        cur_v = "catv"
        cur_a = "cata"

    # 2. Hook visual Zoom-In rápido (punch-in)
    hooks = [h for h in (scene.get("hooks") or []) if isinstance(h, dict)]
    for h_idx, h in enumerate(hooks):
        if h.get("type") != "zoom_in":
            continue
        z = max(1.1, min(2.0, float(h.get("zoom", 1.35))))
        fx = max(0.05, min(0.95, float(h.get("focus_x_pct", 50.0)) / 100.0))
        fy = max(0.05, min(0.95, float(h.get("focus_y_pct", 50.0)) / 100.0))
        zs = max(0.0, float(h.get("start", 0.0)))
        ze = min(dur_escena, float(h.get("end", min(dur_escena, zs + 2.5))))
        if ze <= zs + 0.1:
            continue
        next_v = f"vz{h_idx}"
        filter_parts.append(
            f"[{cur_v}]crop=w='if(between(t,{zs:.2f},{ze:.2f}),iw/{z:.2f},iw)':"
            f"h='if(between(t,{zs:.2f},{ze:.2f}),ih/{z:.2f},ih)':"
            f"x='if(between(t,{zs:.2f},{ze:.2f}),max(0,min(iw-iw/{z:.2f},iw*{fx:.3f}-iw/(2*{z:.2f}))),0)':"
            f"y='if(between(t,{zs:.2f},{ze:.2f}),max(0,min(ih-ih/{z:.2f},ih*{fy:.3f}-ih/(2*{z:.2f}))),0)',"
            f"scale=1920:1080:eval=frame,setsar=1[{next_v}]"
        )
        cur_v = next_v

    # 3. Stickers / Imágenes
    for im_idx, img in enumerate(scene.get("images") or []):
        p = Path(str(img.get("path") or ""))
        if not p.is_file():
            continue
        if p.suffix.lower() == ".gif":
            cmd_inputs.extend(["-ignore_loop", "0", "-t", f"{dur_escena:.3f}", "-i", str(p)])
        else:
            cmd_inputs.extend(["-loop", "1", "-t", f"{dur_escena:.3f}", "-i", str(p)])
        w_px = max(40, min(1920, int(img.get("width", 280))))
        op = max(0.05, min(1.0, float(img.get("opacity", 1.0))))
        xf = max(0.0, min(1.0, float(img.get("x_pct", 50.0)) / 100.0))
        yf = max(0.0, min(1.0, float(img.get("y_pct", 25.0)) / 100.0))
        st_i = max(0.0, float(img.get("start", 0.0)))
        en_i = min(dur_escena, float(img.get("end", dur_escena)))
        alpha_f = f",colorchannelmixer=aa={op:.2f}" if op < 0.99 else ""
        ov_lbl = f"ov169_{im_idx}"
        next_v = f"vim_{im_idx}"
        filter_parts.append(f"[{next_inp}:v]scale={w_px}:-2,format=rgba{alpha_f}[{ov_lbl}]")
        filter_parts.append(
            f"[{cur_v}][{ov_lbl}]overlay=x=(W*{xf:.3f}-w/2):y=(H*{yf:.3f}-h/2):"
            f"shortest=1:enable='between(t\\,{st_i:.2f}\\,{en_i:.2f})'[{next_v}]"
        )
        cur_v = next_v
        next_inp += 1

    # 4. ASS (Subtítulos llamativos + Títulos + Checklists animados)
    segs_rel = _mapear_segmentos_a_escena(transcript, ranges, sub_mode=sub_mode)
    ass_path = work_dir / f"{scene.get('id', 'sc')}.ass"
    titulos = [t for t in (scene.get("titles") or []) if isinstance(t, dict)]
    if _generar_ass_escena_169(segs_rel, titulos, hooks, dur_escena, ass_path, estilo=sub_style, override_estilo=sub_override):
        filter_parts.append(f"[{cur_v}]{_ass_filter_expr(escapar_ruta_ffmpeg(ass_path))}[outv]")
    else:
        filter_parts.append(f"[{cur_v}]copy[outv]")

    # 5. Audio + SFX de la escena (+ sonido opcional de transición al final del corte)
    sfx_list = [s for s in (scene.get("sfx") or []) if isinstance(s, dict) and Path(str(s.get("path") or "")).is_file()]
    tr_sfx = scene.get("transition_sfx") if isinstance(scene.get("transition_sfx"), dict) else None
    if tr_sfx and Path(str(tr_sfx.get("path") or "")).is_file() and scene.get("transition", "cut") != "cut":
        sfx_list.append({
            "path": tr_sfx["path"],
            "start": max(0.0, dur_escena - 0.35),
            "volume": tr_sfx.get("volume", 0.75),
        })
    if sfx_list or orig_volume != 1.0:
        filter_parts.append(f"[{cur_a}]volume={orig_volume:.2f}[a_base]")
        mix_lbls = ["[a_base]"]
        for s_idx, sfx in enumerate(sfx_list):
            cmd_inputs.extend(["-i", str(sfx["path"])])
            d_ms = max(0, int(round(float(sfx.get("start", 0.0)) * 1000)))
            s_vol = max(0.0, min(2.5, float(sfx.get("volume", 0.9))))
            lbl = f"asfx_{s_idx}"
            filter_parts.append(
                f"[{next_inp}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
                f"adelay={d_ms}|{d_ms},volume={s_vol:.2f}[{lbl}]"
            )
            mix_lbls.append(f"[{lbl}]")
            next_inp += 1
        if len(mix_lbls) > 1:
            filter_parts.append(
                f"{''.join(mix_lbls)}amix=inputs={len(mix_lbls)}:duration=longest:"
                f"dropout_transition=0:normalize=0,atrim=duration={dur_escena:.3f}[outa]"
            )
        else:
            filter_parts.append(f"[a_base]atrim=duration={dur_escena:.3f}[outa]")
    else:
        filter_parts.append(f"[{cur_a}]atrim=duration={dur_escena:.3f}[outa]")

    cmd = [
        "ffmpeg", "-y",
        *cmd_inputs,
        "-filter_complex", ";".join(filter_parts),
        "-map", "[outv]",
        "-map", "[outa]",
        "-c:v", "h264_nvenc",
        "-pix_fmt", "yuv420p",
        "-preset", "p5",
        "-cq", "17",
        "-c:a", "aac",
        "-b:a", "192k",
        str(out_mp4),
    ]
    _run_ffmpeg_encode(cmd)
    v_real, a_real = _probe_av_durations(out_mp4)
    return min(v_real, a_real)


def _unir_lote_con_transiciones(
    clips_info: list[tuple[Path, float, str, float]],
    out_mp4: Path,
    target_fps: float = 30.0,
) -> float:
    """Une hasta 4 escenas normalizando timebase/FPS/audio y aplicando xfade + acrossfade exactos."""
    if len(clips_info) == 1:
        shutil.copy2(clips_info[0][0], out_mp4)
        v_d, a_d = _probe_av_durations(out_mp4)
        return min(v_d, a_d)

    # Re-verificar duración real exacta (video vs audio) de cada entrada para cero drift
    norm_clips: list[tuple[Path, float, str, float]] = []
    for p, est_d, tr, td in clips_info:
        v_d, a_d = _probe_av_durations(p)
        sync_d = min(v_d, a_d) if v_d > 0.2 else est_d
        norm_clips.append((p, max(0.35, sync_d), tr, td))

    cmd_inputs: list[str] = []
    filter_parts: list[str] = []
    for idx, (p, sync_d, _, _) in enumerate(norm_clips):
        cmd_inputs.extend(["-i", str(p)])
        filter_parts.append(
            f"[{idx}:v]trim=duration={sync_d:.4f},settb=AVTB,fps={target_fps:.3f},format=yuv420p,setpts=PTS-STARTPTS[iv{idx}]"
        )
        filter_parts.append(
            f"[{idx}:a]atrim=duration={sync_d:.4f},aresample=44100:async=1,"
            f"aformat=sample_rates=44100:channel_layouts=stereo,asetpts=PTS-STARTPTS[ia{idx}]"
        )

    # Si todas las transiciones son cut, usar concat directo
    if all((t == "cut" or td <= 0.05) for _, _, t, td in norm_clips[:-1]):
        pairs = "".join(f"[iv{i}][ia{i}]" for i in range(len(norm_clips)))
        filter_parts.append(f"{pairs}concat=n={len(norm_clips)}:v=1:a=1[outv][outa]")
        total_dur = sum(d for _, d, _, _ in norm_clips)
    else:
        cur_v = "iv0"
        cur_a = "ia0"
        acc_dur = norm_clips[0][1]

        for i in range(len(norm_clips) - 1):
            _, _, trans, td = norm_clips[i]
            _, next_dur, _, _ = norm_clips[i + 1]
            tr_name = TRANSITION_OPTIONS.get(trans, "fade")
            if tr_name == "cut" or td <= 0.05 or acc_dur <= td + 0.35 or next_dur <= td + 0.35:
                nv = f"cv{i}"
                na = f"ca{i}"
                filter_parts.append(
                    f"[{cur_v}][{cur_a}][iv{i + 1}][ia{i + 1}]concat=n=2:v=1:a=1[{nv}_pre][{na}_pre];"
                    f"[{nv}_pre]setpts=PTS-STARTPTS[{nv}];[{na}_pre]asetpts=PTS-STARTPTS[{na}]"
                )
                cur_v, cur_a = nv, na
                acc_dur += next_dur
            else:
                td_eff = round(min(td, 1.0, acc_dur * 0.35, next_dur * 0.35), 3)
                offset = round(max(0.05, acc_dur - td_eff), 3)
                nv = f"xv{i}"
                na = f"xa{i}"
                filter_parts.append(
                    f"[{cur_v}][iv{i + 1}]xfade=transition={tr_name}:duration={td_eff:.3f}:offset={offset:.3f},setpts=PTS-STARTPTS[{nv}]"
                )
                filter_parts.append(
                    f"[{cur_a}][ia{i + 1}]acrossfade=d={td_eff:.3f}:c1=tri:c2=tri,asetpts=PTS-STARTPTS[{na}]"
                )
                cur_v, cur_a = nv, na
                acc_dur = offset + next_dur

        filter_parts.append(f"[{cur_v}]trim=duration={acc_dur:.4f},setpts=PTS-STARTPTS[outv]")
        filter_parts.append(f"[{cur_a}]atrim=duration={acc_dur:.4f},asetpts=PTS-STARTPTS[outa]")
        total_dur = acc_dur

    cmd = [
        "ffmpeg", "-y",
        *cmd_inputs,
        "-filter_complex", ";".join(filter_parts),
        "-map", "[outv]",
        "-map", "[outa]",
        "-c:v", "h264_nvenc",
        "-pix_fmt", "yuv420p",
        "-preset", "p5",
        "-cq", "17",
        "-c:a", "aac",
        "-b:a", "192k",
        str(out_mp4),
    ]
    _run_ffmpeg_encode(cmd)
    v_real, a_real = _probe_av_durations(out_mp4)
    return min(v_real, a_real) or total_dur


def render_resumen_169(
    video_entrada: Path,
    salida_final: Path,
    recap_plan: dict[str, Any],
    transcript: list[dict[str, Any]],
    pista_audio: int = 0,
    out_resolution: str = "1080p",
    out_fps: int | None = None,
    watermark_text: str = "",
    on_progress: Callable[[str, int], None] | None = None,
) -> Path:
    """Renderiza el video resumen horizontal 16:9 (720p/1080p/1440p/4K) completo a partir de recap_plan."""
    def prog(msg: str, pct: int) -> None:
        if on_progress:
            on_progress(msg, pct)

    scenes = [s for s in (recap_plan.get("scenes") or []) if isinstance(s, dict)]
    if not scenes:
        raise ValueError("No hay escenas en el resumen 16:9.")

    work_dir = salida_final.parent / "_temp_resumen169"
    if work_dir.exists():
        shutil.rmtree(work_dir, ignore_errors=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    salida_final.parent.mkdir(parents=True, exist_ok=True)

    _, src_fps = _probe_duration_fps(video_entrada)
    target_fps = float(out_fps) if (out_fps and int(out_fps) in (24, 30, 50, 60)) else (60.0 if src_fps >= 50.0 else 30.0)

    sub_mode = str(recap_plan.get("sub_mode", "catchy"))
    sub_style = str(recap_plan.get("sub_style", "dinamico"))
    sub_override = recap_plan.get("sub_override") if isinstance(recap_plan.get("sub_override"), dict) else {}
    orig_volume = max(0.0, min(2.0, float(recap_plan.get("orig_volume", 1.0))))

    rendered_scenes: list[tuple[Path, float, str, float]] = []
    total_s = len(scenes)
    for idx, sc in enumerate(scenes):
        prog(f"Renderizando escena {idx + 1}/{total_s}: {sc.get('title', '')[:32]}...", 10 + int(60 * idx / total_s))
        sc_mp4 = work_dir / f"scene_{idx:03d}.mp4"
        sc_dur = _render_escena_169(
            video_entrada=video_entrada,
            scene=sc,
            transcript=transcript,
            sub_mode=sub_mode,
            sub_style=sub_style,
            sub_override=sub_override,
            orig_volume=orig_volume,
            pista_audio=pista_audio,
            target_fps=target_fps,
            work_dir=work_dir,
            out_mp4=sc_mp4,
        )
        tr = str(sc.get("transition") or "cut")
        td = float(sc.get("transition_dur") or 0.45)
        rendered_scenes.append((sc_mp4, sc_dur, tr, td))

    # Unir en lotes de 4 escenas para estabilidad en videos de 8-15 minutos
    prog("Aplicando transiciones entre escenas...", 76)
    batch_files: list[tuple[Path, float, str, float]] = []
    for b_idx in range(0, len(rendered_scenes), 4):
        lote = rendered_scenes[b_idx : b_idx + 4]
        last_tr = lote[-1][2]
        last_td = lote[-1][3]
        b_mp4 = work_dir / f"batch_{b_idx // 4:02d}.mp4"
        b_dur = _unir_lote_con_transiciones(lote, b_mp4, target_fps=target_fps)
        batch_files.append((b_mp4, b_dur, last_tr, last_td))

    # Unión final de lotes (soporta >16 escenas anidando en lotes si hiciera falta)
    while len(batch_files) > 4:
        next_level: list[tuple[Path, float, str, float]] = []
        for idx_l in range(0, len(batch_files), 4):
            sub_l = batch_files[idx_l : idx_l + 4]
            ltr, ltd = sub_l[-1][2], sub_l[-1][3]
            sub_mp4 = work_dir / f"level_{len(next_level):02d}_{idx_l}.mp4"
            sub_d = _unir_lote_con_transiciones(sub_l, sub_mp4, target_fps=target_fps)
            next_level.append((sub_mp4, sub_d, ltr, ltd))
        batch_files = next_level

    merged_mp4 = work_dir / "merged_all.mp4"
    if len(batch_files) == 1:
        merged_mp4 = batch_files[0][0]
        total_dur = batch_files[0][1]
    else:
        total_dur = _unir_lote_con_transiciones(batch_files, merged_mp4, target_fps=target_fps)

    # Mezcla de música de fondo global (si existe)
    music_cfg = recap_plan.get("music") if isinstance(recap_plan.get("music"), dict) else None
    music_path = Path(str(music_cfg.get("path") or "")) if music_cfg else None

    res_map = {"720p": (1280, 720), "1080p": (1920, 1080), "1440p": (2560, 1440), "2160p": (3840, 2160)}
    tw, th = res_map.get(str(out_resolution or "1080p").lower(), (1920, 1080))
    wm_clean = str(watermark_text or "").replace("'", "").replace(":", "").strip()
    v_filters: list[str] = []
    if (tw, th) != (1920, 1080):
        v_filters.append(f"scale={tw}:{th}:flags=lanczos")
    if wm_clean:
        fs_wm = max(20, int(round(28 * (tw / 1920.0))))
        v_filters.append(
            f"drawtext=font='Arial':text='{wm_clean}':fontcolor=white@0.65:fontsize={fs_wm}:"
            f"box=1:boxcolor=black@0.42:boxborderw=8:x=w-tw-28:y=28"
        )

    prog(f"Finalizando audio y empaquetado {out_resolution}...", 90)
    if music_path and music_path.is_file():
        m_vol = max(0.0, min(1.5, float(music_cfg.get("volume", 0.10))))
        fade_out = f",afade=t=out:st={max(0.0, total_dur - 1.5):.2f}:d=1.5" if total_dur > 2.5 else ""
        vf_part = f"[0:v]{','.join(v_filters)}[outv];" if v_filters else ""
        v_map = "[outv]" if v_filters else "0:v"
        v_enc = ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "18"] if v_filters else ["-c:v", "copy"]
        cmd_mus = [
            "ffmpeg", "-y",
            "-i", str(merged_mp4),
            "-stream_loop", "-1", "-t", f"{total_dur:.3f}", "-i", str(music_path),
            "-filter_complex",
            f"{vf_part}"
            f"[1:a]aformat=sample_rates=44100:channel_layouts=stereo,volume={m_vol:.2f},afade=t=in:st=0:d=0.8{fade_out}[mus];"
            f"[0:a][mus]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,atrim=duration={total_dur:.3f}[outa]",
            "-map", v_map,
            "-map", "[outa]",
            *v_enc,
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",
            str(salida_final),
        ]
        if v_filters:
            _run_ffmpeg_encode(cmd_mus)
        else:
            subprocess.run(cmd_mus, check=True)
    else:
        if v_filters:
            cmd_fast = [
                "ffmpeg", "-y",
                "-i", str(merged_mp4),
                "-vf", ",".join(v_filters),
                "-c:v", "h264_nvenc", "-preset", "p5", "-cq", "18",
                "-c:a", "copy",
                "-movflags", "+faststart",
                str(salida_final),
            ]
            _run_ffmpeg_encode(cmd_fast)
        else:
            cmd_fast = [
                "ffmpeg", "-y",
                "-i", str(merged_mp4),
                "-c", "copy",
                "-movflags", "+faststart",
                str(salida_final),
            ]
            subprocess.run(cmd_fast, check=True)

    prog("Resumen 16:9 completado.", 100)
    return salida_final
