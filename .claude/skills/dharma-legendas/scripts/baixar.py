import re
import subprocess
import sys

from base import SKILL


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Uso: baixar.py LINK_DO_YOUTUBE")
    m = re.search(r"(?:v=|youtu\.be/|/live/|/shorts/)([\w-]{11})", sys.argv[1])
    if not m:
        raise SystemExit("Link do YouTube não reconhecido.")
    pasta = SKILL.parents[2] / "videos" / m[1]
    destino = pasta / f"{m[1]}.mp4"
    if destino.exists():
        print(f"Vídeo já existe: {destino}")
        return
    pasta.mkdir(parents=True, exist_ok=True)
    base = ["uvx", "--from", "yt-dlp[default]", "yt-dlp", "--js-runtimes", "node", "--no-playlist"]
    url = f"https://www.youtube.com/watch?v={m[1]}"
    formato = "bv*[height<=1080][vcodec^=avc1]+ba[ext=m4a]/b[height<=1080]"
    r = subprocess.run([*base, "--no-progress", "-f", formato, "--merge-output-format", "mp4", "--write-info-json", "-o", str(pasta / "%(id)s.%(ext)s"), url])
    if r.returncode or not destino.exists():
        raise SystemExit("O download falhou.")
    print(f"Pronto: {destino}")


if __name__ == "__main__":
    main()
