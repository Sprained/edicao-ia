import argparse
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from faster_whisper import WhisperModel

ROOT = Path(__file__).resolve().parents[2]


def format_srt_time(seconds: float) -> str:
    """Formata segundos (float) no padrão SRT: HH:MM:SS,mmm."""
    ms_total = max(0, int(round(seconds * 1000)))
    horas, resto = divmod(ms_total, 3_600_000)
    minutos, resto = divmod(resto, 60_000)
    segundos, ms = divmod(resto, 1000)
    return f"{horas:02d}:{minutos:02d}:{segundos:02d},{ms:03d}"


def write_srt(segments: list[dict], srt_path: Path) -> None:
    linhas: list[str] = []
    for idx, seg in enumerate(segments, start=1):
        inicio = format_srt_time(seg["start"])
        fim = format_srt_time(seg["end"])
        linhas.append(f"{idx}\n{inicio} --> {fim}\n{seg['text']}\n")
    srt_path.write_text("\n".join(linhas), encoding="utf-8")


def load_audio_ffmpeg(path: str, sample_rate: int = 16000) -> np.ndarray:
    """Decodifica áudio via FFmpeg para float32 mono 16kHz (evita quebra de API do PyAV)."""
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-i", path,
        "-vn",
        "-ac", "1",
        "-ar", str(sample_rate),
        "-f", "s16le",
        "-",
    ]
    res = subprocess.run(cmd, capture_output=True, check=True)
    return np.frombuffer(res.stdout, dtype=np.int16).astype(np.float32) / 32768.0


def transcribe_clip(model: WhisperModel, clip: dict, idioma: str | None) -> dict:
    audio = load_audio_ffmpeg(clip["path"])
    raw_segments, info = model.transcribe(
        audio,
        language=idioma,
        vad_filter=True,
        word_timestamps=True,
    )

    segments: list[dict] = []
    for seg in raw_segments:
        words = [
            {
                "word": w.word.strip(),
                "start": round(w.start, 3),
                "end": round(w.end, 3),
            }
            for w in (seg.words or [])
        ]
        segments.append(
            {
                "start": round(seg.start, 3),
                "end": round(seg.end, 3),
                "text": seg.text.strip(),
                "words": words,
            }
        )

    return {
        "filename": clip["filename"],
        "path": clip["path"],
        "language": info.language,
        "duration_s": clip["duration_s"],
        "segments": segments,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Transcreve os vídeos do manifest.json com faster-whisper")
    parser.add_argument("--projeto", required=True, help="Nome da pasta dentro de projetos/")
    parser.add_argument("--modelo", default="small", help="Modelo Whisper (tiny, base, small, medium, large-v3)")
    parser.add_argument("--idioma", default="pt", help="Idioma (ex.: pt, en) ou 'auto' para detecção automática")
    args = parser.parse_args()

    work_dir = ROOT / "projetos" / args.projeto / "work"
    manifest_path = work_dir / "manifest.json"
    if not manifest_path.exists():
        print(f"Erro: rode inspect_media.py primeiro ({manifest_path} não encontrado).", file=sys.stderr)
        sys.exit(1)

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    out_dir = work_dir / "transcripts"
    out_dir.mkdir(parents=True, exist_ok=True)

    idioma = None if args.idioma == "auto" else args.idioma
    print(f"Carregando modelo Whisper '{args.modelo}' (int8/cpu)...")
    model = WhisperModel(args.modelo, device="cpu", compute_type="int8")

    for clip in manifest["clips"]:
        if not clip["has_audio"]:
            print(f"- {clip['filename']}: sem áudio, pulando.")
            continue

        print(f"\nTranscrevendo {clip['filename']} ({clip['duration_s']}s)...")
        data = transcribe_clip(model, clip, idioma)
        stem = Path(clip["filename"]).stem

        json_path = out_dir / f"{stem}.json"
        srt_path = out_dir / f"{stem}.srt"
        json_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        write_srt(data["segments"], srt_path)

        print(f"  Salvo: {json_path.name} ({len(data['segments'])} trechos de fala)")
        for seg in data["segments"]:
            print(f"  [{seg['start']:6.2f}s - {seg['end']:6.2f}s] {seg['text']}")


if __name__ == "__main__":
    main()
