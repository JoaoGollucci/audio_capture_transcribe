import subprocess
import sys
import wave
import datetime
import time

# === Configurações de captura ===
DEVICE_NAME = 'CABLE Output (VB-Audio Virtual Cable)'   # Nome do dispositivo dshow
CHANNELS = 1
SAMPLE_RATE = 16000
SAMPLE_WIDTH = 2  # 16-bit PCM
CHUNK_SIZE = 4096

# tempo para trocar arquivo (em segundos)
ROTATE_SECONDS = 600


def create_new_wav():
    """Cria um novo arquivo WAV com nome baseado no timestamp."""
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"gravacao_{ts}.wav"

    wf = wave.open(filename, "wb")
    wf.setnchannels(CHANNELS)
    wf.setsampwidth(SAMPLE_WIDTH)
    wf.setframerate(SAMPLE_RATE)

    print(f"[+] Novo arquivo iniciado: {filename}")
    return wf, time.time(), filename


def main():
    print(f"Iniciando captura de áudio via: {DEVICE_NAME}")
    print("Novo arquivo será criado a cada 30 segundos.")
    print("Pressione CTRL+C para parar...")

    # === Comando FFmpeg ===
    ffmpeg_cmd = [
        "ffmpeg",
        "-f", "dshow",
        "-i", f"audio={DEVICE_NAME}",
        "-ac", str(CHANNELS),
        "-ar", str(SAMPLE_RATE),
        "-f", "s16le",
        "-"
    ]

    # inicia ffmpeg
    process = subprocess.Popen(
        ffmpeg_cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL
    )

    # iniciar o primeiro arquivo
    wf, start_time, current_filename = create_new_wav()

    try:
        while True:
            data = process.stdout.read(CHUNK_SIZE)
            if not data:
                break

            # Escreve no arquivo atual
            wf.writeframes(data)

            # Verifica tempo para trocar o arquivo
            if time.time() - start_time >= ROTATE_SECONDS:
                wf.close()
                wf, start_time, current_filename = create_new_wav()

    except KeyboardInterrupt:
        print("\nEncerrando captura pelo usuário...")

    finally:
        try:
            wf.close()
        except:
            pass

        process.kill()
        print("Captura finalizada.")


if __name__ == "__main__":
    main()
