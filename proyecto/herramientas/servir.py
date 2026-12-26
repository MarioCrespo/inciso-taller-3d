"""Servidor estático local para el taller 3D (solo 127.0.0.1; no expone nada a la red).
Uso:  python trabajo/herramientas/servir.py [puerto]   →  http://127.0.0.1:8642/
"""
import functools, http.server, os, sys

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'web')
PUERTO = int(sys.argv[1]) if len(sys.argv) > 1 else 8642

class Manejador(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      '.js': 'text/javascript', '.mjs': 'text/javascript', '.glb': 'model/gltf-binary',
                      '.wasm': 'application/wasm', '.webp': 'image/webp', '.json': 'application/json'}
    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache')
        super().end_headers()
    def log_message(self, fmt, *args):
        pass

if __name__ == '__main__':
    h = functools.partial(Manejador, directory=os.path.normpath(RAIZ))
    with http.server.ThreadingHTTPServer(('127.0.0.1', PUERTO), h) as srv:
        print(f'Taller 3D en http://127.0.0.1:{PUERTO}/   (Ctrl+C para parar)')
        srv.serve_forever()
