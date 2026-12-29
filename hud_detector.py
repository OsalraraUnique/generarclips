import json
import math
import os
import re
import shutil
import struct
import subprocess
import unicodedata
from pathlib import Path
from typing import Any

import numpy as np


_OCR_PS_SCRIPT = r'''
param([string]$DirPath)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]
function Await($WinRtTask, $ResultType) {
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    return $netTask.Result
}
[Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType=WindowsRuntime] | Out-Null
[Windows.Media.Ocr.OcrEngine, Windows.Media.Ocr, ContentType=WindowsRuntime] | Out-Null

$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if (-not $engine) {
    $lang = New-Object Windows.Globalization.Language('en-US')
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($lang)
}
$out = @{}
if ($engine) {
    Get-ChildItem -Path $DirPath -Filter '*.bmp' | ForEach-Object {
        $fname = $_.Name
        $fpath = $_.FullName
        try {
            $fs = [System.IO.File]::OpenRead($fpath)
            $stream = [System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($fs)
            $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
            $bmp = Await ($decoder.GetSoftwareBitmapAsync([Windows.Graphics.Imaging.BitmapPixelFormat]::Bgra8, [Windows.Graphics.Imaging.BitmapAlphaMode]::Premultiplied)) ([Windows.Graphics.Imaging.SoftwareBitmap])
            $res = Await ($engine.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult])
            $out[$fname] = $res.Text
            $stream.Dispose()
            $fs.Dispose()
        } catch {
            $out[$fname] = ''
        }
    }
}
$out | ConvertTo-Json -Compress
'''


def _norm_ocr_text(text: str) -> str:
    s = unicodedata.normalize("NFKD", str(text or ""))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.lower()
    s = s.replace("chicren", "chicken").replace("chickcn", "chicken")
    s = s.replace("vict0ria", "victoria").replace("v1ctoria", "victoria")
    s = s.replace("el1minado", "eliminado").replace("clutoh", "clutch")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _write_rgb_bmp(path: Path, rgb: np.ndarray) -> None:
    """Escribe una matriz RGB uint8 como BMP 24-bit sin depender de Pillow."""
    arr = np.ascontiguousarray(rgb, dtype=np.uint8)
    h, w, _ = arr.shape
    if h < 180 or w < 420:
        arr = np.repeat(np.repeat(arr, 2, axis=0), 2, axis=1)
        h, w, _ = arr.shape

    bgr_bottom_up = np.flipud(arr[:, :, ::-1])
    row_bytes = w * 3
    pad = (4 - (row_bytes % 4)) % 4
    if pad:
        padded = np.zeros((h, row_bytes + pad), dtype=np.uint8)
        padded[:, :row_bytes] = bgr_bottom_up.reshape(h, row_bytes)
        raw_pixels = padded.tobytes()
    else:
        raw_pixels = bgr_bottom_up.tobytes()

    file_size = 54 + len(raw_pixels)
    file_hdr = struct.pack("<2sIHHI", b"BM", file_size, 0, 0, 54)
    dib_hdr = struct.pack("<IIIHHIIIIII", 40, w, h, 1, 24, 0, len(raw_pixels), 2835, 2835, 0, 0)
    path.write_bytes(file_hdr + dib_hdr + raw_pixels)


def run_windows_batch_ocr(bmp_dir: Path, timeout: int = 25) -> dict[str, str]:
    """Ejecuta una sola llamada por lotes a Windows.Media.Ocr sobre todos los .bmp de bmp_dir."""
    if os.name != "nt" or not bmp_dir.is_dir():
        return {}
    if not any(bmp_dir.glob("*.bmp")):
        return {}
    ps_path = bmp_dir / "_batch_ocr.ps1"
    ps_path.write_text(_OCR_PS_SCRIPT, encoding="utf-8")
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps_path), str(bmp_dir)],
            capture_output=True,
            text=True,
            errors="ignore",
            timeout=timeout,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            data = json.loads(proc.stdout.strip())
            if isinstance(data, dict):
                return {str(k): str(v or "") for k, v in data.items()}
    except Exception:
        return {}
    return {}


def _match_ocr_banner_or_feed(norm_txt: str, profile_id: str = "auto") -> list[dict[str, Any]]:
    """Identifica banners de ACE, CLUTCH, Victorias y mensajes de eliminación en texto OCR normalizado."""
    norm_txt = _norm_ocr_text(norm_txt)
    if not norm_txt or len(norm_txt) < 2:
        return []
    hits: list[dict[str, Any]] = []

    # 1. FPS Táctico (Valorant / CS2 / CS:GO): ACE y CLUTCH
    if re.search(r"\b(?:team ace|ace de equipo|ace)\b", norm_txt):
        hits.append({
            "type": "fps_ace",
            "label": "ACE detectado en pantalla",
            "lead_s": 60.0,
            "tail_s": 6.0,
            "weight": 0.98,
        })
    if re.search(r"\b(?:jugada clutch|clutch|heroicidad|1v[2-5]|1 contra [2-5])\b", norm_txt):
        hits.append({
            "type": "fps_clutch",
            "label": "CLUTCH detectado en pantalla",
            "lead_s": 60.0,
            "tail_s": 6.0,
            "weight": 0.98,
        })
    if re.search(r"\b(?:flawless|impecable|thrifty|ace round)\b", norm_txt):
        hits.append({
            "type": "fps_round_banner",
            "label": "Banner destacado de ronda (Flawless/Thrifty/ACE Round)",
            "lead_s": 55.0,
            "tail_s": 6.0,
            "weight": 0.80,
        })
    if re.search(r"\b(?:spike defused|spike desactivada|bomb defused|bomba desactivada)\b", norm_txt):
        hits.append({
            "type": "fps_defuse",
            "label": "Desactivación crítica (Spike / C4)",
            "lead_s": 55.0,
            "tail_s": 6.0,
            "weight": 0.88,
        })

    # 2. Battle Royale Victorias (Fortnite, PUBG, Warzone, Apex - Parches 2026)
    victory_pats = (
        r"\bvictory royale\b",
        r"\bvictoria magistral\b",
        r"\bvictoria campal\b",
        r"\binfinite victory\b",
        r"\binfinite royale\b",
        r"\bvictoria infinita\b",
        r"\binfinito campal\b",
        r"\breload victory\b",
        r"\bblitz victory\b",
        r"\bballistic victory\b",
        r"\bwarzone victory\b",
        r"\bresurgence victory\b",
        r"\bvictoria en warzone\b",
        r"\bwinner winner chicken dinner\b",
        r"\bchicken dinner\b",
        r"\bpollo para cenar\b",
        r"\bapex champions\b",
        r"\byou are the champion\b",
    )
    if any(re.search(p, norm_txt) for p in victory_pats) or (
        profile_id == "shooter_battle_royale" and re.search(r"\b(?:winner|victoria)\b", norm_txt)
    ):
        hits.append({
            "type": "br_victory",
            "label": "Victoria de partida detectada en pantalla",
            "lead_s": 60.0,
            "tail_s": 6.0,
            "weight": 1.0,
        })

    # 3. Eliminaciones de equipo / Derribos / Kill Feed (Fortnite, PUBG, Warzone, Apex)
    wipe_pats = (
        r"\bequipo enemigo eliminado\b",
        r"\bequipo eliminado\b",
        r"\bsquad wiped\b",
        r"\bteam wiped\b",
        r"\bequipo abatido\b",
        r"\bpatrulla eliminada\b",
        r"\bescuadron eliminado\b",
        r"\bsquad eliminated\b",
        r"\bderribo a\b",
        r"\bdowned\b",
        r"\belimino a\b",
        r"\bknocked out\b",
        r"\babatio a\b",
        r"\bcorona de la victoria\b",
        r"\bvictory crown\b",
        r"\bwin streak\b",
        r"\bkill leader\b",
    )
    if any(re.search(p, norm_txt) for p in wipe_pats):
        hits.append({
            "type": "br_wipe_kill",
            "label": "Eliminación de equipo / Derribo en pantalla",
            "lead_s": 60.0,
            "tail_s": 8.0,
            "weight": 0.82,
        })

    return hits


def _cluster_events(raw_events: list[dict[str, Any]], gap_sec: float = 8.0) -> list[dict[str, Any]]:
    if not raw_events:
        return []
    ordered = sorted(raw_events, key=lambda e: (str(e.get("type")), float(e.get("time", 0.0))))
    merged: list[dict[str, Any]] = []
    for ev in ordered:
        if not merged or merged[-1]["type"] != ev["type"] or (float(ev["time"]) - float(merged[-1]["time"])) > gap_sec:
            merged.append(dict(ev))
        else:
            if float(ev.get("weight", 0.0)) > float(merged[-1].get("weight", 0.0)):
                merged[-1] = dict(ev)
    merged.sort(key=lambda e: float(e.get("time", 0.0)))
    return merged


def detect_minecraft_low_hearts(frames_rgb: list[np.ndarray], pts: list[float]) -> list[dict[str, Any]]:
    """Detecta en el HUD de Minecraft cuándo la barra de vida baja a <= 2 corazones rojos."""
    if len(frames_rgb) < 2:
        return []
    h, w, _ = frames_rgb[0].shape
    y0_r, y1_r = int(round(h * 0.80)), int(round(h * 0.95))
    x0_r, x1_r = int(round(w * 0.26)), int(round(w * 0.51))
    roi_h = max(8, y1_r - y0_r)
    roi_w = max(20, x1_r - x0_r)

    red_masks: list[np.ndarray] = []
    dark_ratios: list[float] = []
    row_acc = np.zeros(roi_h, dtype=np.float32)
    col_acc = np.zeros(roi_w, dtype=np.float32)

    for fr in frames_rgb:
        roi = fr[y0_r:y1_r, x0_r:x1_r].astype(np.int16)
        r, g, b = roi[:, :, 0], roi[:, :, 1], roi[:, :, 2]
        rm = (r >= 150) & ((r - g) >= 55) & ((r - b) >= 55)
        dm = (np.max(roi, axis=-1) <= 55)
        red_masks.append(rm)
        dark_ratios.append(float(np.mean(dm)))
        if int(np.sum(rm)) >= max(8, (roi_h * roi_w) // 260):
            row_acc += np.sum(rm, axis=1)
            col_acc += np.sum(rm, axis=0)

    if float(np.max(row_acc)) <= 0 or float(np.max(col_acc)) <= 0:
        return []

    # Calibrar automáticamente la fila y el ancho exacto de los 10 corazones según la escala de GUI
    band_h = max(4, min(roi_h, roi_h // 4))
    best_ry = int(np.argmax([float(np.sum(row_acc[ry : ry + band_h])) for ry in range(max(1, roi_h - band_h + 1))]))
    active_cols = np.where(col_acc >= max(1.0, float(np.max(col_acc)) * 0.12))[0]
    if len(active_cols) < 12:
        return []
    bx0, bx1 = int(active_cols[0]), int(active_cols[-1]) + 1
    if bx1 - bx0 < 12:
        return []

    slot_w = (bx1 - bx0) / 10.0
    slot_area = max(4.0, band_h * slot_w)
    min_slot_px = max(1, int(round(slot_area * 0.04)))

    raw_events: list[dict[str, Any]] = []
    heart_history: list[int] = []
    for idx, rm in enumerate(red_masks):
        band = rm[best_ry : best_ry + band_h, bx0:bx1]
        filled = 0
        for s_i in range(10):
            sx0 = int(round(s_i * slot_w))
            sx1 = max(sx0 + 1, int(round((s_i + 1) * slot_w)))
            if int(np.sum(band[:, sx0:sx1])) >= min_slot_px:
                filled += 1
        heart_history.append(filled)
        # Requiere que el HUD sea visible (al menos 1 corazón rojo o contornos oscuros visibles)
        if 1 <= filled <= 2 and (dark_ratios[idx] >= 0.04 or filled >= 1):
            raw_events.append({
                "time": round(float(pts[idx]), 2),
                "type": "minecraft_low_hp",
                "label": f"Minecraft: Peligro (<= {filled} corazones)",
                "hearts": filled,
                "lead_s": 60.0,
                "tail_s": 10.0,
                "weight": 0.92,
            })

    return _cluster_events(raw_events, gap_sec=8.0)


def detect_rust_low_hp(frames_rgb: list[np.ndarray], pts: list[float]) -> list[dict[str, Any]]:
    """Detecta cuándo la barra verde de vida en Rust (esquina inferior derecha, 100 a 0) cae a nivel crítico."""
    if len(frames_rgb) < 2:
        return []
    h, w, _ = frames_rgb[0].shape
    y0_r, y1_r = int(round(h * 0.78)), int(round(h * 0.98))
    x0_r, x1_r = int(round(w * 0.80)), int(round(w * 0.99))
    roi_h = max(8, y1_r - y0_r)
    roi_w = max(12, x1_r - x0_r)

    green_masks: list[np.ndarray] = []
    dark_ratios: list[float] = []
    row_acc = np.zeros(roi_h, dtype=np.float32)
    healthy_widths: list[int] = []

    for fr in frames_rgb:
        roi = fr[y0_r:y1_r, x0_r:x1_r].astype(np.int16)
        r, g, b = roi[:, :, 0], roi[:, :, 1], roi[:, :, 2]
        gm = (g >= 105) & ((g - r) >= 22) & ((g - b) >= 18)
        dm = (np.mean(roi, axis=-1) <= 85)
        green_masks.append(gm)
        dark_ratios.append(float(np.mean(dm)))
        g_cols = int(np.sum(np.any(gm, axis=0)))
        if g_cols >= max(6, int(roi_w * 0.15)):
            row_acc += np.sum(gm, axis=1)
            healthy_widths.append(g_cols)

    if not healthy_widths or float(np.max(row_acc)) <= 0:
        return []

    bar_h = max(3, min(roi_h, roi_h // 6))
    best_ry = int(np.argmax([float(np.sum(row_acc[ry : ry + bar_h])) for ry in range(max(1, roi_h - bar_h + 1))]))
    cal_width = max(8.0, float(np.percentile(healthy_widths, 90)))

    raw_events: list[dict[str, Any]] = []
    for idx, gm in enumerate(green_masks):
        band = gm[best_ry : best_ry + bar_h, :]
        g_cols = int(np.sum(np.any(band, axis=0)))
        hp_pct = g_cols / cal_width
        if 0.03 <= hp_pct <= 0.30 and dark_ratios[idx] >= 0.08:
            raw_events.append({
                "time": round(float(pts[idx]), 2),
                "type": "rust_low_hp",
                "label": f"Rust: Vida crítica (~{int(round(hp_pct * 100))} HP)",
                "hp_pct": round(hp_pct, 2),
                "lead_s": 60.0,
                "tail_s": 10.0,
                "weight": 0.90,
            })

    return _cluster_events(raw_events, gap_sec=8.0)


def detect_scum_low_hp(frames_rgb: list[np.ndarray], pts: list[float]) -> list[dict[str, Any]]:
    """Detecta cuándo el anillo circular azul BCU de SCUM (abajo a la izquierda) cae a nivel crítico."""
    if len(frames_rgb) < 2:
        return []
    h, w, _ = frames_rgb[0].shape
    y0_r, y1_r = int(round(h * 0.75)), int(round(h * 0.99))
    x0_r, x1_r = int(round(w * 0.01)), int(round(w * 0.25))

    blue_counts: list[int] = []
    dark_ratios: list[float] = []
    for fr in frames_rgb:
        roi = fr[y0_r:y1_r, x0_r:x1_r].astype(np.int16)
        r, g, b = roi[:, :, 0], roi[:, :, 1], roi[:, :, 2]
        bm = (b >= 130) & (g >= 80) & ((b - r) >= 35)
        dm = (np.mean(roi, axis=-1) <= 75)
        blue_counts.append(int(np.sum(bm)))
        dark_ratios.append(float(np.mean(dm)))

    nonzero = [c for c in blue_counts if c >= 6]
    if not nonzero:
        return []
    healthy_px = max(10.0, float(np.percentile(nonzero, 85)))

    raw_events: list[dict[str, Any]] = []
    for idx, b_cnt in enumerate(blue_counts):
        ring_pct = b_cnt / healthy_px
        if 0.03 <= ring_pct <= 0.35 and dark_ratios[idx] >= 0.08:
            raw_events.append({
                "time": round(float(pts[idx]), 2),
                "type": "scum_low_hp",
                "label": f"SCUM: Vida crítica en círculo BCU (~{int(round(ring_pct * 100))}%)",
                "hp_pct": round(ring_pct, 2),
                "lead_s": 60.0,
                "tail_s": 10.0,
                "weight": 0.90,
            })

    return _cluster_events(raw_events, gap_sec=8.0)


def _extract_native_frames_at_times(video_path: Path, times: list[float]) -> list[tuple[float, np.ndarray]]:
    """Extrae frames RGB a resolución nativa solo en los timestamps candidatos (rápido via PyAV)."""
    if not times or not video_path.is_file():
        return []
    out: list[tuple[float, np.ndarray]] = []
    try:
        import av

        container = av.open(str(video_path))
        v_stream = container.streams.video[0]
        v_stream.thread_type = "AUTO"
        for t in sorted(set(round(float(x), 2) for x in times if x >= 0.0)):
            try:
                container.seek(int(t * av.time_base), any_frame=False, backward=True)
                best_fr = None
                for fr in container.decode(video=0):
                    pts_s = float(fr.pts * fr.time_base) if fr.pts is not None else t
                    best_fr = fr
                    if pts_s >= t - 0.35:
                        break
                if best_fr is not None:
                    out.append((t, best_fr.to_ndarray(format="rgb24")))
            except Exception:
                continue
        container.close()
    except Exception:
        return []
    return out


def _scan_native_ocr_events(
    video_path: Path,
    duration: float,
    profile_id: str,
    candidate_times: list[float],
    temp_dir: Path,
) -> list[dict[str, Any]]:
    """Extrae ROIs de banners centrales y kill-feeds en resolución nativa y los lee con Windows Batch OCR."""
    if os.name != "nt" or not candidate_times:
        return []
    frames = _extract_native_frames_at_times(video_path, candidate_times[:40])
    if not frames:
        return []

    ocr_dir = temp_dir / "hud_ocr_rois"
    if ocr_dir.exists():
        shutil.rmtree(ocr_dir, ignore_errors=True)
    ocr_dir.mkdir(parents=True, exist_ok=True)

    meta_map: dict[str, float] = {}
    check_feeds = profile_id in ("shooter_battle_royale", "shooter_tactical_5v5", "auto", "generic")

    for idx, (t_s, rgb) in enumerate(frames):
        h, w, _ = rgb.shape
        if h < 120 or w < 200:
            continue
        # 1. Banner central/superior (Valorant/CS2 ACE/CLUTCH, Victory Royale, Warzone Victory, Chicken Dinner)
        b_roi = rgb[int(h * 0.08) : int(h * 0.54), int(w * 0.16) : int(w * 0.84)]
        fn_b = f"f_{idx:03d}_banner.bmp"
        _write_rgb_bmp(ocr_dir / fn_b, b_roi)
        meta_map[fn_b] = t_s

        # 2. Kill feeds (Fortnite inferior-izq, PUBG/Valorant/Warzone superior-der)
        if check_feeds:
            bl_roi = rgb[int(h * 0.54) : int(h * 0.92), 0 : int(w * 0.52)]
            fn_bl = f"f_{idx:03d}_feedbl.bmp"
            _write_rgb_bmp(ocr_dir / fn_bl, bl_roi)
            meta_map[fn_bl] = t_s

            tr_roi = rgb[int(h * 0.02) : int(h * 0.34), int(w * 0.50) : w]
            fn_tr = f"f_{idx:03d}_feedtr.bmp"
            _write_rgb_bmp(ocr_dir / fn_tr, tr_roi)
            meta_map[fn_tr] = t_s

    ocr_results = run_windows_batch_ocr(ocr_dir, timeout=28)
    shutil.rmtree(ocr_dir, ignore_errors=True)

    raw_events: list[dict[str, Any]] = []
    for fname, raw_txt in ocr_results.items():
        norm = _norm_ocr_text(raw_txt)
        t_s = meta_map.get(fname, 0.0)
        for hit in _match_ocr_banner_or_feed(norm, profile_id=profile_id):
            raw_events.append({
                "time": round(t_s, 2),
                "ocr_text": norm[:80],
                **hit,
            })

    return _cluster_events(raw_events, gap_sec=10.0)


def detect_hud_and_banner_events(
    video_path: Path,
    duration: float,
    profile: dict[str, Any] | None,
    temp_dir: Path,
    audio_curve: np.ndarray | list[float] | None = None,
    visual_curve: np.ndarray | list[float] | None = None,
    non_gameplay_curve: np.ndarray | list[float] | None = None,
) -> dict[str, Any]:
    """Escanea HUD de vida (Minecraft/Rust/SCUM) y banners/kill-feeds (Valorant/CS/Fortnite/Warzone/PUBG)."""
    dur = max(1.0, float(duration or 1.0))
    n_sec = max(1, int(math.ceil(dur)))
    event_curve = np.zeros(n_sec, dtype=np.float32)

    prof = profile or {}
    pid = str(prof.get("profile_id") or "auto")
    hud_type = str((prof.get("hud_danger_spec") or {}).get("type") or "")

    run_mc = hud_type == "minecraft_hearts" or pid in ("auto", "generic", "tutorial_gaming")
    run_rust = hud_type == "rust_green_bar" or pid in ("auto", "generic")
    run_scum = hud_type == "scum_blue_circle" or pid in ("auto", "generic")
    run_ocr = pid in ("shooter_tactical_5v5", "shooter_battle_royale", "rust_survival", "auto", "generic")

    # 1. Muestreo rápido 640x360 vía keyframes (fallback a fps=0.5 para clips cortos)
    rw, rh = 640, 360
    f_bytes = rw * rh * 3
    pts: list[float] = []
    frames: list[np.ndarray] = []
    banner_flash_times: list[float] = []

    try:
        proc = subprocess.run(
            [
                "ffmpeg", "-skip_frame", "nokey", "-i", str(video_path),
                "-vf", f"scale={rw}:{rh},showinfo", "-fps_mode", "vfr",
                "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1",
            ],
            capture_output=True,
            timeout=110,
        )
        err_txt = proc.stderr.decode("utf-8", errors="ignore")
        raw_pts = [
            float(m.group(1))
            for line in err_txt.splitlines()
            if "pts_time:" in line
            for m in [re.search(r"pts_time:([0-9]+(?:\.[0-9]+)?)", line)]
            if m
        ]
        n_raw = len(proc.stdout) // f_bytes
        n_use = min(len(raw_pts), n_raw)
        if n_use >= 2:
            last_kept_t = -99.0
            for k in range(n_use):
                t_k = raw_pts[k]
                if t_k - last_kept_t < 1.0 and dur > 60:
                    continue
                if non_gameplay_curve is not None and len(non_gameplay_curve) > 0:
                    s_i = min(len(non_gameplay_curve) - 1, max(0, int(t_k)))
                    if float(non_gameplay_curve[s_i]) >= 0.78:
                        continue
                arr = np.frombuffer(proc.stdout[k * f_bytes : (k + 1) * f_bytes], dtype=np.uint8).reshape(rh, rw, 3)
                frames.append(arr)
                pts.append(t_k)
                last_kept_t = t_k
    except Exception:
        frames = []

    if len(frames) < max(3, int(min(dur, 40) / 8.0)):
        frames.clear()
        pts.clear()
        try:
            proc2 = subprocess.run(
                [
                    "ffmpeg", "-i", str(video_path),
                    "-vf", f"fps=0.5,scale={rw}:{rh}", "-an",
                    "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1",
                ],
                capture_output=True,
                timeout=60,
            )
            n_raw2 = len(proc2.stdout) // f_bytes
            for k in range(n_raw2):
                t_k = k * 2.0
                arr = np.frombuffer(proc2.stdout[k * f_bytes : (k + 1) * f_bytes], dtype=np.uint8).reshape(rh, rw, 3)
                frames.append(arr)
                pts.append(t_k)
        except Exception:
            pass

    # Detectar destellos/cambios repentinos en zona superior-central (típicos de ACE / CLUTCH / Victory)
    for k in range(1, len(frames)):
        c0 = frames[k - 1][int(rh * 0.10) : int(rh * 0.48), int(rw * 0.22) : int(rw * 0.78)].astype(np.int16)
        c1 = frames[k][int(rh * 0.10) : int(rh * 0.48), int(rw * 0.22) : int(rw * 0.78)].astype(np.int16)
        mad_center = float(np.mean(np.abs(c1 - c0)))
        if mad_center >= 20.0:
            banner_flash_times.append(pts[k])

    all_events: list[dict[str, Any]] = []
    if frames:
        if run_mc:
            all_events.extend(detect_minecraft_low_hearts(frames, pts))
        if run_rust:
            all_events.extend(detect_rust_low_hp(frames, pts))
        if run_scum:
            all_events.extend(detect_scum_low_hp(frames, pts))

    if run_ocr:
        cand_times: list[float] = list(banner_flash_times[:16])
        if audio_curve is not None and len(audio_curve) > 0:
            ac_arr = np.asarray(audio_curve, dtype=np.float32)
            top_a = np.argsort(-ac_arr)
            for sec_i in top_a:
                if len(cand_times) >= 32:
                    break
                if float(ac_arr[sec_i]) < 0.35:
                    break
                if non_gameplay_curve is not None and sec_i < len(non_gameplay_curve) and float(non_gameplay_curve[sec_i]) >= 0.72:
                    continue
                if all(abs(float(sec_i) - prev) >= 4.0 for prev in cand_times):
                    cand_times.append(float(sec_i))
        # Asegurar muestreo en el último 12% del video (pantallas de victoria / último round)
        if dur >= 6.0:
            for frac in (0.88, 0.92, 0.96):
                t_f = round(dur * frac, 2)
                if all(abs(t_f - prev) >= 3.0 for prev in cand_times):
                    cand_times.append(t_f)
        # En videos cortos (<45s) sin flashes suficientes, muestrear rejilla regular cada ~4s
        if len(cand_times) < 6:
            step = max(2.0, dur / 8.0)
            t_cur = 1.0
            while t_cur < dur and len(cand_times) < 12:
                if all(abs(t_cur - prev) >= 2.0 for prev in cand_times):
                    cand_times.append(round(t_cur, 2))
                t_cur += step

        ocr_events = _scan_native_ocr_events(video_path, dur, pid, cand_times, temp_dir)
        all_events.extend(ocr_events)

    all_events = _cluster_events(all_events, gap_sec=8.0)

    # Construir curva temporal de boost alrededor de cada evento detectado
    for ev in all_events:
        t_ev = float(ev.get("time", 0.0))
        lead = float(ev.get("lead_s", 14.0))
        tail = float(ev.get("tail_s", 8.0))
        w_ev = float(ev.get("weight", 0.85))
        i0 = max(0, int(math.floor(t_ev - lead)))
        i1 = min(n_sec - 1, int(math.ceil(t_ev + tail)))
        for s_i in range(i0, i1 + 1):
            dist = abs(s_i - t_ev) / max(1.0, lead if s_i < t_ev else tail)
            val = w_ev * max(0.35, 1.0 - 0.55 * dist)
            if val > event_curve[s_i]:
                event_curve[s_i] = val

    return {
        "events": all_events,
        "event_curve": event_curve,
        "summary": {
            "total": len(all_events),
            "types": sorted({str(e.get("type")) for e in all_events}),
        },
    }
