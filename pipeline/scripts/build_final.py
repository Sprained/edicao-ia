import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

import opentimelineio as otio

ROOT = Path(__file__).resolve().parents[2]
REMOTION_DIR = ROOT / "remotion"

SRT_TIME_RE = re.compile(
    r"(\d{2}):(\d{2}):(\d{2}),(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2}),(\d{3})"
)


def probe_duration(path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(res.stdout.strip())


def format_srt_time(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    horas, resto = divmod(ms_total, 3_600_000)
    minutos, resto = divmod(resto, 60_000)
    segundos, ms = divmod(resto, 1000)
    return f"{horas:02d}:{minutos:02d}:{segundos:02d},{ms:03d}"


def parse_srt(srt_path: Path) -> list[dict]:
    """Lê um arquivo .srt e retorna lista de {start_s, end_s, text} para o Remotion Captions."""
    if not srt_path.exists():
        return []
    blocks = re.split(r"\r?\n\r?\n", srt_path.read_text(encoding="utf-8").strip())
    items: list[dict] = []
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if len(lines) < 3:
            continue
        match = SRT_TIME_RE.search(lines[1])
        if not match:
            continue
        h1, m1, s1, ms1, h2, m2, s2, ms2 = map(int, match.groups())
        start_s = round(h1 * 3600 + m1 * 60 + s1 + ms1 / 1000.0, 3)
        end_s = round(h2 * 3600 + m2 * 60 + s2 + ms2 / 1000.0, 3)
        text = " ".join(lines[2:])
        items.append({"start_s": start_s, "end_s": end_s, "text": text})
    return items


def build_synced_srt(cuts: list[dict], transcripts_dir: Path, srt_out: Path) -> bool:
    """Remapeia as palavras transcritas dos brutos para o tempo da timeline cortada."""
    if not transcripts_dir.exists():
        return False

    cache: dict[str, list[dict]] = {}
    timeline_words: list[dict] = []
    offset_s = 0.0

    for cut in cuts:
        stem = Path(cut["file"]).stem
        if stem not in cache:
            tpath = transcripts_dir / f"{stem}.json"
            if tpath.exists():
                tdata = json.loads(tpath.read_text(encoding="utf-8"))
                words = [w for seg in tdata.get("segments", []) for w in seg.get("words", [])]
                cache[stem] = words
            else:
                cache[stem] = []

        c_start = float(cut["start_s"])
        c_end = float(cut["end_s"])
        for w in cache[stem]:
            w_mid = (float(w["start"]) + float(w["end"])) / 2.0
            if c_start <= w_mid <= c_end:
                timeline_words.append({
                    "word": w["word"],
                    "start": max(offset_s, offset_s + (float(w["start"]) - c_start)),
                    "end": min(offset_s + (c_end - c_start), offset_s + (float(w["end"]) - c_start)),
                })
        offset_s += c_end - c_start

    if not timeline_words:
        return False

    blocos: list[dict] = []
    atual: list[dict] = []
    for w in timeline_words:
        if atual and (len(atual) >= 7 or (w["start"] - atual[-1]["end"]) > 0.6):
            blocos.append({
                "start": atual[0]["start"],
                "end": atual[-1]["end"],
                "text": " ".join(x["word"] for x in atual),
            })
            atual = []
        atual.append(w)
    if atual:
        blocos.append({
            "start": atual[0]["start"],
            "end": atual[-1]["end"],
            "text": " ".join(x["word"] for x in atual),
        })

    linhas = [
        f"{i}\n{format_srt_time(b['start'])} --> {format_srt_time(b['end'])}\n{b['text']}\n"
        for i, b in enumerate(blocos, start=1)
    ]
    srt_out.parent.mkdir(parents=True, exist_ok=True)
    srt_out.write_text("\n".join(linhas), encoding="utf-8")
    return True


def render_overlays(
    overlays: list[dict],
    overlays_dir: Path,
    srt_path: Path,
    skip_existing: bool,
) -> list[dict]:
    """Renderiza cada overlay configurado no Remotion em ProRes 4444 transparente."""
    overlays_dir.mkdir(parents=True, exist_ok=True)
    npx_bin = shutil.which("npx")
    if overlays and not npx_bin:
        print("Erro: 'npx' não encontrado no PATH para renderizar overlays Remotion.", file=sys.stderr)
        sys.exit(1)

    rendered: list[dict] = []
    for ov in overlays:
        ov_id = ov["id"]
        comp = ov["composition"]
        props = dict(ov.get("props", {}))
        if ov.get("from_srt"):
            props["items"] = parse_srt(srt_path)

        props_file = overlays_dir / f"{ov_id}_props.json"
        props_file.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")

        out_mov = overlays_dir / f"{ov_id}.mov"
        if not (skip_existing and out_mov.exists()):
            print(f"Renderizando overlay Remotion '{ov_id}' ({comp})...")
            cmd = [
                npx_bin,
                "remotion", "render",
                comp,
                str(out_mov),
                "--codec=prores",
                "--prores-profile=4444",
                "--pixel-format=yuva444p10le",
                "--image-format=png",
                "--concurrency=100%",
                f"--props={props_file}",
            ]
            subprocess.run(cmd, cwd=str(REMOTION_DIR), check=True)

        dur_s = probe_duration(out_mov)
        rendered.append({
            "id": ov_id,
            "at_s": float(ov["at_s"]),
            "duration_s": dur_s,
            "path": out_mov,
        })

    return rendered


def build_otio(
    plan: dict,
    raw_dir: Path,
    manifest_map: dict[str, dict],
    rendered_overlays: list[dict],
    otio_out: Path,
) -> None:
    """Gera timeline .otio multi-track editável (V1, A1 e V2+ Overlays)."""
    fps = int(plan.get("fps", 30))
    timeline = otio.schema.Timeline(name=plan.get("projeto", "Projeto"))
    v1 = otio.schema.Track(name="V1", kind=otio.schema.TrackKind.Video)
    a1 = otio.schema.Track(name="A1", kind=otio.schema.TrackKind.Audio)
    timeline.tracks.extend([v1, a1])

    for cut in plan["cuts"]:
        src = (raw_dir / cut["file"]).resolve()
        info = manifest_map.get(cut["file"], {})
        total_dur_s = float(info.get("duration_s") or probe_duration(src))
        has_audio = bool(info.get("has_audio", True))

        start_frames = int(round(float(cut["start_s"]) * fps))
        dur_frames = int(round((float(cut["end_s"]) - float(cut["start_s"])) * fps))

        available_range = otio.opentime.TimeRange(
            start_time=otio.opentime.RationalTime(0, fps),
            duration=otio.opentime.RationalTime(int(round(total_dur_s * fps)), fps),
        )
        source_range = otio.opentime.TimeRange(
            start_time=otio.opentime.RationalTime(start_frames, fps),
            duration=otio.opentime.RationalTime(dur_frames, fps),
        )
        media_ref = otio.schema.ExternalReference(
            target_url=src.as_uri(),
            available_range=available_range,
        )

        v1.append(otio.schema.Clip(name=cut.get("label") or cut["id"], media_reference=media_ref, source_range=source_range))
        if has_audio:
            a1.append(otio.schema.Clip(name=cut.get("label") or cut["id"], media_reference=media_ref, source_range=source_range))
        else:
            a1.append(otio.schema.Gap(source_range=otio.opentime.TimeRange(
                start_time=otio.opentime.RationalTime(0, fps),
                duration=otio.opentime.RationalTime(dur_frames, fps),
            )))

    if rendered_overlays:
        ordered = sorted(rendered_overlays, key=lambda x: x["at_s"])
        tracks_state: list[tuple[otio.schema.Track, int]] = []

        for ov in ordered:
            start_f = int(round(ov["at_s"] * fps))
            dur_f = int(round(ov["duration_s"] * fps))

            placed = False
            for i, (trk, cursor_f) in enumerate(tracks_state):
                if start_f >= cursor_f:
                    if start_f > cursor_f:
                        trk.append(otio.schema.Gap(source_range=otio.opentime.TimeRange(
                            start_time=otio.opentime.RationalTime(0, fps),
                            duration=otio.opentime.RationalTime(start_f - cursor_f, fps),
                        )))
                    ov_range = otio.opentime.TimeRange(
                        start_time=otio.opentime.RationalTime(0, fps),
                        duration=otio.opentime.RationalTime(dur_f, fps),
                    )
                    trk.append(otio.schema.Clip(
                        name=ov["id"],
                        media_reference=otio.schema.ExternalReference(
                            target_url=ov["path"].resolve().as_uri(),
                            available_range=ov_range,
                        ),
                        source_range=ov_range,
                    ))
                    tracks_state[i] = (trk, start_f + dur_f)
                    placed = True
                    break

            if not placed:
                trk = otio.schema.Track(name=f"V{len(tracks_state) + 2}_Overlays", kind=otio.schema.TrackKind.Video)
                if start_f > 0:
                    trk.append(otio.schema.Gap(source_range=otio.opentime.TimeRange(
                        start_time=otio.opentime.RationalTime(0, fps),
                        duration=otio.opentime.RationalTime(start_f, fps),
                    )))
                ov_range = otio.opentime.TimeRange(
                    start_time=otio.opentime.RationalTime(0, fps),
                    duration=otio.opentime.RationalTime(dur_f, fps),
                )
                trk.append(otio.schema.Clip(
                    name=ov["id"],
                    media_reference=otio.schema.ExternalReference(
                        target_url=ov["path"].resolve().as_uri(),
                        available_range=ov_range,
                    ),
                    source_range=ov_range,
                ))
                tracks_state.append((trk, start_f + dur_f))
                timeline.tracks.append(trk)

    otio_out.parent.mkdir(parents=True, exist_ok=True)
    otio.adapters.write_to_file(timeline, str(otio_out))


def build_mp4(
    plan: dict,
    raw_dir: Path,
    manifest_map: dict[str, dict],
    rendered_overlays: list[dict],
    mp4_out: Path,
    qualidade: str,
) -> None:
    """Compõe vídeo cortado + áudio tratado + overlays transparentes num MP4 via FFmpeg."""
    fps = int(plan.get("fps", 30))
    w = int(plan.get("width", 1920))
    h = int(plan.get("height", 1080))
    cuts = plan["cuts"]

    cmd = ["ffmpeg", "-y"]
    filters: list[str] = []
    concat_inputs: list[str] = []

    for idx, cut in enumerate(cuts):
        src = raw_dir / cut["file"]
        start_s = float(cut["start_s"])
        dur_s = round(float(cut["end_s"]) - start_s, 4)
        cmd.extend(["-ss", f"{start_s:.4f}", "-t", f"{dur_s:.4f}", "-i", str(src)])

        filters.append(
            f"[{idx}:v]scale={w}:{h}:force_original_aspect_ratio=decrease,"
            f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},format=yuv420p[v{idx}]"
        )
        has_audio = bool(manifest_map.get(cut["file"], {}).get("has_audio", True))
        if has_audio:
            filters.append(f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo[a{idx}]")
        else:
            filters.append(f"anullsrc=r=48000:cl=stereo:d={dur_s:.4f}[a{idx}]")
        concat_inputs.append(f"[v{idx}][a{idx}]")

    filters.append(f"{''.join(concat_inputs)}concat=n={len(cuts)}:v=1:a=1[vbase][abase]")

    audio_cfg = plan.get("audio", {})
    audio_chain: list[str] = []
    if audio_cfg.get("denoise"):
        audio_chain.append("afftdn=nf=-25")
    if audio_cfg.get("normalize", True):
        audio_chain.append("loudnorm=I=-16:TP=-1.5:LRA=11")

    if audio_chain:
        filters.append(f"[abase]{','.join(audio_chain)}[aout]")
    else:
        filters.append("[abase]acopy[aout]")

    cur_v = "vbase"
    base_input_idx = len(cuts)
    for k, ov in enumerate(rendered_overlays):
        inp_idx = base_input_idx + k
        cmd.extend(["-i", str(ov["path"])])
        at_s = ov["at_s"]
        end_s = at_s + ov["duration_s"]
        next_v = f"vov{k}"
        filters.append(f"[{inp_idx}:v]scale={w}:{h},setpts=PTS-STARTPTS+{at_s:.4f}/TB[ov{k}]")
        filters.append(
            f"[{cur_v}][ov{k}]overlay=0:0:eof_action=pass:shortest=0:"
            f"enable='between(t,{at_s:.4f},{end_s:.4f})'[{next_v}]"
        )
        cur_v = next_v

    preset = "ultrafast" if qualidade == "preview" else "medium"
    crf = "26" if qualidade == "preview" else "18"
    abitrate = "128k" if qualidade == "preview" else "192k"

    mp4_out.parent.mkdir(parents=True, exist_ok=True)
    cmd.extend([
        "-filter_complex", ";".join(filters),
        "-map", f"[{cur_v}]",
        "-map", "[aout]",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-preset", preset,
        "-crf", crf,
        "-c:a", "aac",
        "-b:a", abitrate,
        "-movflags", "+faststart",
        str(mp4_out),
    ])

    print(f"Renderizando MP4 ({qualidade}) em: {mp4_out}...")
    subprocess.run(cmd, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Monta .otio, .srt sincronizado e/ou MP4 final a partir do edit_plan.json")
    parser.add_argument("--projeto", required=True, help="Nome da pasta dentro de projetos/")
    parser.add_argument("--modo", choices=["otio", "mp4", "ambos"], default="ambos")
    parser.add_argument("--qualidade", choices=["preview", "final"], default="final")
    parser.add_argument("--skip-overlays", action="store_true", help="Reaproveita overlays já renderizados em work/overlays/")
    parser.add_argument("--regenerar-srt", action="store_true", help="Sobrescreve output/<projeto>.srt a partir das transcrições")
    args = parser.parse_args()

    projeto_dir = ROOT / "projetos" / args.projeto
    raw_dir = projeto_dir / "raw"
    work_dir = projeto_dir / "work"
    out_dir = projeto_dir / "output"

    plan_path = work_dir / "edit_plan.json"
    if not plan_path.exists():
        print(f"Erro: {plan_path} não encontrado.", file=sys.stderr)
        sys.exit(1)

    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    manifest_map: dict[str, dict] = {}
    manifest_path = work_dir / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest_map = {c["filename"]: c for c in manifest.get("clips", [])}

    srt_path = out_dir / f"{args.projeto}.srt"
    if args.regenerar_srt or not srt_path.exists():
        if build_synced_srt(plan["cuts"], work_dir / "transcripts", srt_path):
            print(f"Legenda sincronizada gerada em: {srt_path}")
    else:
        print(f"Mantendo legenda existente (revisada): {srt_path}")

    rendered_overlays = render_overlays(
        plan.get("overlays", []),
        work_dir / "overlays",
        srt_path=srt_path,
        skip_existing=args.skip_overlays,
    )

    if args.modo in ("otio", "ambos"):
        otio_path = work_dir / f"{args.projeto}.otio"
        build_otio(plan, raw_dir, manifest_map, rendered_overlays, otio_path)
        print(f"Timeline OTIO gerada em: {otio_path}")

    if args.modo in ("mp4", "ambos"):
        mp4_path = (
            work_dir / "final_preview.mp4"
            if args.qualidade == "preview"
            else out_dir / f"{args.projeto}.mp4"
        )
        build_mp4(plan, raw_dir, manifest_map, rendered_overlays, mp4_path, args.qualidade)
        print(f"MP4 gerado em: {mp4_path}")


if __name__ == "__main__":
    main()
