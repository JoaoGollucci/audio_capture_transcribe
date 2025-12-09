import time
import shutil
from pathlib import Path

import whisper

# ---------------------------
# CONFIGURAÇÕES
# ---------------------------

# Diretório raiz onde estão os áudios (use "." para pasta atual)
ROOT_DIR = Path(".").resolve()

# Pasta para onde os áudios já processados serão movidos
PROCESSED_DIR = ROOT_DIR / "audios_processados"

# Pasta onde as transcrições serão salvas
TRANSCRIPT_DIR = ROOT_DIR / "transcricoes"

# Extensões de áudio que vamos aceitar
AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a", ".flac", ".ogg", ".opus"}

# Tempo em segundos entre cada varredura
SLEEP_SECONDS = 35

# Modelo do Whisper (pode trocar para "base", "small", "medium", etc.)
WHISPER_MODEL_NAME = "small"


def load_model():
    print(f"Carregando modelo Whisper: {WHISPER_MODEL_NAME} ...")
    model = whisper.load_model(WHISPER_MODEL_NAME)
    print("Modelo carregado.")
    return model


def ensure_dirs():
    PROCESSED_DIR.mkdir(exist_ok=True)
    TRANSCRIPT_DIR.mkdir(exist_ok=True)


def list_audio_files():
    """
    Lista arquivos de áudio na raiz (ROOT_DIR) que ainda não foram movidos.
    Ignora as pastas de processados e transcrições.
    """
    files = []
    for path in ROOT_DIR.iterdir():
        if path.is_file() and path.suffix.lower() in AUDIO_EXTENSIONS:
            # ignora arquivos que estejam nas pastas especiais (por precaução)
            if path.parent not in [PROCESSED_DIR, TRANSCRIPT_DIR]:
                files.append(path)
    return files


def transcribe_file(model, audio_path: Path):
    """
    Roda o Whisper no arquivo de áudio e salva a transcrição em .txt.
    """
    print(f"[+] Transcrevendo: {audio_path.name}")

    # Chamada básica do Whisper
    result = model.transcribe(str(audio_path), fp16=False)  # fp16=False p/ CPU

    text = result.get("text", "").strip()

    # Nome do arquivo de saída de transcrição
    transcript_filename = audio_path.stem + ".txt"
    transcript_path = TRANSCRIPT_DIR / transcript_filename

    transcript_path.write_text(text, encoding="utf-8")

    print(f"[✓] Transcrição salva em: {transcript_path}")
    return transcript_path


def move_to_processed(audio_path: Path):
    """
    Move o arquivo de áudio para a pasta audios_processados.
    """
    target_path = PROCESSED_DIR / audio_path.name
    shutil.move(str(audio_path), str(target_path))
    print(f"[→] Áudio movido para: {target_path}")


def main():
    print(f"Monitorando diretório: {ROOT_DIR}")
    print(f"Áudios processados irão para: {PROCESSED_DIR}")
    print(f"Transcrições irão para: {TRANSCRIPT_DIR}")
    print("Pressione CTRL+C para interromper.\n")

    ensure_dirs()
    model = load_model()

    try:
        while True:
            audio_files = list_audio_files()

            if not audio_files:
                # Nada pra fazer agora
                time.sleep(SLEEP_SECONDS)
                continue

            for audio_path in audio_files:
                try:
                    transcript_path = transcribe_file(model, audio_path)
                    move_to_processed(audio_path)
                except Exception as e:
                    # Em PoC eu só printo o erro e sigo
                    print(f"[X] Erro ao processar {audio_path.name}: {e}")

            # Espera um pouco antes da próxima varredura
            time.sleep(SLEEP_SECONDS)

    except KeyboardInterrupt:
        print("\nEncerrando por CTRL+C. Até mais!")


if __name__ == "__main__":
    main()
