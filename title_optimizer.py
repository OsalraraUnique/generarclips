import re
import unicodedata
from typing import Any


VIDIQ_MAX_LEN = 58
VIDIQ_IDEAL_MIN = 24

_FILLER_STARTS = (
    "bueno",
    "hola",
    "entonces",
    "pues",
    "aquí",
    "aqui",
    "o sea",
    "este ",
    "creo que",
    "espérate",
    "esperate",
    "momento destacado",
    "clip viral",
)

_POWER_TRIGGERS = (
    "nadie",
    "imposible",
    "casi",
    "error",
    "nunca",
    "secreto",
    "último",
    "ultimo",
    "última",
    "ultima",
    "instante",
    "segundos",
    "rompió",
    "rompio",
    "cambió",
    "cambio",
    "salvó",
    "salvo",
    "sin ",
    "peor",
    "brutal",
    "ace",
    "clutch",
    "corazones",
    "vida",
    "trampa",
    "todo",
    "remontada",
    "victoria",
    "eliminada",
    "eliminado",
    "1v",
    "%",
    "?",
)

# Extracción semántica de entidades concretas del gameplay (nunca frases crudas de chat)
_ENTITY_PATTERNS: tuple[tuple[str, str, str], ...] = (
    (r"\b(dragona|ender dragon)\b", "la Dragona del End", "Dragona"),
    (r"\b(el end|dimension del end)\b", "el End", "End"),
    (r"\b(tótem|totem)\b", "un Tótem", "Tótem"),
    (r"\b(creeper)\b", "un Creeper", "Creeper"),
    (r"\b(warden)\b", "el Warden", "Warden"),
    (r"\b(nether)\b", "el Nether", "Nether"),
    (r"\b(hardcore|1 vida|una vida)\b", "Hardcore", "Hardcore"),
    (r"\b(vida compartida|compartimos vida)\b", "vida compartida", "Vida Compartida"),
    (r"\b(spike)\b", "la Spike", "Spike"),
    (r"\b(c4|bomba)\b", "la C4", "C4"),
    (r"\b(defuse|desactivar)\b", "el defuse final", "Defuse"),
    (r"\b(vandal|phantom|awp|operator|sheriff|pistola)\b", "esa arma", "Clutch"),
    (r"\b(radiant|inmortal|global elite)\b", "rango máximo", "Ranked"),
    (r"\b(raid|raideo|raideando|counter)\b", "el raideo", "Raideo"),
    (r"\b(búnker|bunker)\b", "el búnker", "Búnker"),
    (r"\b(gulag)\b", "el Gulag", "Gulag"),
    (r"\b(tormenta|último círculo|ultimo circulo|zona segura)\b", "el último círculo", "Último Círculo"),
    (r"\b(furgoneta|reinicio)\b", "la furgoneta", "Reinicio"),
    (r"\b(corona)\b", "la Corona", "Corona"),
    (r"\b(1 de vida|un toque|sin vida|poca vida)\b", "1 de vida", "1 de Vida"),
    (r"\b(granja|aldeanos|redstone)\b", "la granja", "Tutorial"),
    (r"\b(sniper|franco)\b", "un sniper", "Sniper"),
    (r"\b(granada|c4|explosión|explosion)\b", "una explosión", "Explosión"),
    (r"\b(squad|patrulla|equipo enemigo)\b", "toda la squad", "Squad Wipe"),
    (r"\b(jefe|boss)\b", "el jefe", "Boss"),
)


def _norm(txt: str) -> str:
    s = unicodedata.normalize("NFKD", str(txt or ""))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", s.lower()).strip()


def _clamp_title(title: str, max_len: int = VIDIQ_MAX_LEN) -> str:
    clean = re.sub(r"\s+", " ", str(title or "")).strip(" -|:,;")
    if len(clean) <= max_len:
        return clean
    cut = clean[: max_len - 1].rsplit(" ", 1)[0].strip(" -|:,;")
    return cut if len(cut) >= 18 else clean[:max_len].strip()


def _token_overlap_ratio(title: str, excerpt: str) -> float:
    t_words = [w for w in re.findall(r"[a-z0-9]{3,}", _norm(title))]
    e_words = set(re.findall(r"[a-z0-9]{3,}", _norm(excerpt)))
    if not t_words or not e_words:
        return 0.0
    hits = sum(1 for w in t_words if w in e_words)
    return hits / float(len(t_words))


def score_vidiq_title(
    title: str,
    game: str = "",
    excerpt: str = "",
    hud_events: list[dict[str, Any]] | None = None,
    clip_type: str = "",
) -> dict[str, Any]:
    """Evalúa un título de 0 a 100 con el marco vidIQ (Front-loading, <=60 chars, Curiosity Gap, SEO, no texto crudo)."""
    t = str(title or "").strip()
    t_norm = _norm(t)
    g_norm = _norm(game)
    issues: list[str] = []
    score = 12  # base mínima

    # 1. Longitud móvil / Shorts (< 60 chars sin truncar)
    n_len = len(t)
    if 24 <= n_len <= 58:
        score += 24
    elif 59 <= n_len <= 64:
        score += 14
        issues.append("cerca del límite de 60 caracteres")
    elif n_len > 64:
        score += 2
        issues.append("excede 60 caracteres (se corta en móvil)")
    else:
        score += 6
        issues.append("título demasiado corto o genérico")

    # 2. Front-loading: palabra clave o gancho en los primeros 30 caracteres
    head = t_norm[:30]
    hud_kws: list[str] = []
    for ev in (hud_events or []):
        et = str(ev.get("type") or "")
        if et == "fps_ace":
            hud_kws.extend(["ace", "1v5"])
        elif et == "fps_clutch":
            hud_kws.extend(["clutch", "1v"])
        elif et == "minecraft_low_hp":
            hud_kws.extend(["corazones", "hardcore", "vida"])
        elif et in ("rust_low_hp", "scum_low_hp"):
            hud_kws.extend(["vida", "%", "bcu"])
        elif et in ("br_victory", "br_wipe_kill"):
            hud_kws.extend(["victoria", "chicken dinner", "squad", "equipo"])

    front_anchors = [p for p in _POWER_TRIGGERS] + hud_kws + ([g_norm.split()[0]] if g_norm and g_norm != "videojuego" else [])
    if any(k and k in head for k in front_anchors):
        score += 22
    else:
        issues.append("sin gancho o keyword al inicio (front-loading)")

    # 3. Curiosity Gap y gatillos emocionales / contraste numérico
    power_hits = sum(1 for p in _POWER_TRIGGERS if p in t_norm)
    if power_hits >= 2:
        score += 24
    elif power_hits == 1:
        score += 17
    else:
        issues.append("falta brecha de curiosidad o contraste")

    # 4. Anclaje SEO (juego o tipo de jugada identificable)
    has_game = bool(g_norm and g_norm != "videojuego" and any(part in t_norm for part in g_norm.split() if len(part) >= 3))
    has_hud_kw = any(k in t_norm for k in hud_kws)
    has_type_kw = bool(clip_type and _norm(clip_type) in t_norm)
    if has_game and (has_hud_kw or has_type_kw or ":" in t or "?" in t):
        score += 18
    elif has_game or has_hud_kw:
        score += 13
    else:
        issues.append("falta keyword de búsqueda (juego/evento)")

    # 5. Penalización anti-transcripción cruda / relleno conversacional
    if any(t_norm.startswith(fp) for fp in _FILLER_STARTS):
        score -= 28
        issues.append("empieza con muletilla conversacional")
    if t.endswith("...") and n_len < 42:
        score -= 18
        issues.append("corte abrupto de frase transcrita")
    if re.search(r"\b(de|en|que|con|para|pero)\.\.\.$", t_norm):
        score -= 18
        issues.append("frase incompleta")
    if excerpt and len(excerpt) >= 24 and _token_overlap_ratio(t, excerpt) >= 0.80 and not has_game and not hud_kws:
        score -= 22
        issues.append("copia literal de transcripción sin reescritura editorial")

    final_score = max(1, min(100, int(round(score))))
    return {
        "score": final_score,
        "length": n_len,
        "issues": issues,
        "passes_vidiq": final_score >= 75,
    }


def _extract_entities(excerpt: str, story_context: dict[str, Any] | None) -> tuple[str, str]:
    low = _norm(excerpt)
    for pat, phrase, short_kw in _ENTITY_PATTERNS:
        if re.search(pat, low):
            return phrase, short_kw
    ctx_kws = (story_context or {}).get("context_keywords") or []
    for kw in ctx_kws:
        k_clean = str(kw).strip()
        if len(k_clean) >= 4 and k_clean.lower() in low and k_clean.lower() not in ("clip", "video", "juego", "partida"):
            return f"esto con {k_clean}", k_clean.title()
    return "esta jugada límite", "Jugada Límite"


def _clean_game_label(story_context: dict[str, Any] | None) -> tuple[str, str]:
    ctx = story_context or {}
    game = str(ctx.get("game") or "").strip()
    if not game or game.lower() in ("videojuego", "otro", "gameplay", "auto"):
        game = "este juego"
    if game == "CS:GO / CS2":
        short_g = "CS2"
    elif game == "Apex Legends":
        short_g = "Apex"
    else:
        short_g = game
    mode = str(ctx.get("mode") or "").strip()
    return game, short_g


def generate_vidiq_titles(
    excerpt: str,
    clip_type: str = "Reacción",
    tags: list[str] | None = None,
    story_context: dict[str, Any] | None = None,
    hud_events: list[dict[str, Any]] | None = None,
    llm_title: str = "",
    llm_alt_title: str = "",
    rank: int = 1,
) -> dict[str, Any]:
    """Genera títulos estilo vidIQ Vision (Outlier Curiosity Gap + Search SEO) con puntuación 0-100 y re-roll."""
    game_full, g = _clean_game_label(story_context)
    mode_low = _norm((story_context or {}).get("mode") or "")
    is_hardcore = "hardcore" in mode_low or "hardcore" in _norm(excerpt)
    entity_phrase, entity_short = _extract_entities(excerpt, story_context)
    ev_list = list(hud_events or [])
    ev_types = {str(e.get("type") or "") for e in ev_list}
    has_game = g != "este juego"
    g_label = g if has_game else "Esta Partida"
    in_game = f"en {g}" if has_game else "en la partida"
    g_prefix = f"{g}: " if has_game else ""
    g_word = f" {g}" if has_game else ""

    candidates: list[tuple[str, str]] = []  # (title, strategy)

    # Prioridad 1: Eventos críticos detectados en HUD / OCR (Minecraft, Rust, SCUM, Valorant/CS2, BR)
    if "fps_ace" in ev_types:
        candidates.extend([
            (f"{g_prefix}ACE Imposible eliminando a todo el equipo", "vidIQ Outlier + Evento"),
            (f"Nadie esperaba este ACE{g_word}...", "vidIQ Curiosity Gap"),
            (f"{g_prefix}ACE 1v5 que salvó toda la ronda", "vidIQ Search + SEO"),
        ])
    elif "fps_clutch" in ev_types:
        candidates.extend([
            (f"{g_prefix}CLUTCH Imposible con todo en contra", "vidIQ Outlier + Evento"),
            (f"Casi pierden la ronda hasta este CLUTCH{g_word}", "vidIQ Curiosity Gap"),
            (f"{g_prefix}Clutch Final: Remontada sin opciones", "vidIQ Search + SEO"),
        ])
    elif "minecraft_low_hp" in ev_types:
        hearts = next((int(e.get("hearts", 2)) for e in ev_list if e.get("type") == "minecraft_low_hp"), 2)
        hc_lbl = "Hardcore" if is_hardcore else "Minecraft"
        candidates.extend([
            (f"A {hearts} Corazones en {hc_lbl}: ¿Sobrevivimos?", "vidIQ Extreme Constraint"),
            (f"Minecraft {hc_lbl}: El error que casi termina todo", "vidIQ Error / FOMO"),
            (f"Sobreviví a {hearts} corazones con {entity_phrase}", "vidIQ Search + Stakes"),
        ])
    elif "rust_low_hp" in ev_types:
        hp = next((int(round(float(e.get("hp_pct", 0.2)) * 100)) for e in ev_list if e.get("type") == "rust_low_hp"), 18)
        candidates.extend([
            (f"Rust a {hp}% de Vida: El instante más tenso", "vidIQ Extreme Constraint"),
            (f"Casi pierdo todo el loot en Rust con {hp} HP", "vidIQ Curiosity Gap"),
            (f"Rust Raideo Límite: Cómo sobreviví a {hp} HP", "vidIQ Search + SEO"),
        ])
    elif "scum_low_hp" in ev_types:
        candidates.extend([
            (f"SCUM Vida Crítica: A un paso de perder todo", "vidIQ Extreme Constraint"),
            (f"Casi muero en {entity_phrase} de SCUM sin curas", "vidIQ Curiosity Gap"),
            (f"SCUM Supervivencia Extrema: Límite en círculo BCU", "vidIQ Search + SEO"),
        ])
    elif "br_victory" in ev_types:
        candidates.extend([
            (f"{g_prefix}Victoria Imposible en el último segundo", "vidIQ Outlier + Victory"),
            (f"Nadie creía esta Victoria {in_game}...", "vidIQ Curiosity Gap"),
            (f"{g_prefix}Victoria: La jugada final que decidió todo", "vidIQ Search + SEO"),
        ])
    elif "br_wipe_kill" in ev_types:
        candidates.extend([
            (f"{g_prefix}Borró a toda la squad en segundos", "vidIQ Outlier + Wipe"),
            (f"Creyeron ganar, hasta este wipe {in_game}", "vidIQ Curiosity Gap"),
            (f"{g_prefix}Squad Eliminada: Así se ganó la pelea", "vidIQ Search + SEO"),
        ])

    # Prioridad 2: Fórmulas psicológicas vidIQ según clip_type y entidades reales (sin copiar transcripción cruda)
    ct = str(clip_type or "Reacción")
    if ct == "Clutch":
        candidates.extend([
            (f"{g_prefix}Clutch Imposible con {entity_phrase}", "vidIQ Extreme Constraint"),
            (f"Nadie daba un peso por esta jugada {in_game}", "vidIQ Micro-Cliffhanger"),
            (f"{g_prefix}{entity_short}: Cómo dar la vuelta al límite", "vidIQ Search + SEO"),
        ])
    elif ct == "Fail":
        candidates.extend([
            (f"El peor error {in_game} por culpa de {entity_phrase}", "vidIQ Error / FOMO"),
            (f"Nunca hagas esto {in_game}: Acabó en desastre", "vidIQ Forbidden Warning"),
            (f"{g_prefix}Fail Épico: Todo salió mal en 5 segundos", "vidIQ Search + SEO"),
        ])
    elif ct == "Troleo":
        candidates.extend([
            (f"El troleo {in_game} que nadie vio venir", "vidIQ Micro-Cliffhanger"),
            (f"Confiaron en él {in_game} y pasó esto...", "vidIQ Curiosity Gap"),
            (f"{g_prefix}Troleo con {entity_short}: Reacción real", "vidIQ Search + SEO"),
        ])
    elif ct == "Bug":
        candidates.extend([
            (f"Este bug {in_game} rompió toda la partida", "vidIQ Secret / Surprise"),
            (f"Nadie explica qué pasó con {entity_phrase} {in_game}", "vidIQ Curiosity Gap"),
            (f"{g_prefix}Glitch Raro: El fallo más absurdo", "vidIQ Search + SEO"),
        ])
    elif ct == "Secreto":
        candidates.extend([
            (f"Nadie conoce este truco con {entity_short} {in_game}", "vidIQ Secret / Exclusivity"),
            (f"El secreto oculto {in_game} que cambia todo", "vidIQ Curiosity Gap"),
            (f"{g_prefix}Secreto: Cómo aprovechar {entity_phrase}", "vidIQ Search + SEO"),
        ])
    elif ct == "Reto":
        hc_tag = "Hardcore" if is_hardcore else "al Límite"
        candidates.extend([
            (f"Reto {hc_tag} {in_game}: A un paso de fallar", "vidIQ Extreme Constraint"),
            (f"Un error con {entity_phrase} y adiós reto {in_game}", "vidIQ Error / Stakes"),
            (f"{g_prefix}Reto {hc_tag}: Así sobrevivimos", "vidIQ Search + SEO"),
        ])
    elif ct == "Rage":
        candidates.extend([
            (f"Esto {in_game} saca de quicio a cualquiera", "vidIQ Emotional Hook"),
            (f"Por culpa de {entity_phrase} casi rompe todo {in_game}", "vidIQ Curiosity Gap"),
            (f"{g_prefix}Momento Crítico: El colapso más real", "vidIQ Search + SEO"),
        ])
    else:
        candidates.extend([
            (f"El segundo exacto que cambió todo {in_game}", "vidIQ Micro-Cliffhanger"),
            (f"Nadie esperaba esto con {entity_phrase} {in_game}", "vidIQ Curiosity Gap"),
            (f"{g_prefix}{entity_short}: La jugada que todos piden", "vidIQ Search + SEO"),
        ])

    # Evaluar heurísticos vidIQ
    scored: list[tuple[int, str, str, dict[str, Any]]] = []
    for cand_txt, strat in candidates:
        c_clean = _clamp_title(cand_txt)
        ev = score_vidiq_title(c_clean, game=game_full, excerpt=excerpt, hud_events=ev_list, clip_type=ct)
        scored.append((ev["score"], c_clean, strat, ev))

    scored.sort(key=lambda x: (x[0], 1 if "Search" not in x[2] else 0), reverse=True)
    seen: set[str] = set()
    unique_scored: list[tuple[int, str, str, dict[str, Any]]] = []
    for sc, txt, strat, ev in scored:
        nk = _norm(txt)
        if not nk or nk in seen:
            continue
        seen.add(nk)
        unique_scored.append((sc, txt, strat, ev))

    best_sc, best_title, best_strat, best_meta = unique_scored[0]

    # Si hay título del LLM, conservarlo si cumple calidad vidIQ (sin copiar transcripción cruda)
    if llm_title:
        c_llm = _clamp_title(llm_title)
        ev_llm = score_vidiq_title(c_llm, game=game_full, excerpt=excerpt, hud_events=ev_list, clip_type=ct)
        is_raw_copy = _token_overlap_ratio(c_llm, excerpt) >= 0.72 and not ev_list
        if is_raw_copy:
            ev_llm["score"] = max(1, ev_llm["score"] - 16)
        if not is_raw_copy and (ev_llm["score"] >= 70 or ev_llm["score"] >= best_sc - 8):
            best_sc = ev_llm["score"]
            best_title = c_llm
            best_strat = "vidIQ AI + LLM"
            best_meta = ev_llm

    # Para alt_title: respetar llm_alt_title si es válido y distinto, si no elegir variante SEO/alternativa vidIQ
    alt_title = ""
    alt_score = 0
    if llm_alt_title:
        c_alt = _clamp_title(llm_alt_title)
        if _norm(c_alt) != _norm(best_title):
            ev_alt = score_vidiq_title(c_alt, game=game_full, excerpt=excerpt, hud_events=ev_list, clip_type=ct)
            if ev_alt["score"] >= 58:
                alt_title = c_alt
                alt_score = ev_alt["score"]

    if not alt_title:
        alt_pick = next(
            (item for item in unique_scored if _norm(item[1]) != _norm(best_title) and "Search" in item[2]),
            next((item for item in unique_scored if _norm(item[1]) != _norm(best_title)), unique_scored[0]),
        )
        alt_title = alt_pick[1]
        alt_score = alt_pick[0]

    return {
        "title": best_title,
        "alt_title": alt_title,
        "title_score": best_sc,
        "alt_title_score": alt_score,
        "title_strategy": best_strat,
        "title_issues": best_meta["issues"],
    }
