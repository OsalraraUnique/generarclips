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

# Frases típicas mientras el creador charla en pantalla inicial, menú, lobby o carga (sin gameplay activo)
NON_GAMEPLAY_PHRASES: tuple[str, ...] = (
    "pantalla de carga", "cargando", "está cargando", "esta cargando", "en lo que carga",
    "mientras carga", "generando mundo", "cargando terreno", "loading screen",
    "compilando shaders", "actualizando shaders", "conectando al servidor",
    "entrando al servidor", "entrando al server", "en el lobby", "estamos en lobby",
    "buscando partida", "buscando match", "searching for match", "emparejando",
    "en cola", "cola de espera", "matchmaking", "esperando jugadores",
    "pantalla inicial", "menú principal", "menu principal", "ajustando opciones",
    "configurando el juego", "dale listo", "ponle listo", "pónganse listo", "píquenle listo",
    "piquenle listo", "hola chat", "qué tal chat", "que tal chat", "buenas chat",
    "saludos al chat", "gracias por el sub", "gracias por la suscripción", "gracias por suscribirte",
    "gracias por el follow", "gracias por seguirme", "dejen su like", "selección de agente",
    "elige agente", "fijen agente", "lock in",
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
        "loading_lobby_screens": (
            "Minecraft (Java 1.21+ / Bedrock): pantalla inicial con panorama difuminado rotativo y botones centrados "
            "(Unjugador/Multijugador/Realms/Opciones); pantalla de carga con fondo de tierra (dirt) o panorama oscuro, "
            "cuadrícula animada de chunks ('Cargando terreno / Generando mundo') o barra de progreso. Sin hotbar de 9 slots, corazones ni mano."
        ),
        "hud_danger_spec": {
            "type": "minecraft_hearts",
            "roi": [0.27, 0.80, 0.50, 0.94],
            "low_hearts_max": 2,
            "desc": "Barra de 10 corazones rojos sobre la hotbar (centro-inferior izquierda); <= 2 corazones rojos indica peligro crítico.",
        },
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
        "loading_lobby_screens": (
            "Minecraft (Java 1.21+ / Bedrock): menú principal sobre panorama borroso con botones centrales, "
            "lista de servidores o carga 'Cargando terreno / Conectando al servidor' con cuadrícula de chunks; ausentes corazones, comida y hotbar."
        ),
        "hud_danger_spec": {
            "type": "minecraft_hearts",
            "roi": [0.27, 0.80, 0.50, 0.94],
            "low_hearts_max": 2,
            "desc": "Barra de 10 corazones rojos sobre la hotbar (centro-inferior izquierda); <= 2 corazones rojos indica peligro crítico.",
        },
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
        "label": "Battle Royale (Fortnite / PUBG / Warzone / Apex)",
        "game": "Battle Royale",
        "genre": "Shooter Battle Royale",
        "mode": "Battle Royale (Solo / Dúos / Tríos / Squads)",
        "rules_summary": (
            "Orden de prioridad Battle Royale (Meta 2026): "
            "1) Fortnite (Cap. 7 / Zero Build / Reload / Ballistic 5v5 / Blitz): partidas con mapas Suroeste, Sprites pasivos, "
            "consolas hackeables, wing suits, furgonetas de reinicio conducibles, jefes con armas míticas/medallones y Reload con loot progresivo y caída a 1 HP en Zero Build. "
            "2) PUBG (Parches 41.x): Terreno Destructible en Erangel (incluido Ranked), Rondo, Taego y Miramar usando Pico (Pickaxe)/C4/Mortero/Panzerfaust para cavar trincheras, "
            "Blue Chip Towers (revivir antes de Fase 6 o canjear 4 Blue Chips enemigos por suministro), y Chicken Dinner. "
            "3) Call of Duty: Warzone (Integración Black Ops 7): Omnimovement 360° (sprint/slide/dive), mapas Haven's Hollow, Verdansk renovado y Rebirth Island, "
            "Resurgence Ranked, Win Streaks, Gulag, Loadouts y Buy Stations. "
            "4) Apex Legends (Temporada 31 Cipher): Crypto rework (dron 25s + EMP instantáneo), Akimbo Wingman, Strongholds (bóvedas disputadas), "
            "Evo Upgrades/Perks, Legend Bans en Diamante+, modo rápido Wildcard (30 jugadores) y Mixtape."
        ),
        "title_hints": ["Victory Royale", "Chicken Dinner", "Warzone Victory", "Apex Champions", "Último Círculo"],
        "loading_lobby_screens": (
            "Fortnite (Cap. 7 / 2026): personaje en plataforma de lobby con barra superior (Jugar/Pases/Taquilla/Tienda/Misiones), "
            "filas Descubrir, cheat-codes de lobby o botón 'Jugar/Listo/Emparejando'; pantalla de carga fullscreen con tips sin HUD ni minimapa. "
            "PUBG (2026): lobby gris minimalista con escuadrón posando, Survivor Pass, botón 'Jugar/Emparejando' o pantalla táctica de carga de Erangel/Rondo/Taego sin silueta de chaleco/casco ni minimapa. "
            "Warzone (BO7 2026): menú CoD HQ con operador caminando en bucle, 'Buscando partida / Searching for match' o pantalla de carga de Verdansk/Rebirth Island/Haven's Hollow sin placas ni minimapa. "
            "Apex Legends (Season 31 Cipher 2026): lobby con trío de leyendas, pestaña Ranked o pantalla Champion/Matchmaking previa al salto sin HUD de armas."
        ),
        "banner_ocr_spec": {
            "victory_phrases": (
                "victory royale", "victoria magistral", "victoria campal", "crowned victory royale",
                "victoria magistral con corona", "infinite victory", "infinite royale", "victoria infinita",
                "infinito campal", "reload victory", "blitz victory", "ballistic victory",
                "warzone victory", "resurgence victory", "victoria en warzone", "win streak",
                "winner winner chicken dinner", "chicken dinner", "pollo para cenar", "ganador ganador",
                "winner", "apex champions", "you are the champion", "victoria", "campeon",
            ),
            "elimination_phrases": (
                "equipo eliminado", "equipo enemigo eliminado", "squad wiped", "team wiped",
                "equipo abatido", "patrulla eliminada", "escuadron eliminado", "squad eliminated",
                "derribo a", "downed", "elimino a", "eliminated", "knocked out", "abatio a",
                "corona de la victoria", "victory crown", "racha", "infinite run", "kill leader",
            ),
            "banner_roi": [0.18, 0.08, 0.82, 0.52],
            "feed_rois": [[0.00, 0.54, 0.52, 0.92], [0.50, 0.02, 0.99, 0.34]],
        },
        "detect_keywords": (
            "fortnite", "reload", "ballistic", "blitz", "zero build", "cero construcción",
            "pubg", "battlegrounds", "chicken dinner", "erangel", "blue chip", "pickaxe", "terreno destructible",
            "warzone", "haven's hollow", "havens hollow", "verdansk", "rebirth", "omnimovement", "resurgimiento", "gulag",
            "apex", "apex legends", "cipher", "akimbo wingman", "stronghold", "evo", "wildcard",
            "battle royale", "tormenta", "zona azul", "anillo", "victoria magistral", "victory royale",
        ),
        "jargon_keywords": (
            "fortnite", "reload", "ballistic", "blitz", "sprite", "sprites", "wing suit", "medallón", "corona",
            "consola hackeable", "furgoneta", "reboot", "tarjeta", "zero build", "cero construcción", "construir", "edit", "high ground",
            "victoria magistral", "victory royale", "1 hp",
            "pubg", "battlegrounds", "chicken dinner", "blue chip", "pickaxe", "pico", "panzerfaust", "mortero",
            "terreno destructible", "trinchera", "erangel", "rondo", "taego", "miramar", "pochinki", "casco nivel 3", "chaleco",
            "warzone", "omnimovement", "haven's hollow", "verdansk", "rebirth", "resurgimiento", "gulag", "buy station",
            "loadout", "armamento", "placas", "uav", "maddox", "win streak", "self revive",
            "apex", "apex legends", "crypto", "dron", "emp", "akimbo wingman", "stronghold", "evo", "perk",
            "wildcard", "mixtape", "legend ban", "kill leader", "respawn beacon", "death box",
            "tormenta", "zona azul", "anillo", "gas", "zona segura", "último círculo", "third party", "knock", "abatido", "squad",
        ),
        "high_stakes_terms": (
            "victoria magistral", "victory royale", "reload victory", "blitz victory", "crowned victory",
            "chicken dinner", "blue chip", "panzerfaust", "warzone victory", "resurgence victory", "win streak",
            "apex champions", "kill leader", "stronghold", "emp", "último círculo", "ultimo circulo",
            "furgoneta", "reboot", "gulag", "1 hp", "a una bala", "1v", "clutch", "third party",
        ),
    },
    "shooter_tactical_5v5": {
        "id": "shooter_tactical_5v5",
        "label": "Duelo por Equipos 5v5 (Valorant / CS:GO - CS2)",
        "game": "Shooter Táctico 5v5",
        "genre": "Shooter Competitivo / Duelo por Equipos",
        "mode": "5v5 Plantar / Desactivar (Competitivo / Premier / Casual)",
        "rules_summary": (
            "Orden de prioridad Táctico 5v5 (Meta 2026): "
            "1) Valorant (Parches 12.x/13.x): equipos 5v5 por rondas (mitad ronda 12, gana a 13 u overtime), "
            "Replay System en Career, pistola Bandit, rifle Warden, Agent Mastery, Breeze rework, agentes como Tejo/Vyse/Waylay/Harbor/Breach, "
            "modos Competitivo, Swiftplay, Gauntlet: Glitched y banners de asistencias/ACE/CLUTCH. "
            "2) CS:GO / CS2 (Premier Temporadas 4 y 5 2026): pool competitivo con Anubis, Cache y Cobblestone invernal, "
            "plantar/desactivar C4 con daño precomputado por sitio, movimiento subtick, paneles MVP con Music Kit, "
            "Ace Round MVP e iconos de kill feed (smoke kill, blind/flash, wallbang, no-scope)."
        ),
        "title_hints": ["Valorant", "CS2 Premier", "Clutch", "Ace", "Spike / C4", "Defuse"],
        "loading_lobby_screens": (
            "Valorant (UI 2026 Parches 12.x/13.x): nuevo Home Screen y Panel Social PC con tarjeta de cola "
            "(Competitivo / Swiftplay / Gauntlet), Selección de Agente con cuadrícula + 'Fijar / Lock In' o pantalla de carga con 10 tarjetas sin HUD. "
            "CS:GO / CS2 (Premier S4/S5 2026): lobby con operador al centro, fase pick-and-ban de mapas Premier (Anubis/Cache/Mirage/Inferno) "
            "o pantalla de carga de mapa con barra inferior."
        ),
        "banner_ocr_spec": {
            "victory_phrases": (
                "ace", "team ace", "ace de equipo", "clutch", "jugada clutch", "heroicidad",
                "flawless", "impecable", "thrifty", "ronda economica", "match point",
                "victory", "victoria", "mvp", "ace round", "1v2", "1v3", "1v4", "1v5", "1 contra",
            ),
            "elimination_phrases": (
                "6k", "penta", "spike desactivada", "spike defused", "bomb defused",
                "bomba desactivada", "elimino a", "killed", "noscope", "wallbang", "smoke kill",
            ),
            "banner_roi": [0.20, 0.08, 0.80, 0.50],
            "feed_rois": [[0.52, 0.02, 0.99, 0.34]],
        },
        "detect_keywords": (
            "valorant", "bandit", "warden", "tejo", "vyse", "waylay", "breeze", "gauntlet", "replay", "spike",
            "csgo", "cs2", "counter strike", "counter-strike", "premier", "anubis", "cache", "cobblestone", "c4", "subtick",
            "defuse", "desactivar", "site a", "site b", "plantar", "5v5",
        ),
        "jargon_keywords": (
            "valorant", "spike", "bandit", "warden", "vandal", "phantom", "operator", "tejo", "vyse", "waylay",
            "breach", "harbor", "sage", "breeze", "gauntlet", "swiftplay", "replay", "agent mastery", "radiant", "inmortal",
            "csgo", "cs2", "counter strike", "counter-strike", "premier", "anubis", "cache", "cobblestone", "c4", "bomba",
            "ak47", "ak-47", "awp", "m4", "subtick", "music kit", "wallbang", "noscope", "smoke kill",
            "5v5", "plantar", "plant", "fake plant", "defuse", "desactivar", "ninja defuse", "kit",
            "site a", "site b", "clutch", "ace", "team ace", "eco", "force buy", "full buy", "thrifty",
            "halftime", "overtime", "match point", "retake", "entry", "one tap", "headshot", "ulti",
        ),
        "high_stakes_terms": (
            "clutch", "ace", "team ace", "ninja defuse", "spike defused", "bomb defused", "defuse",
            "match point", "overtime", "1v3", "1v4", "1v5", "one tap", "wallbang", "noscope", "retake",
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
        "loading_lobby_screens": (
            "SCUM: menú principal distópico industrial TEC1 metálico/oscuro, pantalla de creación de personaje con sliders anatómicos y metabolismo, "
            "lista de servidores o pantalla oscura de carga con logs de conexión y tips TEC1, sin HUD metabólico BCU ni grid de inventario."
        ),
        "hud_danger_spec": {
            "type": "scum_blue_circle",
            "roi": [0.01, 0.75, 0.25, 0.99],
            "low_hp_pct": 0.35,
            "desc": "Círculo azul de vida BCU a la derecha del ícono de jugador en esquina inferior izquierda.",
        },
        "detect_keywords": ("scum", "bunker", "búnker", "mecha", "marioneta", "ganzúa", "lockpick"),
        "jargon_keywords": (
            "scum", "bunker", "búnker", "mecha", "marioneta", "puppet", "lockpick",
            "ganzúa", "ganzua", "raideo", "trader", "sector", "airdrop", "fama",
            "metabolismo", "loot", "c4", "sniper", "emboscada",
        ),
        "high_stakes_terms": ("mecha", "búnker", "bunker", "lockpick", "raideo", "airdrop", "emboscada"),
    },
    "rust_survival": {
        "id": "rust_survival",
        "label": "Rust · Survival PvP & Raideos",
        "game": "Rust",
        "genre": "Survival",
        "mode": "Survival PvP / Raideos",
        "rules_summary": (
            "Rust: supervivencia multijugador de alto riesgo con pérdida total de inventario, armario de herramientas (TC), "
            "raideos con C4/cohetes/satchels, counter-raids y monumentos (Oil Rig, Cargo, Launch Site, Dome). "
            "La barra de vida verde (100 a 0) aparece en la esquina inferior derecha."
        ),
        "title_hints": ["Rust", "Raideo", "Counter-Raid", "Oil Rig"],
        "loading_lobby_screens": (
            "Rust: menú principal con noticias y lista de servidores o pantalla de carga 'Asset Warmup / Spawning World / Queue' "
            "sin barra de vida verde abajo a la derecha ni cinturón de ítems."
        ),
        "hud_danger_spec": {
            "type": "rust_green_bar",
            "roi": [0.80, 0.78, 0.99, 0.98],
            "low_hp_pct": 0.30,
            "desc": "Barra de vida verde con indicador numérico (100 a 0) en esquina inferior derecha.",
        },
        "detect_keywords": ("rust", "armario", "tool cupboard", "oil rig", "chatarra", "scrap", "doorcamp", "counter raid", "wipe"),
        "jargon_keywords": (
            "rust", "wipe", "raid", "raideo", "counter", "counter raid", "c4", "cohete", "satchel",
            "armario", "tc", "chatarra", "scrap", "azufre", "sulfur", "workbench", "oil rig", "cargo",
            "bradley", "heli", "jeringa", "syringe", "venda", "bandage", "ak", "thompson", "sar", "doorcamp", "deep",
        ),
        "high_stakes_terms": ("raideo", "counter", "c4", "cohete", "deep", "oil rig", "cargo", "a un tiro", "low hp", "jeringa"),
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
        "loading_lobby_screens": (
            "Palworld: menú principal estilizado brillante con logo y Pals alrededor ('Iniciar juego/Unirse a multijugador/Ajustes del mundo') "
            "o pantalla de carga Unreal Engine con tips e ilustraciones de Pals/construcción y verificación de conexión, sin brújula superior ni esfera Pal."
        ),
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
        # Orden de prioridad solicitado: Fortnite -> PUBG -> Warzone -> Apex Legends
        if any(k in low for k in ("fortnite", "victoria magistral", "furgoneta", "cero construcción", "zero build", "reload victory", "ballistic", "wing suit", "sprite")):
            game = "Fortnite"
        elif any(k in low for k in ("pubg", "battlegrounds", "chicken dinner", "erangel", "miramar", "pochinki", "blue chip", "terreno destructible", "pickaxe")):
            game = "PUBG"
        elif any(k in low for k in ("warzone", "gulag", "placas", "buy station", "resurgimiento", "rebirth", "verdansk", "haven's hollow", "havens hollow", "omnimovement")):
            game = "Warzone"
        elif any(k in low for k in ("apex", "apex legends", "death box", "respawn beacon", "akimbo wingman", "stronghold", "wildcard", "evo")):
            game = "Apex Legends"
    elif pid == "shooter_tactical_5v5":
        # Orden de prioridad solicitado: Valorant -> CS:GO / CS2
        if any(k in low for k in ("valorant", "spike", "vandal", "phantom", "radiant", "inmortal", "bandit", "warden", "tejo", "vyse", "waylay", "gauntlet")):
            game = "Valorant"
        elif any(k in low for k in ("csgo", "cs2", "counter strike", "counter-strike", "c4", "ak-47", "ak47", "awp", "premier", "anubis", "cache", "cobblestone", "subtick")):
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
        "lookback_sec": 60,
        "lookback_rule": (
            "Al detectar palabras clave ('clip', 'lo grabaste'), pantallas críticas (ACE, CLUTCH, Victoria, "
            "Equipo eliminado, derribos) o HUD en peligro (<=2 corazones Minecraft, vida baja Rust/SCUM), "
            "capturar ~60 segundos hacia atrás desde el momento detectado."
        ),
        "loading_lobby_screens": chosen.get("loading_lobby_screens", ""),
        "hud_danger_spec": chosen.get("hud_danger_spec"),
        "banner_ocr_spec": chosen.get("banner_ocr_spec"),
        "jargon_keywords": list(chosen.get("jargon_keywords") or []),
        "high_stakes_terms": list(chosen.get("high_stakes_terms") or []),
        "confidence": confidence,
    }


def build_loading_screens_reference_text(profile_id: str = "auto") -> str:
    """Construye una guía compacta de pantallas iniciales, menús y captura retroactiva de 60s."""
    profiles = load_game_profiles()
    ordered_keys = []
    if profile_id and profile_id in profiles:
        ordered_keys.append(profile_id)
    for k in ("minecraft_hardcore", "shooter_battle_royale", "shooter_tactical_5v5", "rust_survival", "scum_survival", "palworld_survival"):
        if k not in ordered_keys and k in profiles:
            ordered_keys.append(k)
    lines = [
        "REGLA DE CAPTURA RETROACTIVA (60 SEGUNDOS HACIA ATRÁS):",
        "- Una vez que identifiques una palabra clave ('clip', 'lo grabaste', 'estás grabando'), una jugada de alto riesgo, vida crítica en HUD (<=2 corazones en Minecraft, barra verde baja en Rust, círculo azul BCU bajo en SCUM) o un banner/mensaje clave en pantalla (ACE, CLUTCH, Victoria, Equipo eliminado, derribos), toma ~60 segundos hacia atrás desde ese instante [t-60s .. t+6..10s] para conservar toda la jugada y su contexto.",
        "",
        "REGLA ESTRICTA DE GAMEPLAY ACTIVO (EVITAR PANTALLAS DE CARGA / MENÚS / LOBBY):",
        "- NO elijas ni dediques minutos largos a fragmentos donde el jugador solo conversa con el chat frente a una pantalla de carga, menú inicial, cola de emparejamiento, selección de personaje o lobby estático sin gameplay real.",
        "- Identificadores visuales actuales por juego:",
    ]
    for k in ordered_keys:
        desc = str(profiles[k].get("loading_lobby_screens") or "").strip()
        if desc:
            lines.append(f"  * {desc}")
    return "\n".join(lines)
