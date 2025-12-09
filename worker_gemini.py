import os
import time
import shutil
from pathlib import Path

from dotenv import load_dotenv
from google import genai

# Carregar variáveis de ambiente
load_dotenv()

# ---------------------------
# CONFIGURAÇÕES
# ---------------------------

# Carregar chave da API do arquivo .env
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY não encontrada no arquivo .env")

# Diretório raiz onde estão os áudios (use "." para pasta atual)
ROOT_DIR = Path(".").resolve()

# Pasta para onde os áudios já processados serão movidos
PROCESSED_DIR = ROOT_DIR / "audios_processados"

# Pasta onde as transcrições serão salvas
TRANSCRIPT_DIR = ROOT_DIR / "transcricoes_gemini"

# Extensões de áudio suportadas
AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a", ".flac", ".ogg", ".opus"}

# Tempo entre varreduras
SLEEP_SECONDS = 5

# Modelo da Gemini API para entender áudio (multimodal)
# Ex.: "gemini-2.5-flash" ou outro modelo multimodal disponível na sua conta
TRANSCRIBE_MODEL = "gemini-2.5-pro"

# Prompt de contexto (instruções pro modelo)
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
    """
    Lista arquivos de áudio na raiz (ROOT_DIR) que ainda não foram movidos.
    Ignora as pastas de processados e transcrições.
    """
    files = []
    for path in ROOT_DIR.iterdir():
        if path.is_file() and path.suffix.lower() in AUDIO_EXTENSIONS:
            if path.parent not in [PROCESSED_DIR, TRANSCRIPT_DIR]:
                files.append(path)
    return files


def transcribe_with_gemini(client: genai.Client, audio_path: Path, prompt: str) -> str:
    """
    Envia o arquivo de áudio para a API da Gemini e retorna o texto transcrito.

    Estratégia:
      1) Faz upload do arquivo via Files API.
      2) Chama generate_content com prompt + arquivo.
    """
    print(f"[+] Enviando para transcrição via Gemini: {audio_path.name}")

    # Upload do arquivo de áudio
    myfile = client.files.upload(file=str(audio_path))

    # Prompt: contexto + instrução explícita de transcrição
    full_prompt = prompt.strip() + "\n\nTranscreva o conteúdo do áudio a seguir."

    # Chamada da API (áudio understanding + transcrição) :contentReference[oaicite:1]{index=1}
    response = client.models.generate_content(
        model=TRANSCRIBE_MODEL,
        contents=[full_prompt, myfile],
    )

    # response.text já contém o texto gerado
    text = (response.text or "").strip()
    return text


def save_transcript(audio_path: Path, text: str) -> Path:
    """
    Salva o texto transcrito em um arquivo .txt na pasta TRANSCRIPT_DIR.
    """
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

    # Cliente Gemini usando API key explícita
    client = genai.Client(api_key=GEMINI_API_KEY)

    try:
        while True:
            audio_files = list_audio_files()

            if not audio_files:
                time.sleep(SLEEP_SECONDS)
                continue

            for audio_path in audio_files:
                try:
                    text = transcribe_with_gemini(client, audio_path, CONTEXT_PROMPT)

                    if not text:
                        print(f"[!] Nenhum texto retornado para {audio_path.name}")
                    else:
                        save_transcript(audio_path, text)

                    move_to_processed(audio_path)

                except Exception as e:
                    print(f"[X] Erro ao processar {audio_path.name}: {e}")

            time.sleep(SLEEP_SECONDS)

    except KeyboardInterrupt:
        print("\nEncerrando por CTRL+C. Até mais!")


if __name__ == "__main__":
    main()
