@echo off
rem Reconstruye en Blender los .blend, texturas horneadas y GLB, y sintetiza los sonidos propios.
setlocal
if "%INCISO_BLENDER%"=="" set "INCISO_BLENDER=C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
cd /d "%~dp0"
"%INCISO_BLENDER%" --background --python-exit-code 1 --python herramientas\construir_laboratorio.py || goto :error
"%INCISO_BLENDER%" --background --python-exit-code 1 --python herramientas\sintetizar_audio.py || goto :error
"%INCISO_BLENDER%" --background --python-exit-code 1 --python herramientas\render_vistas.py || goto :error
echo Construccion terminada. Abre Godot una vez (o JUGAR.bat) para reimportar.
pause & exit /b 0
:error
echo ERROR en la construccion. Revisa la salida.
pause & exit /b 1
