"""Module-owned source links with explicit parent creation and relinking."""

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from etchlib.config import Module, compose_defaults, destination
from etchlib.providers.contracts import Context
from etchlib.providers.observations import Inspection, InspectionState
from etchlib.providers.plans import ApplyResult, ClaimKind, PathClaim, Plan, PlanStatus

from .receipts import record
from .render import describe_links
from .state import check_parent, kind
from .submodules import check_submodules


@dataclass(frozen=True)
class Link:
    destination: Path
    source: Path
    create: bool
    relink: bool
    target_match: str
    source_scope: str = "module"


def entries(config: Any, context: Context) -> tuple[Link, ...]:
    if not isinstance(config, dict) or not config:
        raise ValueError("link expects a nonempty destination-to-source dictionary")
    module = Module(context.module_name, context.module_root, {})
    result = []
    for target, value in config.items():
        raw_options = {"path": value} if isinstance(value, str) else value
        if not isinstance(raw_options, dict) or set(raw_options) - {
            "path",
            "create",
            "relink",
            "target_match",
            "source_scope",
        }:
            raise ValueError(
                "link entries accept path, create, relink, target_match and source_scope"
            )
        options = compose_defaults(
            "link",
            context.defaults.get("link", {}),
            raw_options,
            ("create", "relink", "target_match"),
        )
        for key in ("create", "relink"):
            if type(options.get(key, False)) is not bool:
                raise ValueError("link {} must be boolean".format(key))
        if options.get("target_match", "resolved") not in ("resolved", "direct"):
            raise ValueError("link target_match must be 'resolved' or 'direct'")
        scope = options.get("source_scope", "module")
        if scope not in ("module", "repo"):
            raise ValueError("link source_scope must be 'module' or 'repo'")
        owner = (
            Module("consumer repository", context.repo_root, {})
            if scope == "repo"
            else module
        )
        source = owner.asset(options.get("path"))
        result.append(
            Link(
                destination(target, context.repo_root),
                source,
                options.get("create", False),
                options.get("relink", False),
                options.get("target_match", "resolved"),
                scope,
            )
        )
    destinations = {link.destination for link in result}
    if len(destinations) != len(result):
        raise ValueError("duplicate normalized link destinations")
    for link in result:
        parent = link.destination.parent
        while parent != parent.parent:
            if parent in destinations:
                raise ValueError("link destinations cannot contain one another")
            parent = parent.parent
    sources = {link.source for link in result}
    source_ancestors = set()
    for source in sources:
        parent = source.parent
        while parent != parent.parent:
            source_ancestors.add(parent)
            parent = parent.parent
    for link in result:
        if link.destination in sources or link.destination in source_ancestors:
            raise ValueError(
                "link destination would replace a source in the same action"
            )
    return tuple(result)


def _direct_path(value: str) -> str:
    value = os.path.normpath(value)
    if os.name == "nt":
        # readlink returns Windows substitution paths; compare without resolving aliases.
        if value[:8].upper() == "\\\\?\\UNC\\":
            value = "\\\\" + value[8:]
        elif value.startswith("\\\\?\\") and value[5:7] == ":\\":
            value = value[4:]
    return os.path.normcase(os.path.normpath(value))


def needed(link: Link) -> bool:
    if not link.source.exists():
        raise ValueError("link source does not exist: {}".format(link.source))
    check_submodules(link.source)
    if link.destination == link.source or link.destination in link.source.parents:
        raise ValueError(
            "link destination would replace its own source: {}".format(link.destination)
        )
    if link.source.is_dir() and link.source in link.destination.parents:
        raise ValueError("link would recursively contain its source")
    check_parent(link.destination, link.create)
    state = kind(link.destination)
    if state == "missing":
        return True
    if state != "link":
        raise ValueError(
            "refusing to replace file or directory: {}".format(link.destination)
        )
    if link.target_match == "direct":
        target = Path(os.readlink(link.destination))
        if not target.is_absolute():
            target = link.destination.parent / target
        matched = _direct_path(str(target)) == _direct_path(str(link.source))
    else:
        matched = link.destination.resolve() == link.source
    if matched:
        return False
    if not link.relink:
        raise ValueError(
            "different or broken link: {} (enable relink)".format(link.destination)
        )
    return True


class LinkProvider:
    name = "link"

    def validate(self, config: Any, context: Context) -> None:
        entries(config, context)

    def inspect(self, config: Any, context: Context) -> Inspection:
        links = entries(config, context)
        changes = []
        errors = []
        for item in links:
            try:
                changes.append(needed(item))
            except (ValueError, OSError) as exc:
                errors.append(str(exc))
        if errors:
            raise ValueError("; ".join(errors))
        return Inspection(
            InspectionState.CHANGE if any(changes) else InspectionState.SATISFIED, links
        )

    def plan(self, config: Any, observation: Inspection, context: Context) -> Plan:
        # Source aliases can retarget after another action; keep their inspection fresh.
        stable_sources = True
        for link, value in zip(observation.data, config.values()):
            relative = value if isinstance(value, str) else value["path"]
            root = (
                context.repo_root
                if link.source_scope == "repo"
                else context.module_root
            )
            if root / relative != link.source:
                stable_sources = False
        claims = []
        for link in observation.data:
            claims.append(PathClaim(link.destination))
            if link.create:
                claims.append(
                    PathClaim(link.destination.parent, ClaimKind.SHARED_DIRECTORY)
                )
        description = describe_links(
            (link.destination for link in observation.data), "Link"
        )
        for link in observation.data:
            if link.source_scope == "repo":
                description += "\nSource for {}: {}".format(
                    link.destination, link.source
                )
        return Plan(
            PlanStatus.SKIP
            if observation.state is InspectionState.SATISFIED
            else PlanStatus.CHANGE,
            description,
            payload=observation.data,
            claims=tuple(claims),
            reusable=stable_sources,
        )

    def apply(self, plan: Plan, context: Context) -> ApplyResult:
        needed_results = []
        for link in plan.payload:
            if (
                destination(str(link.destination), context.repo_root)
                != link.destination
            ):
                raise ValueError("destination parent changed since planning")
            root = (
                context.repo_root
                if link.source_scope == "repo"
                else context.module_root
            )
            link.source.resolve().relative_to(root.resolve())
            needed_results.append(needed(link))
        changed = []
        for link, need in zip(plan.payload, needed_results):
            if not need:
                continue
            if link.create:
                link.destination.parent.mkdir(parents=True, exist_ok=True)
            # Create first so missing Windows privileges cannot destroy an old link.
            with tempfile.TemporaryDirectory(dir=link.destination.parent) as temporary:
                staged = Path(temporary) / "link"
                try:
                    staged.symlink_to(
                        link.source, target_is_directory=link.source.is_dir()
                    )
                    if os.name == "nt" and kind(link.destination) == "link":
                        # Windows cannot replace an existing directory symlink.
                        backup = link.destination.parent / (
                            Path(temporary).name + ".previous"
                        )
                        link.destination.rename(backup)
                        try:
                            os.replace(staged, link.destination)
                        except OSError:
                            try:
                                backup.rename(link.destination)
                            except OSError as recovery:
                                raise ValueError(
                                    "could not restore previous link; preserved at {}".format(
                                        backup
                                    )
                                ) from recovery
                            raise
                        backup.unlink()
                    else:
                        os.replace(staged, link.destination)
                except OSError as exc:
                    if getattr(exc, "winerror", None) == 1314:
                        raise ValueError(
                            "Windows symlinks require Developer Mode or the Create "
                            "symbolic links privilege; enable Developer Mode or run "
                            "with an authorized elevated account"
                        ) from exc
                    raise
            record(context.repo_root, link.destination, context.module_name)
            changed.append(link.destination)
        return ApplyResult(
            bool(changed),
            describe_links(changed, "Linked") if changed else "Links already correct",
        )
