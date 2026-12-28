import hashlib
import subprocess
import tarfile

from qwen import ALINHADOR, MODELO, PROJETOR, PYTHON, faltando
from servidor import RAIZ, SERVIDOR
from traduzir import MODELO as TRADUTOR

HF = "https://huggingface.co"
LLAMA = "https://github.com/ggml-org/llama.cpp/releases/download/b13759/llama-b13759-bin-ubuntu-x64.tar.gz"
SOMAS = {
    TRADUTOR: "03b74727a860a56338e042c4420bb3f04b2fec5734175f4cb9fa853daf52b7e8",
    MODELO: "cd5f5ce9d7c9c03ff47d54d7f2726e63a39e61e3001640c5d08b6e4d3aed1e6d",
    PROJETOR: "bcce9cc8214aa8b853e379df109f9c809d65857e2f20e26603d600a89f0e0ec2",
    ALINHADOR / "model.safetensors": "47831d0e82f96b20e9034dba01a075ee06436654719f6a68289e49f1b65ce0e7",
}
SOMA_LLAMA = "4971de8851e40a2cc83d5ef77eac2f8757a36dfe4aea43cddb50bfc48c9b08f9"


def baixar(url, destino, soma=None):
    if destino.exists():
        return
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = destino.with_name(destino.name + ".parcial")
    subprocess.run(["curl", "-fL", "--retry", "6", "--retry-delay", "15", "--retry-all-errors", "-C", "-", "-o", str(parcial), url], check=True)
    if soma:
        with open(parcial, "rb") as f:
            obtida = hashlib.file_digest(f, "sha256").hexdigest()
        if obtida != soma:
            parcial.unlink()
            raise SystemExit(f"Arquivo corrompido ou alterado: {url}")
    parcial.rename(destino)


def main():
    if not SERVIDOR.exists():
        pacote = RAIZ / "modelos/llama/llama.tar.gz"
        baixar(LLAMA, pacote, SOMA_LLAMA)
        with tarfile.open(pacote) as t:
            t.extractall(RAIZ / "modelos/llama", filter="data")
        (RAIZ / "modelos/llama/llama-b13759").rename(SERVIDOR.parent)
        pacote.unlink()
    for x in (MODELO, PROJETOR):
        baixar(f"{HF}/ggml-org/Qwen3-ASR-1.7B-GGUF/resolve/main/{x.name}", x, SOMAS[x])
    baixar(f"{HF}/unsloth/Qwen3.5-9B-GGUF/resolve/main/{TRADUTOR.name}", TRADUTOR, SOMAS[TRADUTOR])
    for n in ("config.json", "generation_config.json", "chat_template.json", "merges.txt", "preprocessor_config.json", "tokenizer_config.json", "vocab.json", "model.safetensors"):
        baixar(f"{HF}/Qwen/Qwen3-ForcedAligner-0.6B/resolve/main/{n}", ALINHADOR / n, SOMAS.get(ALINHADOR / n))
    if not PYTHON.exists():
        subprocess.run(["uv", "venv", "--python", "3.12", str(PYTHON.parents[1])], check=True)
    subprocess.run(["uv", "pip", "install", "--python", str(PYTHON), "torch==2.16.0", "torchaudio==2.11.1", "--index-url", "https://download.pytorch.org/whl/cpu"], check=True)
    subprocess.run(["uv", "pip", "install", "--python", str(PYTHON), "qwen-asr==0.0.6"], check=True)
    falta = faltando() + [str(x) for x in (TRADUTOR,) if not x.exists()]
    print("Faltando: " + ", ".join(falta) if falta else "Modelos prontos.")


if __name__ == "__main__":
    main()
