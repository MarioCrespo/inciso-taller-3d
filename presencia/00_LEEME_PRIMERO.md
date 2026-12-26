# Inciso: Presencia — paquete para Claude Code

## 1. Instala tú (Windows 10/11, 64 bits)
- [Godot 4.3 stable](https://godotengine.org/download/archive/4.3-stable/), Windows Standard (NO .NET). Extrae los ejecutables en `C:\Herramientas\Godot43\`; conserva el .exe normal y el _console.exe. Godot no requiere instalación. En el editor, Editor > Manage Export Templates > Download and Install, versión 4.3, solo si vas a exportar un .exe autónomo; puedes ejecutar desde el editor sin plantillas.
- [Blender 4.5 LTS](https://www.blender.org/download/LTS/). Instala en ruta por defecto. Claude lo invocará sin abrir su interfaz, usando su Python incorporado. No hace falta instalar Python aparte ni un MCP de Blender.
- [Git para Windows](https://git-scm.com/download/win) (si no lo tienes). En PowerShell: `winget install --id Git.Git -e --source winget`. Cierra y reabre PowerShell.
- Claude Code: si ya lo tienes, no reinstales. Comprueba `claude --version`; si falta, sigue [guía oficial](https://code.claude.com/docs/en/setup). Usa Claude Code en terminal, no chat web sin acceso a los archivos. El entorno de Claude puede requerir suscripción/créditos; Godot, Blender, GOAT y Git son gratuitos. No hace falta Unreal, Unity, VS Code o Meshy; una IA 3D adicional no es requisito.
- Opcional: auriculares y mando. Para esta primera prueba no Android/web ni exportadores móviles.

## 2. Abre PowerShell en la carpeta extraída
Si lo has obtenido desde GitHub, extrae el ZIP de la carpeta de la rama y entra en `Inciso_GOAT_01`. Si descargaste el ZIP privado, descomprime el ZIP y entra en la carpeta `Inciso_GOAT_01`.
Comprueba versiones:
```powershell
claude --version
git --version
$env:INCISO_GODOT = 'C:\Herramientas\Godot43\Godot_v4.3-stable_win64_console.exe'
$env:INCISO_BLENDER = 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe'
& $env:INCISO_GODOT --version
& $env:INCISO_BLENDER --version
```
Si alguno no existe localiza el ejecutable y cambia la ruta, no el código del juego. Las variables son solo para la sesión. Si el zip oficial tiene otro nombre, usa el nombre real.

Abre Claude:
```powershell
claude
```
Pega el contenido de `PROMPT_PARA_CLAUDE.txt`. Ya está todo delimitado en CLAUDE.md. Alternativamente ejecuta `INICIAR_CLAUDE.cmd` desde la carpeta y pega el prompt mostrado. Si Claude solicita confirmar acciones necesarias, léelas y apruébalas individualmente. No hay que darle credenciales ni desactivar permisos.

## 3. Comandos técnicos que Claude debe ejecutar
Desde esta carpeta, tras definir las variables:
```powershell
& $env:INCISO_GODOT --headless --path .\proyecto --editor --import
& $env:INCISO_GODOT --headless --path .\proyecto --quit-after 20
# Construcción (Claude crea primero el script Python):
& $env:INCISO_BLENDER --background --python-exit-code 1 --python .\herramientas\construir_laboratorio.py
# Ejecutar el prototipo cuando Claude lo haya completado:
& $env:INCISO_GODOT --path .\proyecto
```
El primer arranque en esta entrega solo prueba la dependencia GOAT y mostrará pantalla vacía: NO es un juego terminado. Cuando Claude cambie la escena principal, se abrirá el juego. Puede comprobar con `INCISO_GOAT_BASE_OK` el smoke test. La base se comprobó en Godot 4.8 Linux disponible en el entorno de preparación; GOAT documenta 4.3, que Claude debe probar en tu PC. La prueba headless tuvo avisos no bloqueantes de Godot (UID importación antes de restaurar metadatos, DOF en Compatibility, objetos al salir); no hubo errores de script/importación. No se ha probado aún el render, sonidos espaciales ni controles humanos.

## 4. Qué hay dentro
- `proyecto`: addon GOAT real (código MIT, licencias en terceros y dentro de dependencias), autoloads y escena de humo. No contiene el demo de otro juego. Assets/audio: cuatro sonidos mono provisionales (patas, madera, papel, succión) recortados de un Foley original generado; revisar por oído, no asumir que coinciden exactamente.
- `referencias`: 01 labor original; 02 referencia de oscuridad aprobada, cuatro viñetas; 03 distribución alternativa descartada por exceso de luz; 04–06 detalles de tinta, imprenta y materiales. Puede haber versiones PNG o JPG según entrega. El dibujo personal, si incluido en el ZIP privado, es referencia morfológica, no se debe publicar.
- `material_original`: si se incluye lab_anterior_no_final.glb es solo referencia, NO usar como acabado visual; la variante pública puede omitir ese modelo anterior y el dibujo privado.
- `CLAUDE.md`: contrato de producción, arquitectura, orden de trabajo y calidad artística.
- `docs/ESCENA_Y_CRITERIOS.md`: escena y aceptación.
- `terceros`: atribución y licencia GOAT.

La meta no es programar rápido. La meta es que el laboratorio tenga un acabado convincente y el monstruo sea una presencia imprevisible, no un modelo expuesto en pantalla.
