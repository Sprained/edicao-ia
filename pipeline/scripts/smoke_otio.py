from pathlib import Path
import subprocess

import opentimelineio as otio

FPS = 30
DURATION_SECONDS = 6
OVERLAY_DURATION_FRAMES = 90  # 3s @ 30fps (LowerThird)

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "projetos" / "teste-smoke" / "raw"
WORK_DIR = ROOT / "projetos" / "teste-smoke" / "work"


def gerar_video_teste(output_path: Path) -> None:
    """Gera um vídeo sintético de 6s com cronômetro na tela e áudio 440Hz."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-f", "lavfi",
        "-i", f"testsrc2=size=1920x1080:rate={FPS}:duration={DURATION_SECONDS}",
        "-f", "lavfi",
        "-i", f"sine=frequency=440:sample_rate=48000:duration={DURATION_SECONDS}",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-ac", "2",
        str(output_path),
    ]
    subprocess.run(cmd, check=True)


def gerar_timeline_otio(
    video_path: Path,
    otio_path: Path,
    overlay_path: Path | None = None,
) -> None:
    """Cria uma timeline .otio com cortes em V1/A1 e overlay transparente em V2."""
    otio_path.parent.mkdir(parents=True, exist_ok=True)

    timeline = otio.schema.Timeline(name="Smoke_Test_Com_Overlay")
    video_track = otio.schema.Track(name="V1", kind=otio.schema.TrackKind.Video)
    audio_track = otio.schema.Track(name="A1", kind=otio.schema.TrackKind.Audio)
    timeline.tracks.extend([video_track, audio_track])

    available_range = otio.opentime.TimeRange(
        start_time=otio.opentime.RationalTime(0, FPS),
        duration=otio.opentime.RationalTime(DURATION_SECONDS * FPS, FPS),
    )
    media_uri = video_path.resolve().as_uri()

    cortes = [
        ("Parte_1_0s_a_2s", 0, 2),
        ("Parte_2_4s_a_6s", 4, 2),
    ]

    for nome, inicio_s, duracao_s in cortes:
        source_range = otio.opentime.TimeRange(
            start_time=otio.opentime.RationalTime(inicio_s * FPS, FPS),
            duration=otio.opentime.RationalTime(duracao_s * FPS, FPS),
        )
        for track in (video_track, audio_track):
            clip = otio.schema.Clip(
                name=nome,
                media_reference=otio.schema.ExternalReference(
                    target_url=media_uri,
                    available_range=available_range,
                ),
                source_range=source_range,
            )
            track.append(clip)

    # Faixa V2 com o overlay transparente do Remotion entrando em 0.5s
    if overlay_path and overlay_path.exists():
        overlay_track = otio.schema.Track(name="V2_Overlays", kind=otio.schema.TrackKind.Video)
        overlay_range = otio.opentime.TimeRange(
            start_time=otio.opentime.RationalTime(0, FPS),
            duration=otio.opentime.RationalTime(OVERLAY_DURATION_FRAMES, FPS),
        )
        # Gap de 15 frames (0.5s) antes de o LowerThird aparecer
        overlay_track.append(
            otio.schema.Gap(
                source_range=otio.opentime.TimeRange(
                    start_time=otio.opentime.RationalTime(0, FPS),
                    duration=otio.opentime.RationalTime(15, FPS),
                )
            )
        )
        overlay_track.append(
            otio.schema.Clip(
                name="LowerThird_Overlay",
                media_reference=otio.schema.ExternalReference(
                    target_url=overlay_path.resolve().as_uri(),
                    available_range=overlay_range,
                ),
                source_range=overlay_range,
            )
        )
        timeline.tracks.append(overlay_track)

    otio.adapters.write_to_file(timeline, str(otio_path))


def main() -> None:
    video_path = RAW_DIR / "teste.mp4"
    overlay_path = WORK_DIR / "lower_third.mov"
    otio_path = WORK_DIR / "teste.otio"

    if not video_path.exists():
        print(f"Gerando vídeo sintético em: {video_path}")
        gerar_video_teste(video_path)

    print(f"Gerando timeline OTIO em: {otio_path}")
    gerar_timeline_otio(video_path, otio_path, overlay_path=overlay_path)

    print("\nPronto! Agora importe no DaVinci Resolve:")
    print(f"  Arquivo > Importar > Linha de Tempo... -> {otio_path}")


if __name__ == "__main__":
    main()
