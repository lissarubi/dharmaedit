import json
import socket
import subprocess
import time
import urllib.request
from contextlib import contextmanager

from base import SKILL

RAIZ = SKILL.parents[2]
SERVIDOR = RAIZ / "modelos/llama/b13759/llama-server"


@contextmanager
def servidor(argumentos, registro):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        porta = s.getsockname()[1]
    base = f"http://127.0.0.1:{porta}"
    comando = [str(SERVIDOR), *map(str, argumentos), "--host", "127.0.0.1", "--port", str(porta), "-c", "4096", "-np", "1", "--cache-ram", "0"]

    def pedir(corpo):
        q = urllib.request.Request(base + "/v1/chat/completions", json.dumps(corpo).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(q, timeout=900) as r:
            return json.load(r)

    with open(registro, "w") as f:
        srv = subprocess.Popen(comando, stdout=f, stderr=subprocess.STDOUT)
        try:
            for _ in range(300):
                if srv.poll() is not None:
                    raise SystemExit(f"O servidor do modelo parou. Ver {registro}")
                try:
                    urllib.request.urlopen(base + "/health", timeout=5).close()
                    break
                except OSError:
                    time.sleep(1)
            else:
                raise SystemExit("O servidor do modelo não respondeu em 5 minutos.")
            yield pedir
        finally:
            srv.terminate()
            srv.wait()
