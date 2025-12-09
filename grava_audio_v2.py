#!/usr/bin/env python3
import argparse
import datetime
import os
import signal
import sys
from pathlib import Path
from subprocess import Popen, PIPE


def parse_args():
    parser = argparse.ArgumentParser(
        description="Captura áudio de um monitor Pulse/PipeWire em chunks sequenciais."
    )
    parser.add_argument(
        "--monitor",
        "-m",
        required=True,
        help="Nome da fonte (source) para capturar, ex.: virtual_output_1.monitor",
    )
    parser.add_argument(
        "--duration",
        "-d",
        type=int,
        default=30,
        help="Duração de cada arquivo em segundos (default: 30)",
    )
    parser.add_argument(
        "--format",
        "-f",
        choices=["wav", "mp3", "flac"],
        default="wav",
        help="Formato de saída (wav, mp3, flac). Default: wav",
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        default="gravacoes",
        help="Diretório de saída para os arquivos de áudio (default: ./gravacoes)",
    )
    parser.add_argument(
        "--prefix",
        "-p",
        default="gravacao",
        help="Prefixo do nome dos arquivos (default: gravacao)",
    )
    return parser.parse_args()


def get_codec_for_format(fmt: str) -> str:
    """Mapeia formato de saída para codec de áudio do ffmpeg."""
    if fmt == "wav":
        return "pcm_s16le"
    if fmt == "mp3":
        return "libmp3lame"
    if fmt == "flac":
        return "flac"
    # fallback (não deveria chegar aqui por causa do choices do argparse)
    return "pcm_s16le"


def main():
    args = parse_args()

    monitor = args.monitor
    duration = args.duration
    out_format = args.format
    output_dir = Path(args.output_dir)
    prefix = args.prefix

    output_dir.mkdir(parents=True, exist_ok=True)

    codec = get_codec_for_format(out_format)

    print(f"Capturando do monitor: {monitor}")
    print(f"Formato de saída   : {out_format} (codec {codec})")
    print(f"Duração por arquivo: {duration} s")
    print(f"Diretório de saída : {output_dir}")
    print("Pressione CTRL+C para interromper.\n")

    # Tratamento de CTRL+C mais limpo
    stop = False

    def handle_sigint(sig, frame):
        nonlocal stop
        stop = True
        print("\nEncerrando captura...")

    signal.signal(signal.SIGINT, handle_sigint)

    file_index = 0

    while not stop:
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        file_index += 1
        filename = f"{prefix}_{ts}_{file_index:04d}.{out_format}"
        output_path = output_dir / filename

        print(f"[+] Gravando: {output_path} ({duration}s)")

        # Comando parec: captura float32le 48k stereo
        parec_cmd = [
            "parec",
            "-d",
            monitor,
            "--format=float32le",
            "--rate=48000",
            "--channels=2",
        ]

        # Comando ffmpeg:
        #   entrada: f32le 48k 2ch via stdin
        #   saída:   mono 16k com codec adequado (wav/mp3/flac)
        ffmpeg_cmd = [
            "ffmpeg",
            "-loglevel",
            "error",
            "-f",
            "f32le",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-i",
            "pipe:0",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-t",
            str(duration),
            "-c:a",
            codec,
            str(output_path),
        ]

        # Inicia parec -> ffmpeg (pipeline)
        p_parec = None
        p_ffmpeg = None
        try:
            p_parec = Popen(parec_cmd, stdout=PIPE)
            p_ffmpeg = Popen(ffmpeg_cmd, stdin=p_parec.stdout)

            # Muito importante para não bloquear:
            if p_parec.stdout is not None:
                p_parec.stdout.close()

            # Espera ffmpeg terminar esse chunk
            p_ffmpeg.wait()

        except Exception as e:
            print(f"[X] Erro durante captura: {e}")
            break
        finally:
            # Tenta encerrar parec se ainda estiver vivo
            if p_parec is not None and p_parec.poll() is None:
                try:
                    p_parec.terminate()
                except Exception:
                    pass
            if p_ffmpeg is not None and p_ffmpeg.poll() is None:
                try:
                    p_ffmpeg.terminate()
                except Exception:
                    pass

        print(f"[✓] Arquivo salvo: {output_path}\n")

    print("Captura finalizada.")


if __name__ == "__main__":
    main()
