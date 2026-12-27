import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".insv"}


def parse_fps(rate_str: str | None) -> float:
    """Converte fração do ffprobe (ex.: '30000/1001' ou '30/1') para float."""
    if not rate_str or rate_str == "0/0":
        return 0.0
    if "/" in rate_str:
        num, den = rate_str.split("/", 1)
        return round(float(num) / float(den), 3) if float(den) else 0.0
    return round(float(rate_str), 3)


def inspect_file(path: Path) -> dict:
    """Executa ffprobe em um arquivo e extrai metadados relevantes para o pipeline."""
    is_insv = path.suffix.lower() == ".insv"
    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    probe = json.loads(result.stdout)

    streams = probe.get("streams", [])
    fmt = probe.get("format", {})

    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    side_data = (video_stream or {}).get("side_data_list", [])
    has_spherical = any(
        "spherical" in str(sd.get("side_data_type", "")).lower()
        for sd in side_data
    )

    return {
        "filename": path.name,
        "path": str(path.resolve()),
        "size_mb": round(path.stat().st_size / (1024 * 1024), 2),
        "duration_s": round(float(fmt.get("duration", 0.0)), 3),
        "width": video_stream.get("width") if video_stream else None,
        "height": video_stream.get("height") if video_stream else None,
        "fps": parse_fps(video_stream.get("avg_frame_rate") if video_stream else None),
        "video_codec": video_stream.get("codec_name") if video_stream else None,
        "has_audio": audio_stream is not None,
        "audio_codec": audio_stream.get("codec_name") if audio_stream else None,
        "audio_sample_rate": int(audio_stream["sample_rate"]) if audio_stream and audio_stream.get("sample_rate") else None,
        "is_360": is_insv or has_spherical,
        "needs_insta360_stitch": is_insv,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspeciona vídeos em projetos/<nome>/raw/ e gera work/manifest.json")
    parser.add_argument("--projeto", required=True, help="Nome da pasta dentro de projetos/")
    args = parser.parse_args()

    projeto_dir = ROOT / "projetos" / args.projeto
    raw_dir = projeto_dir / "raw"
    work_dir = projeto_dir / "work"

    if not raw_dir.exists():
        print(f"Erro: pasta não encontrada: {raw_dir}", file=sys.stderr)
        sys.exit(1)

    arquivos = sorted(
        p for p in raw_dir.iterdir()
        if p.is_file() and p.suffix.lower() in VIDEO_EXTENSIONS
    )
    if not arquivos:
        print(f"Nenhum vídeo encontrado em {raw_dir}", file=sys.stderr)
        sys.exit(1)

    clips = [inspect_file(p) for p in arquivos]
    manifest = {
        "projeto": args.projeto,
        "raw_dir": str(raw_dir.resolve()),
        "total_clips": len(clips),
        "total_duration_s": round(sum(c["duration_s"] for c in clips), 3),
        "clips": clips,
    }

    work_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = work_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Manifest gerado em: {manifest_path}\n")
    for c in clips:
        tag_360 = " [360°]" if c["is_360"] else ""
        aviso_insv = " ⚠️ (.insv precisa passar no Insta360 Studio)" if c["needs_insta360_stitch"] else ""
        print(
            f"- {c['filename']}: {c['width']}x{c['height']} @ {c['fps']}fps | "
            f"{c['duration_s']}s | áudio: {c['audio_codec'] or 'sem áudio'}{tag_360}{aviso_insv}"
        )


if __name__ == "__main__":
    main()
