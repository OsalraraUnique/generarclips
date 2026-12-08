# ClipsBot Local Studio

Herramienta local con interfaz web de 4 columnas (`127.0.0.1:8765`), análisis de viralidad híbrido y motor `FFmpeg` + `faster-whisper` (GPU CUDA con respaldo CPU) para extraer clips verticales `9:16` (`1080×1920`) optimizados para contenido gaming.

## Características principales

- **Detección híbrida de momentos virales (`detector_viral.py`)**:
  - Analiza la pista de audio (energía RMS y picos súbitos tras silencio), transcripción completa con `faster-whisper`, densidad de diálogo/reacciones en español y cambios visuales clave.
  - Genera por defecto **10–15 clips rankeados (`0–100`)** de `30s` a `180s` (objetivo `60s`) ajustados a pausas naturales de voz.
  - **Capa híbrida con LLM local (opcional):** Compatible con **Ollama** (`http://127.0.0.1:11434`) o endpoints locales estilo OpenAI para re-rankear hooks y redactar títulos virales; si no hay LLM encendido, funciona al 100% con el motor de señales locales.
- **3 modos de encuadre `9:16` (`hacer_clip.py`)**:
  - `split`: Cámara arriba o abajo con proporción ajustable (por defecto `1/3` cámara + `2/3` gameplay).
  - `gameplay`: Recorte vertical completo del juego.
  - `gameplay_blur`: Gameplay centrado con zoom ajustable sobre el mismo gameplay difuminado y oscurecido de fondo.
- **Vista previa en tiempo real e interfaz Studio (`index.html`, `static/`)**:
  - Reproductor `<video>` con audio y streaming `Range` (`206 Partial Content`) para `.mp4`, `.mov`, `.webm`, `.mkv`, con respaldo automático a extracción de fotogramas para formatos como `.avi`.
  - Cuadro de subtítulos **arrastrable y redimensionable** directamente sobre la vista previa `9:16`.
  - Catálogo de estilos animados (`dinamico`, `hormozi`, `caja`, `karaoke`, `pop`, `typer`, `neon`, `limpio`, `impacto`, `sunset`, `crafty`, `minecraft`) con personalización de fuente, tamaño, colores, contorno, sombra, fondo y palabras por línea.
  - **Editor de transcripción** por frases y palabras individuales con marcas de tiempo clicables.
- **Persistencia automática con caducidad (`proyectos.py`)**:
  - Guarda análisis, clips, encuadres y correcciones de texto en `proyectos/*.json` y elimina automáticamente proyectos sin actividad mayores a **45 días** (configurable).

## Estructura del repositorio

- `app_gui.py`: Servidor HTTP local, streaming de video con `Range`, selección de archivos, API de proyectos/configuración y ejecución en segundo plano de análisis y renderizado.
- `detector_viral.py`: Extracción de energía de audio, detección de escena, transcripción completa y ranking híbrido de clips virales.
- `hacer_clip.py`: Motor de renderizado `1080×1920` en `FFmpeg` (`h264_nvenc` / `libx264`) y generador de subtítulos `.ass` desde transcripción editada o automática.
- `proyectos.py`: Metadatos `ffprobe`, configuración de aplicación y persistencia JSON con limpieza automática por antigüedad (45 días).
- `index.html`, `static/styles.css`, `static/app.js`: Interfaz web de 4 columnas.

## Uso rápido

1. Asegúrate de tener `ffmpeg` y `ffprobe` en el `PATH` del sistema y `faster-whisper` en tu entorno de Python.
2. *(Opcional para modo híbrido LLM)* Inicia Ollama localmente (por ejemplo `ollama run qwen2.5:7b`) o configúralo desde **Configuración LLM** en la interfaz.
3. Ejecuta:
   ```bash
   python app_gui.py
   ```
4. Se abrirá automáticamente `http://127.0.0.1:8765` en tu navegador.
