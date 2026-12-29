import json
import os
import random
import re
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path
from typing import Any

from detector_viral import _parse_user_clip_exclusions, analyze_video_for_viral_clips, build_youtube_recap_plan
from proyectos import (
    BASE_DIR,
    DATA_DIR,
    load_app_config,
    load_or_init_project,
    load_project,
    prune_expired_projects,
    safe_user_storage_dir,
    save_project,
)
from resumen_169 import render_resumen_169
from saas_platform import (
    claim_next_queued_job,
    cleanup_expired_storage,
    import_twitch_vod_to_local,
    init_saas_db,
    update_job,
)


SCRIPT_CLIP = BASE_DIR / "hacer_clip.py"
LOG_FILE = DATA_DIR / "clipsbot_worker.log"
PERFILES_FILE = DATA_DIR / "perfiles.json"
if not PERFILES_FILE.exists() and (BASE_DIR / "perfiles.json").exists():
    PERFILES_FILE = BASE_DIR / "perfiles.json"


def _log_worker(msg: str) -> None:
    try:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg.rstrip()}\n")
    except Exception:
        pass


def _load_perfiles() -> tuple[dict, str, dict]:
    base_default = {
        "modo": "split",
        "cam_pos": "top",
        "split_ratio": 0.333,
        "blur_sigma": 24,
        "blur_zoom": 1.0,
        "blur_dim": -0.18,
        "cam_crop": "600:410:12:632",
        "game_crop": "1920:1080:0:0",
        "estilo": "dinamico",
        "sub_margin_v": 280,
        "sub_margin_l": 60,
        "sub_margin_r": 60,
    }
    perfiles: dict = {}
    estilo_defecto = "dinamico"
    estilos_custom: dict = {}
    if PERFILES_FILE.exists():
        try:
            loaded = json.loads(PERFILES_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                perfiles = dict(loaded.get("_perfiles") or {})
                estilo_defecto = loaded.get("_estilo_defecto", "dinamico")
                estilos_custom = dict(loaded.get("_estilos_custom") or {})
        except Exception:
            pass
    if "Default" not in perfiles:
        perfiles = {"Default": base_default, **perfiles}
    return perfiles, estilo_defecto, estilos_custom


def _build_export_path(video_path: Path, titulo: str = "", user_id: str | None = None) -> Path:
    out_dir = safe_user_storage_dir(user_id, "exports") if user_id else (BASE_DIR / "clips_salida")
    out_dir.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r'[\\/:*?"<>|]+', "_", (titulo or video_path.stem)).strip(" ._") or "clip"
    base_corto = slug[:54]
    for _ in range(50):
        candidata = out_dir / f"{base_corto}_{random.randint(0, 999):03d}.mp4"
        if not candidata.exists():
            return candidata
    return out_dir / f"{base_corto}_{random.randint(100, 999)}.mp4"


def process_job(job: dict[str, Any]) -> None:
    """Ejecuta un trabajo de la cola persistente (`analyze`, `render_clip`, `recap_plan`, `recap_export`, `twitch_import`)."""
    jid = str(job["id"])
    jtype = str(job["job_type"])
    uid = str(job.get("user_id") or "") or None
    payload = dict(job.get("payload") or {})
    temp_dir = safe_user_storage_dir(uid, "temp") if uid else (BASE_DIR / "_temp_clip")
    temp_dir.mkdir(parents=True, exist_ok=True)

    try:
        if jtype == "analyze":
            video_path = Path(str(payload["video"]).strip('"'))
            project = load_or_init_project(video_path, owner_user_id=uid)
            update_job(jid, status="running", progress=5, message="Iniciando análisis...", project_id=project["id"])
            cfg = load_app_config()
            if isinstance(payload.get("llm_enabled"), bool):
                cfg["enabled"] = payload["llm_enabled"]

            perfiles, estilo_defecto, _ = _load_perfiles()
            def_p = perfiles.get("Default", {})
            default_clip_settings = {
                "modo": payload.get("modo") or def_p.get("modo", "split"),
                "cam_pos": def_p.get("cam_pos", "top"),
                "split_ratio": def_p.get("split_ratio", 0.333),
                "blur_sigma": def_p.get("blur_sigma", 24),
                "blur_zoom": def_p.get("blur_zoom", 1.0),
                "blur_dim": def_p.get("blur_dim", -0.18),
                "cam_crop": payload.get("cam_crop") or def_p.get("cam_crop", "600:410:12:632"),
                "game_crop": payload.get("game_crop") or def_p.get("game_crop", "1920:1080:0:0"),
                "estilo": payload.get("estilo") or estilo_defecto,
                "subtitulos": True,
                "sub_margin_v": int(def_p.get("sub_margin_v", 280)),
                "sub_margin_l": int(def_p.get("sub_margin_l", 60)),
                "sub_margin_r": int(def_p.get("sub_margin_r", 60)),
            }
            pista_juego_raw = payload.get("pista_juego")
            pista_juego_val = int(pista_juego_raw) if (pista_juego_raw not in (None, "", "auto")) else None

            user_ctx_ana = str(payload.get("user_context") or "").strip()
            avoid_mode_ana = str(payload.get("clip_reuse_mode") or ("avoid_existing" if payload.get("avoid_existing") else "auto"))
            excl_info_ana = _parse_user_clip_exclusions(user_ctx_ana, project.get("clips") or [], explicit_mode=avoid_mode_ana)
            prior_ranges = [tuple(r) for r in (project.get("prior_clip_ranges") or []) if isinstance(r, (list, tuple)) and len(r) == 2]
            excl_ranges_ana = list(prior_ranges) + list(excl_info_ana.get("excluded_ranges") or []) if excl_info_ana.get("avoid_active") else []

            cached_ana = None
            if (
                excl_info_ana.get("avoid_active")
                and project.get("analyzed")
                and project.get("transcript")
                and (project.get("analysis_info") or {}).get("activity_timeline", {}).get("audio")
            ):
                cached_ana = {
                    **(project.get("analysis_info") or {}),
                    "transcript": project.get("transcript") or [],
                }

            res = analyze_video_for_viral_clips(
                video_path=video_path,
                temp_dir=temp_dir / f"analysis_{project['id']}",
                idioma=str(payload.get("idioma", "es")),
                whisper_size=str(payload.get("whisper_model", "small")),
                num_clips=int(payload.get("num_clips", 15)),
                min_dur=int(payload.get("min_dur", 30)),
                target_dur=int(payload.get("target_dur", 70)),
                max_dur=int(payload.get("max_dur", 180)),
                llm_config=cfg,
                default_clip_settings=default_clip_settings,
                game_profile_id=str(payload.get("game_profile_id", "auto")),
                pista_audio=int(payload.get("pista_audio", 0) or 0),
                pista_juego=pista_juego_val,
                on_progress=lambda m, p: update_job(jid, progress=int(p), message=str(m)),
                excluded_ranges=excl_ranges_ana,
                user_context=user_ctx_ana,
                cached_analysis=cached_ana,
            )
            if excl_info_ana.get("avoid_active"):
                project["prior_clip_ranges"] = [[round(float(s), 2), round(float(e), 2)] for s, e in excl_ranges_ana[-60:]]
            project["transcript"] = res["transcript"]
            project["clips"] = res["clips"]
            project["analysis_info"] = res["analysis_info"]
            project["story_context"] = res.get("story_context") or (res["analysis_info"] or {}).get("story_context") or {}
            project["analyzed"] = True
            saved = save_project(project)
            update_job(
                jid,
                status="done",
                progress=100,
                message=f"Listo: {len(res['clips'])} clips {'nuevos ' if excl_ranges_ana else ''}detectados.",
                result={"project_id": saved["id"], "clips_count": len(res["clips"])},
                project_id=saved["id"],
            )

        elif jtype == "render_clip":
            video_path = Path(str(payload["video"]).strip('"'))
            salida_path = _build_export_path(video_path, str(payload.get("titulo", "")), user_id=uid)
            update_job(jid, status="running", progress=10, message=f"Renderizando clip ({payload.get('out_resolution') or '1080p'})...")
            estilo_actual = str(payload.get("estilo", "dinamico"))
            _, _, estilos_custom = _load_perfiles()
            ov_estilo = payload.get("estilo_custom")
            if not isinstance(ov_estilo, dict):
                ov_estilo = estilos_custom.get(estilo_actual)
            margin_l = int(payload.get("sub_margin_l", payload.get("sub_margin_lr", 60)))
            margin_r = int(payload.get("sub_margin_r", payload.get("sub_margin_lr", 60)))

            cmd = [
                sys.executable, str(SCRIPT_CLIP),
                "--video", str(video_path),
                "--inicio", str(payload["inicio"]),
                "--fin", str(payload["fin"]),
                "--salida", str(salida_path),
                "--pista", str(payload.get("pista", 0)),
                "--idioma", str(payload.get("idioma", "es")),
                "--modo", str(payload.get("modo", "split")),
                "--cam-crop", str(payload.get("cam_crop", "600:410:12:632")),
                "--game-crop", str(payload.get("game_crop", "1920:1080:0:0")),
                "--cam-pos", str(payload.get("cam_pos", "top")),
                "--split-ratio", str(float(payload.get("split_ratio", 0.333))),
                "--blur-sigma", str(int(payload.get("blur_sigma", 24))),
                "--blur-zoom", str(float(payload.get("blur_zoom", 1.0))),
                "--blur-dim", str(float(payload.get("blur_dim", -0.18))),
                "--estilo", estilo_actual,
                "--sub-margin-v", str(int(payload.get("sub_margin_v", 280))),
                "--sub-margin-l", str(margin_l),
                "--sub-margin-r", str(margin_r),
            ]
            if isinstance(ov_estilo, dict) and ov_estilo:
                cmd.extend(["--estilo-json", json.dumps(ov_estilo, ensure_ascii=False)])
            if not payload.get("subtitulos", True):
                cmd.append("--sin-subtitulos")

            t_list = payload.get("transcripcion")
            if isinstance(t_list, list) and t_list:
                t_file = temp_dir / f"trans_{jid}.json"
                t_file.write_text(json.dumps(t_list, ensure_ascii=False), encoding="utf-8")
                cmd.extend(["--transcripcion-json", str(t_file)])

            mm = payload.get("multimedia")
            if isinstance(mm, dict) and mm:
                m_file = temp_dir / f"mm_{jid}.json"
                m_file.write_text(json.dumps(mm, ensure_ascii=False), encoding="utf-8")
                cmd.extend(["--multimedia-json", str(m_file)])

            if payload.get("solo_multimedia"):
                cmd.append("--solo-multimedia")
            if payload.get("out_resolution"):
                cmd.extend(["--out-resolution", str(payload["out_resolution"])])
            if payload.get("out_fps"):
                cmd.extend(["--out-fps", str(int(payload["out_fps"]))])
            if payload.get("watermark_text"):
                cmd.extend(["--watermark", str(payload["watermark_text"])])

            proc = subprocess.run(cmd, capture_output=True, text=True, errors="ignore")
            if proc.returncode != 0 or not salida_path.exists():
                raise RuntimeError(f"Error al generar clip (código {proc.returncode}): {proc.stderr[-300:]}")

            project_id = str(payload.get("project_id", ""))
            clip_id = str(payload.get("clip_id", ""))
            if project_id and clip_id:
                proj = load_project(project_id, owner_user_id=uid)
                if proj:
                    for c in proj.get("clips") or []:
                        if c.get("id") == clip_id:
                            c["exported_path"] = str(salida_path)
                    save_project(proj)

            update_job(
                jid,
                status="done",
                progress=100,
                message=f"Clip listo: {salida_path.name}",
                result={"ultima_salida": str(salida_path), "clip_id": clip_id},
            )

        elif jtype == "recap_plan":
            pid = str(payload.get("project_id", "")).strip()
            p_obj = load_project(pid, owner_user_id=uid)
            if not p_obj:
                raise FileNotFoundError("Proyecto no encontrado para planificar resumen.")
            cfg = load_app_config()
            if not p_obj.get("analyzed"):
                v_path = Path(str(p_obj.get("video_path") or ""))
                if v_path.is_file():
                    perfiles, estilo_defecto, _ = _load_perfiles()
                    def_p = perfiles.get("Default", {})
                    def_settings = {
                        "modo": def_p.get("modo", "split"),
                        "cam_pos": def_p.get("cam_pos", "top"),
                        "split_ratio": def_p.get("split_ratio", 0.333),
                        "blur_sigma": def_p.get("blur_sigma", 24),
                        "blur_zoom": def_p.get("blur_zoom", 1.0),
                        "blur_dim": def_p.get("blur_dim", -0.18),
                        "cam_crop": def_p.get("cam_crop", "600:410:12:632"),
                        "game_crop": def_p.get("game_crop", "1920:1080:0:0"),
                        "estilo": estilo_defecto,
                        "subtitulos": True,
                        "sub_margin_v": int(def_p.get("sub_margin_v", 280)),
                        "sub_margin_l": int(def_p.get("sub_margin_l", 60)),
                        "sub_margin_r": int(def_p.get("sub_margin_r", 60)),
                    }
                    res_ana = analyze_video_for_viral_clips(
                        video_path=v_path,
                        temp_dir=temp_dir / f"analysis_{pid}",
                        idioma=str(payload.get("idioma", "es")),
                        whisper_size=str(payload.get("whisper_model", "small")),
                        num_clips=18, min_dur=30, target_dur=75, max_dur=180,
                        llm_config=cfg, default_clip_settings=def_settings,
                        game_profile_id=str(payload.get("game_profile_id", "auto")),
                        on_progress=lambda m, p: update_job(jid, progress=max(5, min(82, int(round(p * 0.82)))), message=str(m)),
                    )
                    p_obj["transcript"] = res_ana["transcript"]
                    p_obj["clips"] = res_ana["clips"]
                    p_obj["analysis_info"] = res_ana["analysis_info"]
                    p_obj["story_context"] = res_ana.get("story_context") or {}
                    p_obj["analyzed"] = True
                    save_project(p_obj)

            update_job(jid, progress=88, message="Agrupando capítulos (Inicio → Desarrollo → Desenlace)...")
            plan = build_youtube_recap_plan(
                p_obj,
                target_total_sec=int(payload.get("target_duration", 600)),
                silence_threshold=float(payload.get("silence_threshold", 1.5)),
                include_hook=bool(payload.get("include_hook", True)),
                default_transition=str(payload.get("default_transition", "fade")),
                user_context=str(payload.get("user_context", "")),
                llm_config=cfg,
                game_profile_id=str(payload.get("game_profile_id", "auto")),
                clip_reuse_mode=str(payload.get("clip_reuse_mode", "auto")),
            )
            p_obj["recap"] = plan
            if plan.get("story_context"):
                p_obj["story_context"] = plan["story_context"]
            saved = save_project(p_obj)
            update_job(
                jid,
                status="done",
                progress=100,
                message=f"Resumen listo: {len(plan.get('scenes', []))} capítulos.",
                result={"project_id": saved["id"], "recap": plan},
            )

        elif jtype == "recap_export":
            v_path = Path(str(payload["video"]).strip('"'))
            out_path = _build_export_path(v_path, f"{v_path.stem}_Resumen169", user_id=uid)
            recap_plan = payload.get("recap") or {}
            trans = payload.get("transcript") or []
            pid = str(payload.get("project_id", ""))
            if not trans and pid:
                p_obj = load_project(pid, owner_user_id=uid)
                if p_obj:
                    trans = p_obj.get("transcript") or []
            render_resumen_169(
                video_entrada=v_path,
                salida_final=out_path,
                recap_plan=recap_plan,
                transcript=trans,
                pista_audio=int(payload.get("pista", 0)),
                out_resolution=str(payload.get("out_resolution") or "1080p"),
                out_fps=payload.get("out_fps"),
                watermark_text=str(payload.get("watermark_text") or ""),
                on_progress=lambda m, p: update_job(jid, progress=int(p), message=str(m)),
            )
            if pid:
                p_obj = load_project(pid, owner_user_id=uid)
                if p_obj:
                    p_obj.setdefault("recap", {})["exported_path"] = str(out_path)
                    save_project(p_obj)
            update_job(
                jid,
                status="done",
                progress=100,
                message=f"Resumen listo: {out_path.name}",
                result={"ultima_salida": str(out_path)},
            )

        elif jtype == "twitch_import":
            update_job(jid, progress=20, message="Descargando VOD desde Twitch...")
            local_mp4 = import_twitch_vod_to_local(
                vod_id=str(payload.get("vod_id") or ""),
                vod_url=str(payload.get("url") or ""),
                title=str(payload.get("title") or "twitch_vod"),
                is_demo=bool(payload.get("is_demo", False)),
                owner_user_id=uid,
            )
            proj = load_or_init_project(local_mp4, owner_user_id=uid)
            proj["source_origin"] = "twitch_vod"
            proj["source_url"] = str(payload.get("url") or "")
            saved = save_project(proj)
            update_job(
                jid,
                status="done",
                progress=100,
                message="VOD importado correctamente.",
                result={"project_id": saved["id"]},
                project_id=saved["id"],
            )
        else:
            raise ValueError(f"Tipo de trabajo desconocido: {jtype}")

    except Exception as exc:
        _log_worker(f"[job {jid} error]\n{traceback.format_exc()}")
        update_job(jid, status="error", message=f"Error: {exc}", error=str(exc))


def run_worker_loop() -> None:
    """Bucle principal del contenedor Worker para procesar cola y limpiar disco."""
    init_saas_db()
    max_workers = max(1, min(4, int(os.environ.get("CONCURRENT_HEAVY_JOBS") or "1")))
    sem = threading.Semaphore(max_workers)
    last_cleanup = 0.0
    _log_worker(f"Worker iniciado (CONCURRENT_HEAVY_JOBS={max_workers}).")

    def _run_and_release(j: dict[str, Any]) -> None:
        try:
            process_job(j)
        finally:
            sem.release()

    while True:
        now = time.time()
        if now - last_cleanup > 3600.0:
            try:
                prune_expired_projects()
                cleanup_expired_storage()
            except Exception as e:
                _log_worker(f"[cleanup error] {e}")
            last_cleanup = now

        if sem.acquire(blocking=False):
            job = claim_next_queued_job()
            if job:
                threading.Thread(target=_run_and_release, args=(job,), daemon=True).start()
            else:
                sem.release()
                time.sleep(0.8)
        else:
            time.sleep(0.4)


if __name__ == "__main__":
    run_worker_loop()
