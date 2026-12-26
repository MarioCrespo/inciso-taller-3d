#!/usr/bin/env bash
# Descarga texturas CC0 de Poly Haven (https://polyhaven.com/license) y guarda
# un manifiesto con autor, fecha de publicacion, fecha de descarga y URL.
# Uso: bash herramientas/descargar_texturas.sh
set -euo pipefail
cd "$(dirname "$0")/.."
DEST=fuentes/texturas/polyhaven
mkdir -p "$DEST"
# id:resolucion
ASSETS="large_grey_tiles:2k rough_plaster_brick:2k wood_table_large:2k wood_cabinet_worn_long:1k rusty_metal_02:1k rust_coarse_01:1k metal_plate:1k leather_red_02:1k"
MAN="$DEST/MANIFIESTO.md"
echo "# Texturas Poly Haven (licencia CC0 1.0 — https://polyhaven.com/license)" > "$MAN"
echo "Descargadas el $(date -u +%Y-%m-%d) con herramientas/descargar_texturas.sh" >> "$MAN"
echo "" >> "$MAN"
for item in $ASSETS; do
  id=${item%%:*}; res=${item##*:}
  mkdir -p "$DEST/$id"
  info=$(curl -sf -A "inciso-asset-fetch" "https://api.polyhaven.com/info/$id")
  files=$(curl -sf -A "inciso-asset-fetch" "https://api.polyhaven.com/files/$id")
  for map in Diffuse nor_gl Rough AO; do
    url=$(printf '%s' "$files" | node -e 'let s="";process.stdin.on("data",d=>s+=d).on("end",()=>{const j=JSON.parse(s);const m=j[process.argv[1]];const r=m&&(m[process.argv[2]]||m["1k"]);console.log(r&&r.jpg?r.jpg.url:"")})' "$map" "$res")
    [ -z "$url" ] && { echo "sin $map para $id"; continue; }
    f="$DEST/$id/$(basename "$url")"
    [ -f "$f" ] || curl -sf -A "inciso-asset-fetch" -o "$f" "$url"
    echo "  $f"
  done
  meta=$(printf '%s' "$info" | node -e 'let s="";process.stdin.on("data",d=>s+=d).on("end",()=>{const j=JSON.parse(s);const d=new Date(j.date_published*1000).toISOString().slice(0,10);console.log(`${j.name} | autor(es): ${Object.keys(j.authors).join(", ")} | publicado ${d}`)})')
  echo "- \`$id\` ($res): $meta | https://polyhaven.com/a/$id | CC0" >> "$MAN"
done
cat "$MAN"
