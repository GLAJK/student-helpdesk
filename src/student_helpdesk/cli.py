"""
Command-line interface for student-helpdesk.

    student-helpdesk serve       start the HTTP API (docs at /docs)
    student-helpdesk ingest      add PDF, TXT or MD files to the document set
    student-helpdesk documents   list the documents we hold
    student-helpdesk ask         answer one question from the terminal
"""

import argparse
import contextlib
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from pydantic import ValidationError

from student_helpdesk import __version__
from student_helpdesk.core.config import Settings, format_config_error, get_settings
from student_helpdesk.core.enums import LogLevel
from student_helpdesk.core.errors import AppError
from student_helpdesk.core.logging import setup_logging


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="student-helpdesk",
        description="Answer students' questions from Delta University's own documents.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True, metavar="<command>")

    serve = commands.add_parser("serve", help="start the HTTP API")
    serve.add_argument(
        "--host",
        default="127.0.0.1",
        help="address to listen on (default: this machine only, the API has no login)",
    )
    serve.add_argument("--port", type=int, default=8000, help="port to listen on (default: 8000)")
    serve.add_argument("--reload", action="store_true", help="restart when the code changes")

    ingest = commands.add_parser("ingest", help="add documents (PDF, TXT, MD) to the document set")
    ingest.add_argument("paths", nargs="+", type=Path, metavar="FILE", help="files to add")
    ingest.add_argument("--json", action="store_true", help="print the result as JSON")

    documents = commands.add_parser("documents", help="list the documents we hold")
    documents.add_argument("--json", action="store_true", help="print the result as JSON")

    ask = commands.add_parser("ask", help="answer one question from the documents")
    ask.add_argument("question", help="the question, in Arabic or English")
    ask.add_argument("--json", action="store_true", help="print the result as JSON")
    return parser


def _settings() -> Settings | None:
    """The settings, or None after printing which ones are wrong (never their values)."""
    try:
        settings = get_settings()
    except ValidationError as error:
        print(format_config_error(error), file=sys.stderr)
        return None
    # A command prints its result on stdout; keep the log quiet (and on stderr) unless it is serving
    setup_logging(
        settings.LOG_LEVEL if sys.argv[1:2] == ["serve"] else LogLevel.WARNING, settings.LOG_JSON
    )
    return settings


def _cmd_serve(args: argparse.Namespace) -> int:
    if _settings() is None:
        return 1
    import uvicorn

    with contextlib.suppress(KeyboardInterrupt):  # Ctrl+C stops a server: normal, not an error
        uvicorn.run("student_helpdesk.main:app", host=args.host, port=args.port, reload=args.reload)
    return 0


def _cmd_ingest(args: argparse.Namespace) -> int:
    settings = _settings()
    if settings is None:
        return 1
    from student_helpdesk.container import build_components
    from student_helpdesk.services.ingestion import IngestionService

    components = build_components(settings)
    service = IngestionService(components.files, components.registry, settings)
    results, failed = [], 0
    for path in args.paths:
        try:
            with path.open("rb") as content:
                record, created = service.ingest(path.name, content)
        except OSError as error:
            print(f"error: cannot read '{path}': {error.strerror}", file=sys.stderr)
            failed += 1
        except AppError as error:
            print(f"error: {path.name}: {error.message}", file=sys.stderr)
            failed += 1
        else:
            results.append(
                {
                    "id": record.id,
                    "name": record.name,
                    "created": created,
                    "chunks": len(record.chunks),
                    "warnings": record.warnings,
                }
            )
            if not args.json:
                status = "added  " if created else "already"
                print(f"{status} {record.name}  ({len(record.chunks)} chunks, id {record.id})")
                for warning in record.warnings:
                    print(f"        warning: {warning}")
    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    return 1 if failed else 0


def _cmd_documents(args: argparse.Namespace) -> int:
    settings = _settings()
    if settings is None:
        return 1
    from student_helpdesk.storage.registry import DocumentRegistry

    documents = DocumentRegistry(settings.UPLOAD_DIR / "index.json").all()
    rows = [
        {"id": d.id, "name": d.name, "type": d.type.value, "chunks": len(d.chunks)}
        for d in documents
    ]
    if args.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
    elif not rows:
        print("No documents yet. Add some with `student-helpdesk ingest FILE...`.")
    else:
        for row in rows:
            print(f"{row['id']}  {row['type']:<3}  {row['chunks']:>3} chunks  {row['name']}")
    return 0


def _cmd_ask(args: argparse.Namespace) -> int:
    settings = _settings()
    if settings is None:
        return 1
    from student_helpdesk.container import build_components
    from student_helpdesk.services.ask import AskService

    components = build_components(settings)
    try:
        answer = AskService(
            components.llm, components.ask_prompt, components.registry, settings
        ).ask(args.question)
    except AppError as error:
        print(f"error: {error.message}", file=sys.stderr)
        return 1

    if args.json:
        result = {
            "question": args.question,
            "answer": answer.text,
            "documents_used": answer.documents_used,
        }
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(answer.text)
        if answer.documents_used:
            print(f"\nRead: {', '.join(answer.documents_used)}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    handlers = {
        "serve": _cmd_serve,
        "ingest": _cmd_ingest,
        "documents": _cmd_documents,
        "ask": _cmd_ask,
    }
    return handlers[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
