import os
import time
import shutil
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

# Carregar variáveis de ambiente
load_dotenv()

# ---------------------------
# CONFIGURAÇÕES
# ---------------------------

# Carregar chave da API do arquivo .env
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY não encontrada no arquivo .env")

# Diretório raiz onde estão os áudios (use "." para pasta atual)
ROOT_DIR = Path(".").resolve()

# Pasta para onde os áudios já processados serão movidos
PROCESSED_DIR = ROOT_DIR / "audios_processados"

# Pasta onde as transcrições serão salvas
TRANSCRIPT_DIR = ROOT_DIR / "transcricoes_openai"

# Extensões de áudio suportadas
AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a", ".flac", ".ogg", ".opus"}

# Tempo entre varreduras
SLEEP_SECONDS = 5

# Modelo da OpenAI para transcrição
TRANSCRIBE_MODEL = "gpt-4o-transcribe"

# Prompt de contexto
CONTEXT_PROMPT = """
Você é um assistente especializado em transcrição de conversas.
As conversas que serão apresentadas são todas parte do programa Big Brother Brasil, exibido na TV Globo no Brasil.
As conversar são informais, com gírias e expressões populares brasileiras.
Lembrando que essas conversas podem ocorrer entre diversas pessoas e em vários ambientes, incluindo músicas de fundo.
Forneça uma transcrição precisa e clara do áudio fornecido, fazendo a separação correta entre os falantes sempre que possível.
A saída deve claramente indicar as mudanças de falante, utilizando nomes genéricos como "Participante 1", "Participante 2", etc.
A saída deve conter apenas o conteúdo da transcrição, sem introduções ou conclusões adicionais.
"""


def ensure_dirs():
    PROCESSED_DIR.mkdir(exist_ok=True)
    TRANSCRIPT_DIR.mkdir(exist_ok=True)


def list_audio_files():
    files = []
    for path in ROOT_DIR.iterdir():
        if path.is_file() and path.suffix.lower() in AUDIO_EXTENSIONS:
            if path.parent not in [PROCESSED_DIR, TRANSCRIPT_DIR]:
                files.append(path)
    return files


def transcribe_with_openai(client, audio_path: Path, prompt: str) -> str:
    print(f"[+] Enviando para transcrição via OpenAI: {audio_path.name}")

    with audio_path.open("rb") as f:
        transcription = client.audio.transcriptions.create(
            model=TRANSCRIBE_MODEL,
            file=f,
            prompt=prompt,
            response_format="text",
        )

    return transcription.strip()


def save_transcript(audio_path: Path, text: str) -> Path:
    transcript_filename = audio_path.stem + ".txt"
    transcript_path = TRANSCRIPT_DIR / transcript_filename
    transcript_path.write_text(text, encoding="utf-8")

    print(f"[✓] Transcrição salva em: {transcript_path}")
    return transcript_path


def move_to_processed(audio_path: Path):
    target_path = PROCESSED_DIR / audio_path.name
    shutil.move(str(audio_path), str(target_path))
    print(f"[→] Áudio movido para: {target_path}")


def main():
    print(f"Monitorando diretório: {ROOT_DIR}")
    print("Pressione CTRL+C para parar.\n")

    ensure_dirs()

    # Cliente com chave direto no script
    client = OpenAI(api_key=OPENAI_API_KEY)

    try:
        while True:
            audio_files = list_audio_files()

            if not audio_files:
                time.sleep(SLEEP_SECONDS)
                continue

            for audio_path in audio_files:
                try:
                    text = transcribe_with_openai(client, audio_path, CONTEXT_PROMPT)
                    save_transcript(audio_path, text)
                    move_to_processed(audio_path)
                except Exception as e:
                    print(f"[X] Erro ao processar {audio_path.name}: {e}")

            time.sleep(SLEEP_SECONDS)

    except KeyboardInterrupt:
        print("\nEncerrando por CTRL+C.")


if __name__ == "__main__":
    main()
