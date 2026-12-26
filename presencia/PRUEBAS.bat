@echo off
rem Pruebas automaticas sobre la escena real. Resultados en pruebas\logs y pruebas\capturas.
rem NO sustituyen a jugar con raton/mando y auriculares.
setlocal enabledelayedexpansion
if "%INCISO_GODOT_DIR%"=="" set "INCISO_GODOT_DIR=C:\Herramientas\Godot43"
set "G=%INCISO_GODOT_DIR%\Godot_v4.3-stable_win64_console.exe"
cd /d "%~dp0proyecto"
"%G%" --headless --path . --editor --import > ..\pruebas\logs\04_import_escena.log 2>&1
for %%p in (giro_inmediato mesa giro_tarde techo nada aleatorio reinicio) do (
  "%G%" --path . -- --prueba=%%p > ..\pruebas\logs\07_prueba_%%p.log 2>&1
  echo prueba %%p: codigo !errorlevel!
)
"%G%" --path . -- --prueba_controles > ..\pruebas\logs\09_prueba_controles.log 2>&1
"%G%" --path . -- --prueba_audio > ..\pruebas\logs\10_prueba_audio.log 2>&1
"%G%" --path . -- --benchmark > ..\pruebas\logs\08_benchmark_forward_plus.log 2>&1
"%G%" --path . --rendering-method gl_compatibility -- --benchmark > ..\pruebas\logs\08_benchmark_compatibility.log 2>&1
"%G%" --path . -- --captura > ..\pruebas\logs\06_capturas.log 2>&1
echo Listo. Mira pruebas\logs\*.json y pruebas\capturas\*.png
pause
