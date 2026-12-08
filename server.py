"""Revisão de vídeo local: assista, marque o tempo e deixe pedidos de edição.

Serve os vídeos com seek (Range), guarda os comentários em comentarios.json
e gera PEDIDOS.md (lista de alterações) a cada gravação.

Uso:
    python server.py                      # vídeos em ./videos, porta 7788
    python server.py D:/meus/renders      # outra pasta
    python server.py D:/renders --porta 8000
"""
import argparse, json, os, re, glob, time, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import unquote, urlparse

AQUI = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(AQUI, "comentarios.json")
PEDIDOS = os.path.join(AQUI, "PEDIDOS.md")
EXT = (".mp4", ".webm", ".mov")
RAIZ = os.path.join(AQUI, "videos")  # trocado pelo argumento da linha de comando
LOCK = threading.Lock()


def videos():
    out = []
    for f in glob.glob(os.path.join(RAIZ, "**", "*"), recursive=True):
        if not f.lower().endswith(EXT) or not os.path.isfile(f):
            continue
        rel = os.path.relpath(f, RAIZ).replace("\\", "/")
        partes = rel.split("/")
        st = os.stat(f)
        out.append({
            "id": rel,
            "nome": os.path.splitext(partes[-1])[0],
            "serie": partes[0] if len(partes) > 1 else "(pasta principal)",  # grupo = 1ª subpasta
            "pasta": partes[-2] if len(partes) > 1 else "",
            "mb": round(st.st_size / 1e6, 1),
            "mtime": st.st_mtime,
        })
    return sorted(out, key=lambda v: -v["mtime"])


def ler():
    if not os.path.exists(DB):
        return {"comentarios": []}
    with open(DB, encoding="utf-8") as f:
        return json.load(f)


class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=AQUI, **k)

    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        p = unquote(urlparse(self.path).path)
        if p == "/api/videos":
            return self._json(videos())
        if p == "/api/comentarios":
            return self._json(ler())
        if p.startswith("/media/"):
            return self._media(p[7:])
        if p in ("/", "/index.html"):
            return super().do_GET()
        return self._json({"erro": "rota"}, 404)  # não expõe outros arquivos da pasta

    def do_POST(self):
        if urlparse(self.path).path != "/api/comentarios":
            return self._json({"erro": "rota"}, 404)
        n = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(n).decode("utf-8"))
        with LOCK:
            if os.path.exists(DB):  # cópia de segurança a cada gravação
                os.replace(DB, DB + ".bak")
            with open(DB, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
            with open(PEDIDOS, "w", encoding="utf-8") as f:
                f.write(md(data))
        return self._json({"ok": True, "salvo": time.strftime("%H:%M:%S")})

    def _media(self, rel):
        f = os.path.normpath(os.path.join(RAIZ, rel))
        if not f.startswith(os.path.normpath(RAIZ) + os.sep) or not f.lower().endswith(EXT) or not os.path.exists(f):
            return self._json({"erro": "não achei"}, 404)
        size = os.path.getsize(f)
        rng = self.headers.get("Range")
        a, b = 0, size - 1
        if rng:
            m = re.match(r"bytes=(\d*)-(\d*)", rng)
            if m.group(1):
                a = int(m.group(1))
            if m.group(2) and m.group(1):
                b = min(int(m.group(2)), size - 1)
            elif m.group(2):
                a = size - int(m.group(2))
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {a}-{b}/{size}")
        else:
            self.send_response(200)
        tipo = {".mp4": "video/mp4", ".webm": "video/webm", ".mov": "video/quicktime"}[os.path.splitext(f)[1].lower()]
        self.send_header("Content-Type", tipo)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(b - a + 1))
        self.end_headers()
        with open(f, "rb") as fh:
            fh.seek(a)
            left = b - a + 1
            try:
                while left > 0:
                    chunk = fh.read(min(1 << 20, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
            except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
                pass


def tc(s):
    m, s = divmod(s, 60)
    return f"{int(m)}:{s:05.2f}"


def md(data):
    linhas = ["# Pedidos de alteração (gerado pela página de revisão)", ""]
    por = {}
    for c in data.get("comentarios", []):
        por.setdefault(c["video"], []).append(c)
    for v, cs in por.items():
        linhas += [f"## {v}", ""]
        for c in sorted(cs, key=lambda c: c["t"]):
            fim = f"–{tc(c['t2'])}" if c.get("t2") else ""
            st = "✅" if c.get("status") == "feito" else "⬜"
            linhas.append(f"- {st} **{tc(c['t'])}{fim}** [{c.get('tipo', 'geral')}] {c['texto']}")
        linhas.append("")
    return "\n".join(linhas)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Revisão de vídeo local")
    ap.add_argument("pasta", nargs="?", default=RAIZ, help="pasta com os vídeos (procura em subpastas)")
    ap.add_argument("--porta", type=int, default=7788)
    args = ap.parse_args()
    RAIZ = os.path.abspath(args.pasta)
    print(f"Vídeos de: {RAIZ}\nRevisão em http://127.0.0.1:{args.porta}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", args.porta), H).serve_forever()
