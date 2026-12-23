"""Command-line entry point for the public annotation workflow."""

from argparse import ArgumentParser
from pathlib import Path
import sqlite3
import sys

from .run import DEFAULT_MODEL, prepare, reconcile, submit


def _parser():
    parser = ArgumentParser(prog="cell-masks", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("prepare", help="validate input and create a local preview")
    plan.add_argument("input", type=Path, help="CSV of marker representations or clustered H5AD")
    plan.add_argument("--labels", type=Path, required=True, help="JSON file of allowed label names")
    plan.add_argument("--output", type=Path, required=True, help="new local run directory")
    plan.add_argument("--scale", required=True, help="measurement scale of the processed values")
    plan.add_argument("--cluster-key", help="AnnData obs column with cluster assignments")
    plan.add_argument("--layer", help="AnnData measurement source, X or a named layer")
    plan.add_argument("--model", default=DEFAULT_MODEL)
    plan.add_argument("--batch-size", type=int, default=25, help="clusters per request (1–50)")
    plan.add_argument("--max-requests", type=int, default=40, help="total request attempts (1–200)")
    plan.add_argument("--max-output-tokens", type=int, default=2048, help="output tokens per request")

    send = commands.add_parser("submit", help="send or resume a prepared run")
    send.add_argument("run", type=Path)
    send.add_argument("--execute", action="store_true", required=True, help="confirm paid model calls")

    resolve = commands.add_parser("reconcile", help="record the outcome of an uncertain submission")
    resolve.add_argument("run", type=Path)
    resolve.add_argument("request", help="the request identifier in run.json")
    resolve.add_argument(
        "--resolution",
        required=True,
        choices=("confirmed-not-processed", "close-unresolved"),
        help="use confirmed-not-processed only after confirming provider disposition",
    )
    return parser


def main(argv=None):
    arguments = _parser().parse_args(argv)
    try:
        if arguments.command == "prepare":
            preview = prepare(
                arguments.input, arguments.labels, arguments.output,
                scale=arguments.scale, model=arguments.model,
                cluster_key=arguments.cluster_key, layer=arguments.layer,
                batch_size=arguments.batch_size, max_requests=arguments.max_requests,
                max_output_tokens=arguments.max_output_tokens,
            )
            print(
                f"Prepared {preview['cluster_count']} clusters in "
                f"{preview['prepared_request_count']} requests for {preview['model']}."
            )
            print(f"Review {arguments.output / 'preview.json'} before submitting.")
            return 0
        if arguments.command == "reconcile":
            reconcile(arguments.run, arguments.request, resolution=arguments.resolution)
            print(f"Recorded reconciliation for {arguments.request}.")
            return 0
        statuses = submit(arguments.run)
        print(f"Results written to {arguments.run / 'annotations.csv'}.")
        if any(status != "ok" for status in statuses.values()):
            print("Some requests need attention. See run.json for details.", file=sys.stderr)
            return 2
        return 0
    except (OSError, ValueError, sqlite3.Error) as error:
        print(f"cell-masks: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Interrupted. Inspect run.json before resubmitting an uncertain request.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
