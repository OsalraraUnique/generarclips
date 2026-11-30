# ClipsBot Local

Herramienta local con interfaz web (`127.0.0.1:8765`) y motor `FFmpeg` + `faster-whisper` para extraer clips verticales `9:16` (`1080x1920`) con encuadres ajustables (`split` o `gameplay`), perfiles guardados y subtítulos `.ass` dinámicos.

## Estructura del repositorio

- `app_gui.py`: Servidor HTTP local, extracción de fotogramas de vista previa, selección de video, persistencia de perfiles/estilos en `perfiles.json` y ejecución en segundo plano de `hacer_clip.py`.
- `index.html`: Interfaz web con lienzo de encuadre (`1280x720`), vista previa en vivo `9:16`, cronograma de rango (`30s`–`90s`) con desplazamiento de bloque de duración fija, actualización de frame al soltar, catálogo y editor visual de subtítulos.
- `hacer_clip.py`: Recorte temporal, transcripción con `faster-whisper` (`small`, CUDA `float16` con respaldo CPU `int8`), generación de subtítulos `.ass` y renderizado `1080x1920` con `h264_nvenc` (con respaldo `libx264`).
- `perfiles.json` (se genera automáticamente al guardar perfiles o estilos): Guarda perfiles de recorte/modo/posición, estilo por defecto y propiedades visuales personalizadas por estilo.
- `clips_salida/`: Carpeta donde se guardan los clips generados.
- `_temp_clip/`: Archivos temporales de extracción de frame y renderizado.
- `clipsbot_error.log`: Registro de eventos y errores del servidor y jobs.

## Uso rápido

1. Asegúrate de tener instalados `ffmpeg` en el `PATH` del sistema y `faster-whisper` en tu entorno de Python.
2. Ejecuta:
   ```bash
   python app_gui.py
   ```
3. Se abrirá automáticamente `http://127.0.0.1:8765` en tu navegador.
