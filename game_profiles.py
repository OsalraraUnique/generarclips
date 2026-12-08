import json
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
CUSTOM_PROFILES_FILE = BASE_DIR / "game_profiles_custom.json"

# Frases / palabras clave que el jugador dice explícitamente cuando acaba de ocurrir un momento clip-eable
CLIP_TRIGGER_PHRASES: tuple[str, ...] = (
    "clip", "clipea", "clipéalo", "clipealo", "saca clip", "sacar clip",
    "haz clip", "hagan clip", "para clip", "momento clip",
    "lo grabaste", "grabaste eso", "estás grabando", "estas grabando",
    "dime que grabaste", "dime que lo grabaste", "quedó grabado", "quedo grabado",
    "guárdalo", "guardalo", "guarda eso", "guarda ese",
    "para tiktok", "para tik tok", "para youtube", "para shorts", "para el video",
    "esto va al video", "esto va para", "momento histórico", "momento historico",
    "momentazo", "no lo vas a creer", "nadie me va a creer",
    "viste eso", "¿viste eso", "qué acabo de hacer", "que acabo de hacer",
    "qué acaba de pasar", "que acaba de pasar", "cómo sobreviví", "como sobrevivi",
    "cómo me salvé", "como me salve", "ni yo me la creo", "de milagro", "por un pelo",
)

BUILTIN_GAME_PROFILES: dict[str, dict[str, Any]] = {
    "minecraft_hardcore": {
        "id": "minecraft_hardcore",
        "label": "Minecraft · Survival Hardcore (1 vida)",
        "game": "Minecraft",
        "genre": "Survival",
        "mode": "Survival Hardcore (1 sola vida)",
        "rules_summary": (
            "Minecraft Survival Hardcore: dificultad bloqueada en Difícil y 1 sola vida; si el jugador muere "
            "el mundo termina permanentemente (sin respawn). Llevar un Tótem de la Inmortalidad en la off-hand "
            "salva de daño mortal (excepto caer al Vacío del End). Jerga y momentos críticos: activar tótem, "
            "quedar a medio corazón, MLG water bucket, Nether/Bastión, Wither, Warden, Stronghold y Ender Dragon."
        ),
        "title_hints": ["Hardcore", "1 Vida", "Tótem", "End", "Dragona"],
        "detect_keywords": (
            "hardcore", "una sola vida", "1 sola vida", "1 vida", "vida compartida",
            "compartimos vida", "compartiendo vida", "muere el mundo", "sin respawn",
            "tótem", "totem", "inmortalidad", "off-hand",
        ),
        "jargon_keywords": (
            "minecraft", "hardcore", "tótem", "totem", "inmortalidad", "medio corazón",
            "corazones", "mlg", "water bucket", "cubeta de agua", "elytra", "élitros",
            "end", "el end", "dragona", "ender dragon", "ender pearl", "perla de ender",
            "ojo de ender", "stronghold", "vacío", "vacio", "void", "nether", "bastión",
            "bastion", "fortaleza", "blaze", "piglin", "wither", "warden", "sculk",
            "creeper", "diamante", "netherite", "pico", "shulker", "evoker", "raid",
            "bedrock", "datapack", "sacrificio", "off-hand",
        ),
        "high_stakes_terms": (
            "tótem", "totem", "medio corazón", "vacío", "vacio", "void", "dragona",
            "ender dragon", "mlg", "hardcore", "1 vida", "morimos", "se acabó el mundo",
            "vida compartida", "warden", "wither", "lava",
        ),
    },
    "minecraft_survival": {
        "id": "minecraft_survival",
        "label": "Minecraft · Survival (Solo / Multiplayer)",
        "game": "Minecraft",
        "genre": "Survival",
        "mode": "Survival Clásico / Multiplayer",
        "rules_summary": (
            "Minecraft Survival en solitario o servidor multiplayer (SMP): al morir el jugador respawnea en su cama "
            "o spawn, con riesgo de perder el inventario/loot si no regresa a tiempo. Jerga y momentos clave: "
            "granjas técnicas (iron/gold/enderman farm), Nether Hubs con botes de hielo, End Busting (Shulker Box y Elytras), "
            "tradeos con aldeanos, construcciones, troleos en servidor y batallas contra Wither, Warden o Dragona."
        ),
        "title_hints": ["Survival", "SMP", "Loot", "Granja", "End"],
        "detect_keywords": (
            "minecraft", "survival", "servidor", "smp", "multiplayer", "respawn", "cama",
            "aldeano", "villager", "redstone", "granja", "crafteo", "netherite",
        ),
        "jargon_keywords": (
            "minecraft", "survival", "servidor", "smp", "multiplayer", "respawn", "cama",
            "loot", "granja", "farm", "aldeano", "villager", "tradeo", "nether hub",
            "ice boat", "end city", "shulker", "elytra", "élitros", "encantamiento",
            "mesa de crafteo", "redstone", "netherite", "diamante", "wither", "warden",
            "dragona", "creeper", "raideo", "troleo", "base", "portal", "nether", "end",
        ),
        "high_stakes_terms": (
            "perdí todo", "desapareció", "loot", "diamante", "netherite", "elytra",
            "dragona", "wither", "warden", "troleo", "explotó la base",
        ),
    },
    "shooter_battle_royale": {
        "id": "shooter_battle_royale",
        "label": "Battle Royale (Fortnite / Warzone / Apex)",
        "game": "Battle Royale",
        "genre": "Shooter Battle Royale",
        "mode": "Battle Royale (Solo / Dúos / Tríos / Squads)",
        "rules_summary": (
            "Shooter Battle Royale (Fortnite, Call of Duty: Warzone, Apex Legends): partidas de hasta ~25-30 minutos "
            "en mapa cerrado hasta quedar el último jugador o escuadrón (hasta 4). Se cae sin equipamiento (drop), "
            "se lootea armas/escudos/placas y se rota constantemente hacia la zona segura porque la tormenta/gas/anillo "
            "inflige daño continuo. Segundas oportunidades: Gulag y Buy Station (Warzone), Tarjeta/Furgoneta de Reinicio "
            "(Fortnite) o Banner/Respawn Beacon (Apex). Clímax: últimos círculos, 1vSquad y victoria."
        ),
        "title_hints": ["Battle Royale", "Último Círculo", "Gulag", "Victoria"],
        "detect_keywords": (
            "fortnite", "warzone", "apex", "apex legends", "battle royale", "tormenta",
            "anillo", "gulag", "furgoneta", "reboot", "resurgimiento", "victoria magistral",
            "victory royale", "zona segura", "placas", "armamento", "loadout",
        ),
        "jargon_keywords": (
            "fortnite", "warzone", "apex", "apex legends", "battle royale", "drop",
            "caída", "caemos", "loot", "cofre", "tormenta", "storm", "anillo", "ring",
            "gas", "zona segura", "círculo", "circulo", "rotación", "rotar", "gulag",
            "buy station", "tienda", "buyback", "redeploy", "loadout", "armamento",
            "placas", "armor", "escudo", "minis", "botiquín", "reboot", "tarjeta",
            "furgoneta", "banner", "death box", "respawn beacon", "self revive",
            "uav", "contrato", "medallón", "corona", "victoria magistral", "victory royale",
            "zero build", "cero construcción", "construir", "edit", "high ground",
            "third party", "knock", "abatido", "rematar", "a una bala", "squad",
        ),
        "high_stakes_terms": (
            "último círculo", "ultimo circulo", "victoria magistral", "victory royale",
            "campeón", "corona", "gulag", "reboot", "furgoneta", "respawn", "tormenta",
            "gas", "anillo", "third party", "a una bala", "1v", "clutch",
        ),
    },
    "shooter_tactical_5v5": {
        "id": "shooter_tactical_5v5",
        "label": "Duelo por Equipos 5v5 (Valorant / CS2 / CSGO)",
        "game": "Shooter Táctico 5v5",
        "genre": "Shooter Competitivo / Duelo por Equipos",
        "mode": "5v5 Plantar / Desactivar (Casual o Competitivo)",
        "rules_summary": (
            "Shooter táctico competitivo/casual 5v5 por rondas (CSGO/CS2 o Valorant): equipos de 5 atacantes vs 5 defensores "
            "que cambian de rol en el medio tiempo (halftime, ronda 12; gana quien llega a 13 o en overtime). "
            "Atacantes deben plantar la bomba (C4 en CSGO/CS2, Spike en Valorant) en Site A/B; defensores deben impedirlo o "
            "desactivar (defuse/retake). Economía por rondas (eco, force buy, full buy). Jugadas top: Clutches 1vX, "
            "Aces (5 kills), fake plant, ninja defuse, entry frag y one-taps."
        ),
        "title_hints": ["5v5", "Clutch", "Ace", "Spike / C4", "Defuse"],
        "detect_keywords": (
            "valorant", "csgo", "cs2", "counter strike", "counter-strike", "spike", "c4",
            "defuse", "desactivar", "site a", "site b", "plantar", "medio tiempo",
            "halftime", "ronda eco", "force buy", "full buy", "5v5",
        ),
        "jargon_keywords": (
            "valorant", "csgo", "cs2", "counter strike", "counter-strike", "5v5",
            "spike", "c4", "bomba", "plantar", "plant", "fake plant", "defuse",
            "desactivar", "ninja defuse", "kit", "site a", "site b", "site", "mid",
            "heaven", "hell", "clutch", "ace", "eco", "save", "force buy", "full buy",
            "thrifty", "ronda", "medio tiempo", "halftime", "cambio de lado", "overtime",
            "prórroga", "match point", "retake", "entry", "first blood", "lurker",
            "flash", "humo", "smoke", "molly", "molotov", "utilidad", "vandal",
            "phantom", "operator", "ak47", "ak-47", "awp", "m4", "one tap", "headshot",
            "peek", "ulti", "definitiva", "radiant", "inmortal", "ascendente", "global",
        ),
        "high_stakes_terms": (
            "clutch", "ace", "ninja defuse", "defuse", "spike", "c4", "match point",
            "overtime", "1v3", "1v4", "1v5", "one tap", "ronda final", "retake",
        ),
    },
    "scum_survival": {
        "id": "scum_survival",
        "label": "SCUM · Survival Táctico",
        "game": "SCUM",
        "genre": "Survival",
        "mode": "Survival Táctico (Búnkers & Raideos)",
        "rules_summary": (
            "SCUM: supervivencia táctica realista con metabolismo, fama y búnkers custodiados por Mechas y Marionetas. "
            "Momentos clave: infiltración de búnkers, ganzuado (lockpicking), PvP tenso, raideo de bases, airdrops y escapes."
        ),
        "title_hints": ["SCUM", "Búnker", "Raideo", "Mecha"],
        "detect_keywords": ("scum", "bunker", "búnker", "mecha", "marioneta", "ganzúa", "lockpick"),
        "jargon_keywords": (
            "scum", "bunker", "búnker", "mecha", "marioneta", "puppet", "lockpick",
            "ganzúa", "ganzua", "raideo", "trader", "sector", "airdrop", "fama",
            "metabolismo", "loot", "c4", "sniper", "emboscada",
        ),
        "high_stakes_terms": ("mecha", "búnker", "bunker", "lockpick", "raideo", "airdrop", "emboscada"),
    },
    "palworld_survival": {
        "id": "palworld_survival",
        "label": "Palworld · Survival & Pals",
        "game": "Palworld",
        "genre": "Survival",
        "mode": "Survival / Captura y Jefes de Torre",
        "rules_summary": (
            "Palworld: supervivencia, construcción de base automatizada y captura de Pals con Esferas. "
            "Momentos clave: captura al límite de Pals Alpha/Legendarios, Jefes de Torre, asaltos e incubación."
        ),
        "title_hints": ["Palworld", "Pal Legendario", "Jefe de Torre"],
        "detect_keywords": ("palworld", "pal sphere", "jefe de torre", "pals", "incubadora"),
        "jargon_keywords": (
            "palworld", "pal", "pals", "esfera", "pal sphere", "jefe de torre",
            "alpha", "legendario", "incubadora", "huevo", "montura", "base",
            "asalto", "sindicato", "capturar",
        ),
        "high_stakes_terms": ("legendario", "jefe de torre", "alpha", "capturé", "esfera"),
    },
    "tutorial_gaming": {
        "id": "tutorial_gaming",
        "label": "Tutorial / Guía Paso a Paso (Granjas, Crafteos, Tips)",
        "game": "Videojuego (Tutorial)",
        "genre": "Tutorial / Guía",
        "mode": "Guía Paso a Paso",
        "rules_summary": (
            "Tutorial o guía técnica (ej. granja de aldeanos en Minecraft, configuración, trucos o build). "
            "Estructura ideal: Hook inicial mostrando brevemente el resultado/clímax ('por último haremos esto para concluir...') "
            "seguido del título/promesa ('Así es como se construye...'), pasos claros con tarjetas Smart Overlay e hitos visuales."
        ),
        "title_hints": ["Tutorial", "Paso a Paso", "Guía", "Cómo Hacer"],
        "detect_keywords": (
            "tutorial", "cómo hacer", "como hacer", "cómo construir", "como construir",
            "granja", "guía", "guia", "paso a paso", "primer paso", "por último", "por ultimo",
            "para concluir", "materiales", "necesitamos", "truco", "consejo", "tip",
        ),
        "jargon_keywords": (
            "primero", "segundo", "después", "despues", "luego", "ahora", "siguiente",
            "por último", "por ultimo", "para concluir", "terminar", "listo", "funciona",
            "materiales", "bloques", "cofre", "tolva", "aldeano", "pistón", "redstone",
            "granja", "explicar", "truco", "paso", "configuración",
        ),
        "high_stakes_terms": (
            "por último", "por ultimo", "para concluir", "resultado", "funciona",
            "automática", "automatica", "eficiente", "cuidado", "error", "secreto",
        ),
    },
}


def load_game_profiles() -> dict[str, dict[str, Any]]:
    """Carga perfiles de juego integrados + personalizaciones guardadas localmente."""
    profiles = {k: dict(v) for k, v in BUILTIN_GAME_PROFILES.items()}
    if CUSTOM_PROFILES_FILE.exists():
        try:
            loaded = json.loads(CUSTOM_PROFILES_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                for pid, pdata in loaded.items():
                    if isinstance(pdata, dict) and pdata.get("label"):
                        base = dict(profiles.get(pid) or {})
                        base.update(pdata)
                        base["id"] = str(pid)
                        profiles[str(pid)] = base
        except Exception:
            pass
    return profiles


def save_game_profile(profile_data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Guarda o actualiza un perfil personalizado de modo de juego."""
    pid = "".join(c for c in str(profile_data.get("id") or "").lower() if c.isalnum() or c == "_")
    if not pid:
        raise ValueError("ID de perfil de juego inválido.")
    existing_custom: dict[str, Any] = {}
    if CUSTOM_PROFILES_FILE.exists():
        try:
            loaded = json.loads(CUSTOM_PROFILES_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                existing_custom = loaded
        except Exception:
            existing_custom = {}

    entry = {
        "id": pid,
        "label": str(profile_data.get("label") or pid).strip(),
        "game": str(profile_data.get("game") or "Videojuego").strip(),
        "genre": str(profile_data.get("genre") or "Gameplay").strip(),
        "mode": str(profile_data.get("mode") or "Partida / Reto").strip(),
        "rules_summary": str(profile_data.get("rules_summary") or "").strip(),
        "jargon_keywords": list(profile_data.get("jargon_keywords") or []),
        "high_stakes_terms": list(profile_data.get("high_stakes_terms") or []),
    }
    existing_custom[pid] = entry
    CUSTOM_PROFILES_FILE.write_text(json.dumps(existing_custom, indent=2, ensure_ascii=False), encoding="utf-8")
    return load_game_profiles()


def _refine_specific_title(profile: dict[str, Any], low: str) -> tuple[str, str]:
    """Refina el nombre específico del juego dentro de categorías compartidas (BR o 5v5)."""
    pid = profile.get("id", "")
    game = str(profile.get("game") or "Videojuego")
    mode = str(profile.get("mode") or "Gameplay")

    if pid == "shooter_battle_royale":
        if any(k in low for k in ("fortnite", "victoria magistral", "furgoneta", "cero construcción", "zero build")):
            game = "Fortnite"
        elif any(k in low for k in ("warzone", "gulag", "placas", "buy station", "resurgimiento", "rebirth")):
            game = "Warzone"
        elif any(k in low for k in ("apex", "apex legends", "death box", "respawn beacon")):
            game = "Apex Legends"
    elif pid == "shooter_tactical_5v5":
        if any(k in low for k in ("valorant", "spike", "vandal", "phantom", "radiant", "inmortal")):
            game = "Valorant"
        elif any(k in low for k in ("csgo", "cs2", "counter strike", "counter-strike", "c4", "ak-47", "ak47", "awp")):
            game = "CS:GO / CS2"

    if pid.startswith("minecraft") and any(k in low for k in ("vida compartida", "compartiendo vida", "compartimos vida")):
        mode = f"{mode} · Vida Compartida"
    elif any(k in low for k in ("dúo", "duo", "con mi compañero")) and "Dúo" not in mode:
        mode = f"{mode} (Dúo)"

    return game, mode


def detect_game_profile(text_blob: str, preferred_profile_id: str = "auto") -> dict[str, Any]:
    """Selecciona o detecta el perfil de juego/modalidad almacenado que mejor describe el video."""
    profiles = load_game_profiles()
    low = (text_blob or "").lower()
    pref = str(preferred_profile_id or "auto").strip()

    chosen: dict[str, Any] | None = None
    confidence = 0
    if pref and pref != "auto" and pref in profiles:
        chosen = dict(profiles[pref])
        confidence = 100
    else:
        best_score = 0
        for pid, prof in profiles.items():
            score = 0
            # Ponderar señales diferenciadoras del modo + jerga propia
            for kw in prof.get("detect_keywords") or ():
                if kw and kw in low:
                    score += 5
            for kw in prof.get("jargon_keywords") or ():
                if kw and kw in low:
                    score += 2
            for kw in prof.get("high_stakes_terms") or ():
                if kw and kw in low:
                    score += 3
            # Desempate explícito Minecraft Hardcore vs Survival
            if pid == "minecraft_hardcore" and "minecraft" in low and any(
                hk in low for hk in ("hardcore", "1 vida", "una vida", "tótem", "totem", "vida compartida")
            ):
                score += 12
            if score > best_score:
                best_score = score
                chosen = dict(prof)
                confidence = min(99, best_score * 4)

    if not chosen:
        return {
            "profile_id": "generic",
            "label": "Gameplay General",
            "game": "Videojuego",
            "genre": "Gameplay",
            "mode": "Reto / Partida",
            "rules_summary": "Sesión de gameplay con retos, acción multijugador, sustos, fails y momentos clave.",
            "jargon_keywords": [],
            "high_stakes_terms": [],
            "confidence": 0,
        }

    game_name, mode_name = _refine_specific_title(chosen, low)
    return {
        "profile_id": chosen["id"],
        "label": chosen.get("label", game_name),
        "game": game_name,
        "genre": chosen.get("genre", "Gameplay"),
        "mode": mode_name,
        "rules_summary": chosen.get("rules_summary", ""),
        "jargon_keywords": list(chosen.get("jargon_keywords") or []),
        "high_stakes_terms": list(chosen.get("high_stakes_terms") or []),
        "confidence": confidence,
    }
