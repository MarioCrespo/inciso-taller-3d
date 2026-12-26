#!/usr/bin/env bash
# Exporta la versión web SIN tocar el proyecto de escritorio.
# 1) Copia proyecto/ a build_web/proyecto (carpeta ignorada por git).
# 2) Solo en la copia: texturas de los modelos comprimidas para GPU (VRAM) y limitadas a 1024 px,
#    para que el paquete quepa en GitHub (<100 MB por archivo) y cargue en un navegador.
# 3) Importa y exporta con el perfil "Web" (Compatibility/WebGL 2, sin hilos: funciona en GitHub Pages).
# Uso: bash herramientas/exportar_web.sh      Requiere plantillas web de Godot 4.3 instaladas.
set -euo pipefail
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
GODOT="${INCISO_GODOT:-/c/Herramientas/Godot43/Godot_v4.3-stable_win64_console.exe}"
COPIA="$RAIZ/build_web/proyecto"
SALIDA="$RAIZ/web"
LIMITE="${INCISO_WEB_TEXTURA:-1024}"

rm -rf "$COPIA" 2>/dev/null || true   # si algo la bloquea, se sobrescribe
mkdir -p "$COPIA" "$SALIDA"
# se copia también la caché de importación para no reimportar lo que no cambia
cp -r "$RAIZ/proyecto/." "$COPIA/"
for f in "$COPIA"/assets/modelos/*.jpg.import; do
  sed -i -e 's/^compress\/mode=.*/compress\/mode=2/' \
         -e "s/^process\/size_limit=.*/process\/size_limit=$LIMITE/" "$f"
done
rm -f "$SALIDA"/index.*
"$GODOT" --headless --path "$COPIA" --import > "$RAIZ/pruebas/logs/11_import_web.log" 2>&1
"$GODOT" --headless --path "$COPIA" --export-release "Web" "$SALIDA/index.html" > "$RAIZ/pruebas/logs/11_export_web.log" 2>&1
ls -la "$SALIDA"
echo "INCISO_WEB_OK"
