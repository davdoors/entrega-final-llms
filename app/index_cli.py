"""Comandos reproducibles: python -m app.index_cli {build,load,search}."""

import argparse
import json
import sys

from app.config import Settings
from app.index_store import build_index, load_index


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build")
    build.add_argument("--rebuild", action="store_true")
    commands.add_parser("load")
    search = commands.add_parser("search")
    search.add_argument("question")
    args = parser.parse_args()
    try:
        settings = Settings()
        if args.command == "build":
            build_index(settings, rebuild=args.rebuild)
        else:
            index = load_index(settings)
            if args.command == "search":
                for result in index.search(args.question, top_k=settings.top_k):
                    print(json.dumps({"content": result.chunk.content, "source": result.chunk.source,
                                      "page": result.chunk.page, "score": result.score}, ensure_ascii=False))
        print(f"Índice {args.command}: OK ({settings.index_path})")
        return 0
    except Exception as exc:
        # Nunca imprimir errores del proveedor: pueden contener datos de petición.
        from app.index_store import IndexStoreError
        if isinstance(exc, (IndexStoreError, FileNotFoundError)):
            print(str(exc), file=sys.stderr)
        else:
            print(f"Operación fallida ({type(exc).__name__}). Comprueba configuración, clave y acceso al proveedor.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
