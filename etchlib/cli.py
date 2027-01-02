"""Command-line entrypoint; no optional dependencies or startup network calls."""

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from etchlib import __version__
from etchlib.config import load_repository
from etchlib.config_format import format_repository
from etchlib.diagnostics.timing import Timings
from etchlib.output import write_output
from etchlib.plugins.loader import load_plugins
from etchlib.providers.errors import ProviderError
from etchlib.providers.observations import FactState


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="etch", description="Make your environment yours."
    )
    parser.add_argument("--version", action="version", version="Etch " + __version__)
    commands = parser.add_subparsers(dest="command")
    doctor = commands.add_parser(
        "doctor", help="diagnose configuration, providers and current state"
    )
    plan = commands.add_parser(
        "plan", help="inspect and explain changes without applying them"
    )
    plan.add_argument(
        "--verbose", "-v", action="store_true", help="show provider origins"
    )
    apply = commands.add_parser("apply", help="apply a validated staged action graph")
    apply.add_argument(
        "--verbose", "-v", action="store_true", help="stream command output"
    )
    apply.add_argument(
        "--jobs", "-j", type=int, help="maximum concurrent actions (1–64)"
    )
    apply.add_argument(
        "--allow-sudo",
        action="store_true",
        help="authorize declared elevation requests",
    )
    for command in (plan, apply):
        command.add_argument(
            "--timings",
            action="store_true",
            help="report provider call counts and durations without command output",
        )
    facts = commands.add_parser(
        "facts", help="gather built-in and selected module facts"
    )
    for command in (doctor, plan, apply, facts):
        command.add_argument(
            "modules", nargs="*", help="module names (default: all discovered modules)"
        )
        command.add_argument("--profile", help="select an ordered profile")
        command.add_argument(
            "--repo",
            type=Path,
            default=Path.cwd(),
            help="consumer repository root (default: current directory)",
        )
    importer = commands.add_parser(
        "import", help="copy a public Git module without executing it"
    )
    importer.add_argument("source")
    importer.add_argument("--path", required=True, help="source module directory")
    importer.add_argument(
        "--ref", default="HEAD", help="HEAD, full branch/tag ref or full commit"
    )
    importer.add_argument("--repo", type=Path, default=Path.cwd())
    importer.add_argument("--no-provenance", action="store_true")
    formatter = commands.add_parser(
        "format", help="format module and profile configuration"
    )
    formatter.add_argument("--repo", type=Path, default=Path.cwd())
    formatter.add_argument(
        "--check", action="store_true", help="report files that need formatting"
    )
    formatter.add_argument(
        "files", nargs="*", type=Path, help="specific module or profile files"
    )
    validator = commands.add_parser(
        "validate", help="validate module and profile configuration"
    )
    validator.add_argument("--repo", type=Path, default=Path.cwd())
    updater = commands.add_parser(
        "update", help="pull the consumer checkout and synchronize pinned submodules"
    )
    updater.add_argument("--repo", type=Path, default=Path.cwd())
    submodules = commands.add_parser(
        "submodules", help="initialize pinned consumer submodules"
    )
    submodule_commands = submodules.add_subparsers(
        dest="submodule_command", required=True
    )
    submodule_update = submodule_commands.add_parser(
        "update", help="initialize and check out recorded submodule commits"
    )
    submodule_update.add_argument("--repo", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
    # Formatting does not load consumer plugins or inspect/apply their actions.
    # Other commands share a once-imported set of implementations, bound before
    # any plugin code runs (also when main() is called more than once).
    if args.command != "format":
        from etchlib import cli_implementations as command_implementations

    timings = Timings() if getattr(args, "timings", False) else None
    try:
        if args.command == "update":
            write_output(
                "Updating consumer checkout in {}...".format(args.repo.resolve()),
                flush=True,
            )
            return command_implementations.update_repository(args.repo)
        if args.command == "submodules":
            write_output(
                "Updating pinned submodules in {}...".format(args.repo.resolve()),
                flush=True,
            )
            return command_implementations.update_submodules(args.repo)
        if args.command == "format":
            changed = format_repository(args.repo, check=args.check, files=args.files)
            if changed:
                write_output(
                    "{}: {}".format(
                        "Needs formatting" if args.check else "Formatted",
                        ", ".join(
                            str(path.relative_to(args.repo.resolve()))
                            for path in changed
                        ),
                    )
                )
            else:
                write_output("Module and profile configuration is formatted.")
            return 1 if args.check and changed else 0
        if args.command == "validate":
            command_implementations.validate_repository(args.repo)
            write_output("Configuration is valid.")
            return 0
        if args.command == "import":
            write_output(
                command_implementations.import_module(
                    args.repo,
                    args.source,
                    args.path,
                    args.ref,
                    provenance=not args.no_provenance,
                )
            )
            return 0
        inspected: set[str] = set()
        rechecking = False

        def progress(module: str) -> None:
            nonlocal rechecking
            if module not in inspected:
                write_output("Checking {}...".format(module), flush=True)
                inspected.add(module)
            elif not rechecking:
                write_output("Rechecking remaining actions...", flush=True)
                rechecking = True

        if args.command in ("plan", "apply"):
            write_output("Preparing {}...".format(args.command), flush=True)
        if args.command == "doctor":
            setup_errors = command_implementations.submodule_errors(args.repo)
            if setup_errors:
                for error in setup_errors:
                    write_output("Doctor: " + error, sys.stderr)
                return 1
        repository = load_repository(args.repo, args.profile, args.modules)
        loaded = load_plugins(
            repository.root,
            repository.defaults.get("plugins", []),
            command_implementations.core_registry(),
        )
        if args.command == "facts":
            observations = command_implementations.gather(
                command_implementations.repository_facts(repository, loaded.registry)
            )
            write_output(command_implementations.render_facts(observations))
            return (
                1
                if any(fact.state is FactState.ERROR for fact in observations.values())
                else 0
            )
        if args.command == "doctor":
            diagnosis = command_implementations.diagnose(repository, loaded.registry)
            write_output(
                command_implementations.render_doctor(
                    repository, loaded.registry, loaded.plugins, diagnosis
                )
            )
            return 1 if diagnosis.errors else 0
        if args.command == "apply":
            applied = command_implementations.apply_repository(
                repository,
                loaded.registry,
                allow_sudo=args.allow_sudo,
                jobs=args.jobs,
                on_inspect=progress,
                verbose=args.verbose,
                timings=timings.record if timings else None,
                on_start=lambda module: write_output(
                    "Applying {}...".format(module), flush=True
                ),
            )
            write_output(command_implementations.render_apply(applied))
            return 0 if applied.succeeded else 1
        if args.command == "plan":
            report = command_implementations.plan_repository(
                repository,
                loaded.registry,
                on_inspect=progress,
                collect_errors=True,
                store=command_implementations.repository_facts(
                    repository, loaded.registry, timings.record if timings else None
                ),
            )
            write_output(
                command_implementations.render_plan(
                    repository, report, loaded.plugins, args.verbose
                )
            )
            return 1 if report.errors or report.issues else 0
    except (ValueError, ProviderError, OSError) as exc:
        write_output("Etch: Error: {}".format(exc), sys.stderr)
        return 1
    finally:
        if timings is not None:
            write_output(timings.render(), sys.stderr)
    return 0
