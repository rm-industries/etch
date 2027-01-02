"""Command bindings loaded together before executing non-format CLI commands."""

from etchlib.config_validate import validate_repository
from etchlib.core import core_registry
from etchlib.diagnostics.doctor import diagnose
from etchlib.diagnostics.facts import gather, render_facts
from etchlib.diagnostics.render import render_doctor
from etchlib.diagnostics.submodules import submodule_errors
from etchlib.execution.render import render_apply
from etchlib.execution.runner import apply_repository
from etchlib.facts.repository import repository_facts
from etchlib.importing.copy import import_module
from etchlib.planning.build import plan_repository
from etchlib.planning.render import render_plan
from etchlib.repository_update import update as update_repository
from etchlib.submodules import update as update_submodules

__all__ = [
    "apply_repository",
    "core_registry",
    "diagnose",
    "gather",
    "import_module",
    "plan_repository",
    "render_apply",
    "render_doctor",
    "render_facts",
    "render_plan",
    "repository_facts",
    "submodule_errors",
    "update_repository",
    "update_submodules",
    "validate_repository",
]
