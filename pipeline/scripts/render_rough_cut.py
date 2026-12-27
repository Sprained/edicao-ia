import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def calc_preview_size(width: int, height: int, max_short_side: int = 720) -> tuple[int, int]:
    """Reduz proporcionalmente para preview rápido garantindo dimensões pares (exigência do H.264)."""
    short_side = min(width, height)
    if short_side <= max_short_side:
        return width - (width % 2), height - (height % 2)
    scale = max_short_side / short_side
    pw = int(round(width * scale))
    ph = int(round(height * scale))
    return pw - (pw % 2), ph - (ph % 2)


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera preview rápido (MP4) dos cortes definidos em work/edit_plan.json")
    parser.add_argument("--projeto", required=True, help="Nome da pasta dentro de projetos/")
    args = parser.parse_args()

    projeto_dir = ROOT / "projetos" / args.projeto
    raw_dir = projeto_dir / "raw"
    work_dir = projeto_dir / "work"

    plan_path = work_dir / "edit_plan.json"
    manifest_path = work_dir / "manifest.json"
    if not plan_path.exists():
        print(f"Erro: {plan_path} não encontrado.", file=sys.stderr)
        sys.exit(1)

    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    cuts = plan.get("cuts", [])
    if not cuts:
        print("Erro: 'cuts' está vazio no edit_plan.json.", file=sys.stderr)
        sys.exit(1)

    # Mapa rápido filename -> has_audio (default True se manifest não existir)
    audio_map: dict[str, bool] = {}
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        audio_map = {c["filename"]: bool(c.get("has_audio", True)) for c in manifest.get("clips", [])}

    fps = int(plan.get("fps", 30))
    pw, ph = calc_preview_size(int(plan.get("width", 1920)), int(plan.get("height", 1080)))

    cmd = ["ffmpeg", "-y"]
    filters: list[str] = []
    concat_inputs: list[str] = []

    for idx, cut in enumerate(cuts):
        src = raw_dir / cut["file"]
        if not src.exists():
            print(f"Erro: arquivo do corte não encontrado: {src}", file=sys.stderr)
            sys.exit(1)

        start_s = float(cut["start_s"])
        end_s = float(cut["end_s"])
        dur_s = round(end_s - start_s, 4)
        if dur_s <= 0:
            print(f"Erro: corte '{cut.get('id', idx)}' tem duração <= 0.", file=sys.stderr)
            sys.exit(1)

        cmd.extend(["-ss", f"{start_s:.4f}", "-t", f"{dur_s:.4f}", "-i", str(src)])

        filters.append(
            f"[{idx}:v]scale={pw}:{ph}:force_original_aspect_ratio=decrease,"
            f"pad={pw}:{ph}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},format=yuv420p[v{idx}]"
        )
        if audio_map.get(cut["file"], True):
            filters.append(f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo[a{idx}]")
        else:
            filters.append(f"anullsrc=r=48000:cl=stereo:d={dur_s:.4f}[a{idx}]")

        concat_inputs.append(f"[v{idx}][a{idx}]")

    filters.append(f"{''.join(concat_inputs)}concat=n={len(cuts)}:v=1:a=1[vout][aout]")

    out_path = work_dir / "rough_cut_preview.mp4"
    cmd.extend([
        "-filter_complex", ";".join(filters),
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-crf", "28",
        "-c:a", "aac",
        "-b:a", "128k",
        str(out_path),
    ])

    print(f"Renderizando rough cut preview ({len(cuts)} cortes, {pw}x{ph} @ {fps}fps)...")
    subprocess.run(cmd, check=True)
    total_s = round(sum(float(c["end_s"]) - float(c["start_s"]) for c in cuts), 2)
    print(f"\nPreview pronto ({total_s}s): {out_path}")


if __name__ == "__main__":
    main()
