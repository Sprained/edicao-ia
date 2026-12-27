import argparse
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "backup_config.json"
PROJECT_META_PATTERNS = ("*.otio", "edit_plan.json", "manifest.json", "*.md", "*.txt")


def dir_size_mb(path: Path) -> float:
    if not path.exists():
        return 0.0
    total = sum(p.stat().st_size for p in path.rglob("*") if p.is_file())
    return round(total / (1024 * 1024), 2)


def copy_item(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_dir():
        shutil.copytree(src, dst, dirs_exist_ok=True)
    else:
        shutil.copy2(src, dst)


def load_config() -> dict:
    if CONFIG_PATH.exists():
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    return {}


def list_files_summary(path: Path) -> list[str]:
    if not path.exists():
        return []
    return sorted(
        f"{p.relative_to(path)} ({round(p.stat().st_size / (1024 * 1024), 2)} MB)"
        for p in path.rglob("*")
        if p.is_file()
    )


def main() -> None:
    cfg = load_config()

    parser = argparse.ArgumentParser(description="Lista arquivos gerados, arquiva backup e limpa projeto")
    parser.add_argument("--projeto", required=True, help="Nome da pasta dentro de projetos/")
    parser.add_argument("--destino-base", default=cfg.get("destino_base", "backups"), help="Pasta base dos backups")
    parser.add_argument(
        "--salvar",
        nargs="+",
        choices=["output", "projeto", "raw"],
        default=cfg.get("salvar", ["output", "projeto"]),
        help="Grupos para copiar: output (MP4/.srt), projeto (.otio/planos/roteiro), raw (brutos)",
    )
    parser.add_argument("--executar", action="store_true", help="Efetiva backup (sem isso, apenas lista)")
    parser.add_argument(
        "--limpar-projeto",
        action=argparse.BooleanOptionalAction,
        default=cfg.get("limpar_projeto", False),
        help="Remove projetos/<projeto>/ após confirmar o backup",
    )
    parser.add_argument("--salvar-config", action="store_true", help="Salva estas opções em backup_config.json")
    args = parser.parse_args()

    projeto_dir = ROOT / "projetos" / args.projeto
    if not projeto_dir.exists():
        print(f"Erro: projeto não encontrado em {projeto_dir}", file=sys.stderr)
        sys.exit(1)

    raw_dir = projeto_dir / "raw"
    work_dir = projeto_dir / "work"
    out_dir = projeto_dir / "output"

    print(f"Inventário de projetos/{args.projeto}/ (Remotion não incluído — biblioteca permanente):")
    for nome, pasta in (("raw", raw_dir), ("work", work_dir), ("output", out_dir)):
        print(f"\n  [{nome}/] — {dir_size_mb(pasta):.2f} MB")
        for item in list_files_summary(pasta):
            print(f"    - {item}")
    print(f"\n  TOTAL: {dir_size_mb(projeto_dir):.2f} MB")

    if CONFIG_PATH.exists():
        print(f"\nConfig salva encontrada ({CONFIG_PATH.name}): {cfg}")
    else:
        print("\nNenhuma configuração de backup salva ainda (primeira execução).")

    if not args.executar:
        print("\nModo leitura (nada foi movido ou apagado). Use --executar após confirmar.")
        return

    if args.salvar_config:
        nova_cfg = {
            "destino_base": args.destino_base,
            "salvar": args.salvar,
            "limpar_projeto": args.limpar_projeto,
        }
        CONFIG_PATH.write_text(json.dumps(nova_cfg, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\nPreferências de backup salvas em: {CONFIG_PATH}")

    base = Path(args.destino_base).expanduser()
    destino = (base if base.is_absolute() else (ROOT / base)) / args.projeto
    destino.mkdir(parents=True, exist_ok=True)

    if "output" in args.salvar and out_dir.exists():
        copy_item(out_dir, destino / "output")
        print(f"Copiado output/ -> {destino / 'output'}")

    if "projeto" in args.salvar:
        meta_dst = destino / "projeto"
        for src_base in (projeto_dir, work_dir):
            if not src_base.exists():
                continue
            for pattern in PROJECT_META_PATTERNS:
                for f in src_base.glob(pattern):
                    if f.is_file():
                        copy_item(f, meta_dst / f.name)
        print(f"Copiados metadados (.otio/planos/roteiro) -> {meta_dst}")

    if "raw" in args.salvar and raw_dir.exists():
        copy_item(raw_dir, destino / "raw")
        print(f"Copiado raw/ -> {destino / 'raw'}")

    print(f"\nBackup concluído em: {destino} ({dir_size_mb(destino):.2f} MB)")

    if args.limpar_projeto:
        shutil.rmtree(projeto_dir)
        print(f"Pasta limpa: {projeto_dir} removida.")


if __name__ == "__main__":
    main()
