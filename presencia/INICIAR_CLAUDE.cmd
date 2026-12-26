@echo off
setlocal
cd /d "%~dp0"
where claude >nul 2>nul
if errorlevel 1 (
  echo Claude Code no esta disponible en PATH. Instala o reabre terminal.
  pause
  exit /b 1
)
if not defined INCISO_GODOT set "INCISO_GODOT=C:\Herramientas\Godot43\Godot_v4.3-stable_win64_console.exe"
if not defined INCISO_BLENDER set "INCISO_BLENDER=C:\Program Files\Blender Foundation\Blender 4.5\blender.exe"
if not exist "%INCISO_GODOT%" echo AVISO: Ajusta la ruta de Godot INCISO_GODOT si es distinta.
if not exist "%INCISO_BLENDER%" echo AVISO: Ajusta la ruta de Blender INCISO_BLENDER si es distinta.
echo.
echo Copia y pega este prompt en Claude:
echo.
type PROMPT_PARA_CLAUDE.txt
echo.
call claude
endlocal
