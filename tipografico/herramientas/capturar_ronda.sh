#!/bin/sh
# Capturas reales de una ronda de revisión (habitación y taller). Uso: sh herramientas/capturar_ronda.sh <n>
G=/c/Herramientas/Godot43/Godot_v4.3-stable_win64_console.exe
R="$(cd "$(dirname "$0")/.." && pwd -W 2>/dev/null || pwd)"
D="$R/evidencias/rondas/ronda_$1"
mkdir -p "$D"
cd "$R/proyecto"
timeout 300 $G --path . res://scenes/habitacion.tscn -- --captura --sin_sonido --vistas=umbral,entrando,mujer,rostro_cerca,silla_suenos,ventana,cama --dir="$D" 2>&1 | grep -E "CAPTURA|SCRIPT ERROR"
timeout 300 $G --path . res://scenes/taller.tscn -- --captura --sin_sonido --vistas=inicio,mesa,estantes,lampara,mujer,suelo_rastro --dir="$D" 2>&1 | grep -E "CAPTURA|SCRIPT ERROR"
