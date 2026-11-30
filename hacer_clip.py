import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path
from faster_whisper import WhisperModel


ESTILOS_BASE = {
    # (Fontname, TamNormal, TamEnfasis, PrimaryColour, SecondaryColour, Outline, Shadow, MarginV)
    "dinamico": ("Arial Black", 64, 76, "&H0000FFFF", "&H00FFFFFF", 4, 2, 260),
    "limpio": ("Arial", 58, 68, "&H00FFFFFF", "&H00E2E8F0", 3, 2, 250),
    "impacto": ("Impact", 72, 84, "&H00F6AD55", "&H00FFFFFF", 5, 3, 270),
    "sunset": ("Arial Black", 66, 78, "&H003882FF", "&H007CE4FF", 4, 2, 260),
    "typer": ("Consolas", 58, 68, "&H0072F5A6", "&H00FFFFFF", 3, 2, 260),
    "crafty": ("Comic Sans MS", 62, 72, "&H0060A5FA", "&H00FDE047", 5, 3, 260),
    "minecraft": ("Minecraftia", 58, 70, "&H0055FFFF", "&H00FFFFFF", 5, 3, 265),
}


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


def hex_a_ass_bgr(hex_color: str, fallback: str = "&H0000FFFF") -> str:
    limpio = (hex_color or "").strip().lstrip("#")
    if len(limpio) == 6 and re.fullmatch(r"[0-9a-fA-F]{6}", limpio):
        rr = limpio[0:2]
        gg = limpio[2:4]
        bb = limpio[4:6]
        return f"&H00{bb}{gg}{rr}".upper()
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
    return len(limpio) <= 28


def _escapar_texto_ass(texto: str) -> str:
    return texto.replace("{", "\\{").replace("}", "\\}").strip()


def generar_ass_dinamico(
    audio_path: Path,
    ass_path: Path,
    idioma: str = "es",
    estilo: str = "dinamico",
    umbral_silencio_seg: float = 0.55,
    override_estilo: dict | None = None,
    margin_v_override: int | None = None,
    margin_lr_override: int | None = None,
) -> None:
    vad_params = {
        "min_silence_duration_ms": int(umbral_silencio_seg * 1000),
        "speech_pad_ms": 120,
    }

    try:
        model = WhisperModel("small", device="cuda", compute_type="float16")
        segments_gen, _ = model.transcribe(
            str(audio_path),
            language=idioma,
            vad_filter=True,
            vad_parameters=vad_params,
            word_timestamps=True,
        )
        segments = list(segments_gen)
    except Exception as e:
        print(f"Aviso: no se pudo transcribir en CUDA ({e}), usando CPU/int8...")
        model = WhisperModel("small", device="cpu", compute_type="int8")
        segments_gen, _ = model.transcribe(
            str(audio_path),
            language=idioma,
            vad_filter=True,
            vad_parameters=vad_params,
            word_timestamps=True,
        )
        segments = list(segments_gen)

    fuente, tam_norm, tam_enf, col_norm, col_enf, borde, sombra, margin_v = ESTILOS_BASE.get(
        estilo, ESTILOS_BASE["dinamico"]
    )
    ov = override_estilo or {}

    if ov.get("fuente"):
        fuente = str(ov["fuente"]).strip()
    if ov.get("tamano") is not None:
        tam_norm = max(24, min(140, int(ov["tamano"])))
        tam_enf = int(round(tam_norm * 1.18))
    if ov.get("color"):
        col_norm = hex_a_ass_bgr(str(ov["color"]), col_norm)
        col_enf = col_norm
    if ov.get("contorno") is not None:
        borde = max(0, min(15, int(ov["contorno"])))
    if ov.get("sombra") is not None:
        sombra = max(0, min(15, int(ov["sombra"])))

    final_margin_v = margin_v_override if margin_v_override is not None else margin_v
    final_margin_v = max(40, min(1400, int(final_margin_v)))
    margin_lr = margin_lr_override if margin_lr_override is not None else 60
    margin_lr = max(20, min(420, int(margin_lr)))
    margin_enf_lr = max(20, margin_lr - 10)

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Normal,{fuente},{tam_norm},{col_norm},&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{borde},{sombra},2,{margin_lr},{margin_lr},{final_margin_v},1
Style: Enfasis,{fuente},{tam_enf},{col_enf},&H000000FF,&H00000000,&H99000000,-1,0,0,0,105,105,1,0,1,{borde + 1},{sombra + 1},2,{margin_enf_lr},{margin_enf_lr},{final_margin_v + 15},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    bloques: list[tuple[float, float, str, list[tuple[float, float, str]]]] = []

    for seg in segments:
        words = getattr(seg, "words", None) or []
        palabras_validas = [w for w in words if (w.word or "").strip()]

        if palabras_validas:
            actual_inicio: float | None = None
            actual_fin: float | None = None
            actual_palabras: list[tuple[float, float, str]] = []

            for w in palabras_validas:
                w_start = max(0.0, float(w.start))
                w_end = max(w_start + 0.08, float(w.end))
                token = _escapar_texto_ass(w.word)
                if not token:
                    continue

                if actual_inicio is None:
                    actual_inicio = w_start
                    actual_fin = w_end
                    actual_palabras = [(w_start, w_end, token)]
                else:
                    gap = w_start - (actual_fin or w_start)
                    if gap >= umbral_silencio_seg:
                        texto_bloque = " ".join(p[2] for p in actual_palabras).strip()
                        if texto_bloque:
                            bloques.append((
                                actual_inicio,
                                max(actual_fin or w_start, actual_inicio + 0.25),
                                texto_bloque,
                                actual_palabras,
                            ))
                        actual_inicio = w_start
                        actual_fin = w_end
                        actual_palabras = [(w_start, w_end, token)]
                    else:
                        actual_fin = max(actual_fin or w_end, w_end)
                        actual_palabras.append((w_start, w_end, token))

            if actual_palabras and actual_inicio is not None:
                texto_bloque = " ".join(p[2] for p in actual_palabras).strip()
                if texto_bloque:
                    bloques.append((
                        actual_inicio,
                        max(actual_fin or actual_inicio, actual_inicio + 0.25),
                        texto_bloque,
                        actual_palabras,
                    ))
        else:
            texto = _escapar_texto_ass(" ".join(seg.text.split()))
            if texto:
                inicio_seg = max(0.0, float(seg.start))
                fin_seg = max(inicio_seg + 0.25, float(seg.end))
                bloques.append((inicio_seg, fin_seg, texto, []))

    eventos: list[str] = []

    for inicio_t, fin_t, texto, palabras_blk in bloques:
        if estilo == "typer" and palabras_blk:
            for idx, (w_start, w_end, _) in enumerate(palabras_blk):
                fin_paso = (
                    palabras_blk[idx + 1][0]
                    if idx + 1 < len(palabras_blk)
                    else max(w_end, fin_t)
                )
                fin_paso = max(w_start + 0.08, fin_paso)
                parcial = " ".join(p[2] for p in palabras_blk[: idx + 1]).strip()
                eventos.append(
                    f"Dialogue: 0,{formato_ass(w_start)},{formato_ass(fin_paso)},Normal,,0,0,0,,{parcial}"
                )
            continue

        inicio_str = formato_ass(inicio_t)
        fin_str = formato_ass(fin_t)
        if es_linea_importante(texto):
            texto_ass = f"{{\\fad(60,60)\\fscx112\\fscy112\\t(0,110,\\fscx100\\fscy100)}}{texto}"
            eventos.append(f"Dialogue: 1,{inicio_str},{fin_str},Enfasis,,0,0,0,,{texto_ass}")
        else:
            texto_ass = f"{{\\fad(50,50)}}{texto}"
            eventos.append(f"Dialogue: 0,{inicio_str},{fin_str},Normal,,0,0,0,,{texto_ass}")

    ass_path.write_text(header + "\n".join(eventos) + "\n", encoding="utf-8")


def construir_filtro_video(
    modo: str,
    cam_crop: str,
    game_crop: str,
    ass_escapado: str | None = None,
) -> str:
    if modo == "split":
        base_cadena = (
            f"[0:v]crop={cam_crop},scale=1080:540:force_original_aspect_ratio=increase,"
            "crop=1080:540,setsar=1[cam];"
            f"[0:v]crop={game_crop},scale=1080:1380:force_original_aspect_ratio=increase,"
            "crop=1080:1380,setsar=1[game];"
            "[cam][game]vstack=inputs=2,setsar=1[stack]"
        )
        if ass_escapado:
            return f"{base_cadena};[stack]ass='{ass_escapado}'[outv]"
        return f"{base_cadena};[stack]copy[outv]"

    base_src = f"[0:v]crop={game_crop}," if game_crop else "[0:v]"
    base_cadena = (
        f"{base_src}scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,setsar=1[base]"
    )
    if ass_escapado:
        return f"{base_cadena};[base]ass='{ass_escapado}'[outv]"
    return f"{base_cadena};[base]copy[outv]"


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
    override_estilo: dict | None = None,
    sub_margin_v: int | None = None,
    sub_margin_lr: int | None = None,
) -> None:
    carpeta_temp = salida_final.parent / "_temp_clip"
    if carpeta_temp.exists():
        shutil.rmtree(carpeta_temp, ignore_errors=True)
    carpeta_temp.mkdir(parents=True, exist_ok=True)

    recorte_base = carpeta_temp / "recorte_base.mp4"
    wav_audio = carpeta_temp / "voz_clip.wav"
    ass_file = carpeta_temp / "subtitulos.ass"

    subprocess.run(
        [
            "ffmpeg", "-y",
            "-ss", inicio,
            "-to", fin,
            "-i", str(video_entrada),
            "-map", "0:v:0",
            "-map", f"0:a:{pista_audio}?",
            "-c:v", "copy",
            "-c:a", "aac",
            str(recorte_base),
        ],
        check=True,
    )

    ass_escapado: str | None = None
    if incluir_subtitulos:
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", str(recorte_base),
                "-vn",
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
            margin_lr_override=sub_margin_lr,
        )
        ass_escapado = escapar_ruta_ffmpeg(ass_file)
    else:
        print("Subtítulos desactivados: omitiendo transcripción y quemado.")

    filtro_complejo = construir_filtro_video(
        modo=modo,
        cam_crop=cam_crop,
        game_crop=game_crop,
        ass_escapado=ass_escapado,
    )

    cmd_final = [
        "ffmpeg", "-y",
        "-i", str(recorte_base),
        "-filter_complex", filtro_complejo,
        "-map", "[outv]",
        "-map", "0:a:0?",
        "-c:v", "h264_nvenc",
        "-preset", "p5",
        "-cq", "20",
        "-c:a", "aac",
        "-b:a", "192k",
        str(salida_final),
    ]

    try:
        subprocess.run(cmd_final, check=True)
    except subprocess.CalledProcessError:
        print("Aviso: h264_nvenc falló o no está disponible, reintentando con libx264...")
        cmd_final[cmd_final.index("h264_nvenc")] = "libx264"
        subprocess.run(cmd_final, check=True)

    print(f"Listo. Clip 1080x1920 generado en: {salida_final}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Genera un clip vertical 1080x1920 con subtítulos .ass dinámicos.")
    parser.add_argument("--video", required=True, help="Ruta al archivo de video de entrada (.mp4/.mkv)")
    parser.add_argument("--inicio", required=True, help="Tiempo de inicio, ej. 00:05:00")
    parser.add_argument("--fin", required=True, help="Tiempo de fin, ej. 00:05:45")
    parser.add_argument("--salida", default="clip_vertical.mp4", help="Ruta del archivo de salida")
    parser.add_argument("--pista", type=int, default=0, help="Índice de pista de audio")
    parser.add_argument("--idioma", default="es", help="Idioma para transcribir")
    parser.add_argument("--modo", choices=["gameplay", "split"], default="gameplay", help="Encuadre vertical")
    parser.add_argument("--cam-crop", default="600:410:12:632", help="Recorte de cámara (w:h:x:y)")
    parser.add_argument("--game-crop", default="1920:1080:0:0", help="Recorte de juego (w:h:x:y)")
    parser.add_argument(
        "--estilo",
        choices=["dinamico", "limpio", "impacto", "sunset", "typer", "crafty", "minecraft"],
        default="dinamico",
        help="Estilo de subtítulos",
    )
    parser.add_argument("--sin-subtitulos", action="store_true", help="Genera el clip sin subtítulos")
    parser.add_argument("--estilo-json", default="", help="JSON con propiedades personalizadas del estilo (fuente, color, tamano, contorno, sombra)")
    parser.add_argument("--sub-margin-v", type=int, default=None, help="Margen vertical de subtítulos en 1920px")
    parser.add_argument("--sub-margin-lr", type=int, default=None, help="Margen horizontal/área de subtítulos en 1080px")
    args = parser.parse_args()

    ov_estilo = None
    if args.estilo_json:
        try:
            parsed = json.loads(args.estilo_json)
            if isinstance(parsed, dict):
                ov_estilo = parsed
        except Exception:
            ov_estilo = None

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
    )
