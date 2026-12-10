#!/usr/bin/env python3
"""Shared klt toolchain-pin check for every ``layout/`` runner (issue #16).

``layout/toolchain.json``'s own comment block asks for exactly this: "Keep ONE
shared implementation (conventionally ``layout/toolchain_pin.py``) that every
DRC/LVS/extraction runner imports, rather than re-deriving this check per
runner -- otherwise the runners can drift apart on what they check." The
pattern is taken from 2AMLogic/sg13g2-sat-rx's ``layout/toolchain_pin.py``
(not redesigned here); the PDK-asset half of that sibling's module is
deliberately absent, because gf180-toaster's runners hand PDK resolution to
``klt``'s own ``--pdk`` flag instead of resolving install paths themselves.

The required-commands check is upstream's since klayout-tools 0.10.0 (issue
#40; 2AMLogic/klayout-tools#7331, landed as PR #7402): ``klt version --require
<cmds> --format json`` reports the running build's identity, the verbs it
provides and the ones it lacks, and exits 3 when any required verb is
missing. This module used to scrape ``klt --help`` for that answer; what
remains is the one shared wrapper every runner imports -- it reads the pin
document, hands ``klt_required_commands`` to that verb, and renders a failure
in terms of *this project's* pin. Upstream's own diagnostic re-obtains the
running build, which is precisely the build that just failed the pin.

What it checks, and why each is a *loud* failure rather than a skipped check:

``load_pin()``
    ``layout/toolchain.json`` parses, and no field every runner depends on is
    still a bootstrap ``<!-- FILL: ... -->`` placeholder. An unfilled pin
    document means every runner's evidence would cite a pin nobody chose.

``load_pdk_version()``
    ``sim/toolchain.json`` parses and carries a non-empty ``pdk_version``
    -- the open_pdks revision both halves share, pinned once and restated
    nowhere. Layout runners assert DRC-report provenance against it
    (issue #20); a missing pin is a loud failure, never "nothing to
    compare".

``require_commands()``
    every entry of ``klt_required_commands`` (plus the caller's ``extra``)
    is provided by the running ``klt``, per ``klt version --require``. A
    missing command means the runner's evidence would be silently narrower
    than the pin promises. The returned report is the same ``klt version
    --format json`` document the runners then hold to
    ``klt_last_verified_commit`` and ``klayout_package_min`` -- one klt
    invocation covers the capability gate and the identity checks.

Standard library only, so a runner can import it before any third-party
package is known to be installed. Nothing here runs ``klt``'s *checks* -- it
only establishes that the pinned tool is the one in front of us.

Usage from a runner::

    from toolchain_pin import load_pin, require_commands

    pin = load_pin()
    report = require_commands(pin, klt="/path/to/klt")
    # report["git_commit"], report["klayout_version"], ...: the identity
    # document, already gated on the pin's commands

Usage as a CLI (the ``--check`` convention every runner also exposes)::

    python3 layout/toolchain_pin.py --check --klt /path/to/klt [--extra lvs,extract]
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

# Direct layout script invocations also need the sibling simulation package.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sim"))

#: Repository-relative location of the pin document this module reads.
TOOLCHAIN_JSON = "layout/toolchain.json"

#: Repository-relative location of the analog half's toolchain pin, whose
#: ``pdk_version`` (the open_pdks revision) layout runners assert their
#: DRC-report provenance against (issue #20).
SIM_TOOLCHAIN_JSON = "sim/toolchain.json"

#: Marker the bootstrap starter used for unfilled fields (see that file's
#: comment block). A pin document still carrying one is not a pin yet.
FILL_MARKER = "<!-- FILL"

#: ``klt version --require`` exit code for "a required verb is missing"
#: (klayout-tools docs/cli/version.md): the report is still on stdout.
EXIT_MISSING_COMMANDS = 3

#: argparse's usage error. From ``klt version`` it means the install predates
#: ``--require`` ("unrecognized arguments") -- the flag arrived with
#: :data:`REQUIRE_MIN_RELEASE` -- or that it named nothing, which
#: :func:`require_commands` refuses before running klt at all.
EXIT_USAGE_ERROR = 2

#: First klayout-tools release whose ``klt version`` accepts ``--require``.
REQUIRE_MIN_RELEASE = "0.10.0"


class ToolchainError(Exception):
    """A pinned tool or command is missing or the pin document is unfilled.

    Runners turn this into a clean stderr message plus a non-zero exit, never
    a traceback and never a silently-skipped check.
    """


def repo_root(start: str | None = None) -> str:
    """The repository root, found by walking up from ``start`` to the nearest
    directory holding ``layout/toolchain.json``.

    Deliberately not ``git rev-parse``: a runner must work in an exported
    source tree with no ``.git``, and the pin document is the thing we
    actually need.
    """
    here = os.path.abspath(start or os.path.dirname(os.path.abspath(__file__)))
    while True:
        if os.path.isfile(os.path.join(here, TOOLCHAIN_JSON)):
            return here
        parent = os.path.dirname(here)
        if parent == here:
            raise ToolchainError(
                f"could not find {TOOLCHAIN_JSON} in any ancestor of "
                f"{os.path.abspath(start or __file__)}"
            )
        here = parent


def load_pin(root: str | None = None) -> dict:
    """Parse ``layout/toolchain.json`` and return it.

    Raises :class:`ToolchainError` when the file is unreadable, is not valid
    JSON, still carries a bootstrap ``FILL`` placeholder in any non-comment
    field, or lacks a field every runner depends on -- rather than letting a
    ``KeyError`` surface later from inside a runner.
    """
    root = root or repo_root()
    path = os.path.join(root, TOOLCHAIN_JSON)
    try:
        with open(path, encoding="utf-8") as handle:
            pin = json.load(handle)
    except OSError as exc:
        raise ToolchainError(f"cannot read {TOOLCHAIN_JSON}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ToolchainError(f"{TOOLCHAIN_JSON} is not valid JSON: {exc}") from exc

    for field in ("klt_install", "klt_required_commands", "klt_last_verified_commit"):
        if field not in pin:
            raise ToolchainError(f"{TOOLCHAIN_JSON} is missing {field!r}")
        if isinstance(pin[field], str) and FILL_MARKER in pin[field]:
            raise ToolchainError(
                f"{TOOLCHAIN_JSON}: {field!r} is still the bootstrap "
                "placeholder -- fill the pin in before running any layout/"
                " runner (see that file's comment block)"
            )
    if not isinstance(pin["klt_required_commands"], list):
        raise ToolchainError(
            f"{TOOLCHAIN_JSON}: klt_required_commands must be a JSON array"
        )
    return pin


def load_pdk_version(root: str | None = None) -> str:
    """Return ``sim/toolchain.json``'s ``pdk_version`` -- the pinned
    open_pdks revision layout evidence is asserted against (issue #20).

    The analog and layout halves share one PDK install, so the revision is
    pinned once in sim/toolchain.json; restating it in
    layout/toolchain.json would add a drift surface. The shared simulation
    loader validates the whole document. Layout raises :class:`ToolchainError`
    if loading fails or the required ``pdk_version`` is absent.
    """
    # The standalone klt preflight only needs layout/toolchain.json.
    try:
        from harness.toolchain import PinsError, load_pins
    except ImportError as exc:
        raise ToolchainError(
            f"cannot load sim/harness to read {SIM_TOOLCHAIN_JSON}: {exc}"
        ) from exc

    path = Path(root or repo_root()) / SIM_TOOLCHAIN_JSON
    try:
        sim_pin = load_pins(path.parent)
    except (PinsError, OSError) as exc:
        raise ToolchainError(str(exc)) from exc
    version = sim_pin.get("pdk_version")
    if version is None:
        raise ToolchainError(
            f"{SIM_TOOLCHAIN_JSON}: pdk_version is missing or empty -- pin "
            "the open_pdks revision there; layout DRC provenance is "
            "asserted against it (issue #20)"
        )
    return version


def _pin_fix(pin: dict) -> str:
    """The project's pin and how to install it -- never the running build's.

    Upstream's ``klt: this build can be reinstalled with:`` line re-obtains
    whatever build answered, which may be a dev build or a stale release;
    the fix for a pin failure is the pin.
    """
    return (
        "  {relpath} pins klt_install = {install!r}.\n"
        "  Install that pin into a throwaway environment (never the host "
        "tool):\n"
        "    uv venv /tmp/klt-pin && uv pip install --python "
        "/tmp/klt-pin/bin/python {install!r}\n"
        "  then re-run with --klt /tmp/klt-pin/bin/klt."
    ).format(relpath=TOOLCHAIN_JSON, install=pin["klt_install"])


def _stderr(proc: subprocess.CompletedProcess) -> str:
    return (proc.stderr or "").strip()[:400]


def _gate_of(report: object) -> tuple[list[str], list[str]] | None:
    """The report's ``required_commands`` as ``(required, missing)``, or
    ``None`` when the report does not carry both as lists."""
    if not isinstance(report, dict):
        return None
    gate = report.get("required_commands")
    if not isinstance(gate, dict):
        return None
    required, missing = gate.get("required"), gate.get("missing")
    if not isinstance(required, list) or not isinstance(missing, list):
        return None
    return [str(name) for name in required], [str(name) for name in missing]


def require_commands(
    pin: dict, extra: tuple[str, ...] = (), *, klt: str = "klt"
) -> dict:
    """Assert the install at ``klt`` has every pinned command, plus ``extra``.

    The check is upstream's: one ``klt version --require <cmds> --format
    json`` call (klayout-tools >= 0.10.0), which exits 3 naming what the
    install lacks. ``extra`` is for a runner that needs a verb the pin does
    not list yet -- it is reported in the error message exactly like a
    pinned one, so the fix (add it to ``klt_required_commands``) is visible
    from the failure.

    Returns the ``klt version`` JSON report (``git_commit``, ``version``,
    ``klayout_version``, ``required_commands`` ...), so a runner reuses the
    same call for its identity and floor checks instead of running ``klt
    version`` a second time.

    Raises :class:`ToolchainError` -- naming the missing commands and the
    project's pinned install -- when any is missing, when ``klt`` cannot be
    run, or when the exit code and the report disagree: an answer that
    cannot be read as "every command present" never passes.
    """
    want = sorted(set(pin["klt_required_commands"]) | set(extra))
    if not want:
        raise ToolchainError(
            f"{TOOLCHAIN_JSON}: klt_required_commands is empty -- there is "
            "nothing to require, and a gate that checks nothing must not "
            "pass silently"
        )
    try:
        proc = subprocess.run(
            [klt, "version", "--require", ",".join(want), "--format", "json"],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
    except OSError as exc:
        raise ToolchainError(f"cannot run {klt!r}: {exc}") from exc
    except subprocess.TimeoutExpired as exc:
        raise ToolchainError(f"{klt} version --require timed out after 120s") from exc

    code = proc.returncode
    if code == EXIT_USAGE_ERROR:
        raise ToolchainError(
            f"{klt} version --require exited {EXIT_USAGE_ERROR} (usage error): "
            f"{_stderr(proc)}\n"
            f"  `klt version --require` needs klayout-tools>={REQUIRE_MIN_RELEASE}; "
            "an older install rejects the flag.\n"
            f"{_pin_fix(pin)}"
        )
    if code not in (0, EXIT_MISSING_COMMANDS):
        raise ToolchainError(
            f"{klt} version --require exited {code}: {_stderr(proc)}\n"
            f"{_pin_fix(pin)}"
        )
    try:
        report: object = json.loads(proc.stdout)
    except json.JSONDecodeError:
        report = None

    if code == EXIT_MISSING_COMMANDS:
        gate = _gate_of(report)
        if gate is None:
            raise ToolchainError(
                f"the klt install at {klt!r} is missing required command(s) -- "
                f"`klt version --require` exited {EXIT_MISSING_COMMANDS} but "
                "printed no report naming them (required: "
                f"{', '.join(want)}).\n{_pin_fix(pin)}"
            )
        raise ToolchainError(
            "the klt install at {klt!r} is missing required command(s): "
            "{missing}.\n{fix}".format(
                klt=klt, missing=", ".join(gate[1]), fix=_pin_fix(pin)
            )
        )
    gate = _gate_of(report)
    if gate is None:
        raise ToolchainError(
            f"{klt} version --require exited 0 but its report does not carry "
            "required_commands.required and .missing; refusing to report the "
            f"pin as satisfied on an unverified report (stdout: {proc.stdout[:200]!r})"
            f"\n{_pin_fix(pin)}"
        )
    if gate[1]:
        raise ToolchainError(
            f"{klt} version --require exited 0 but its report lists missing "
            f"command(s): {', '.join(gate[1])}; refusing to report the pin as "
            f"satisfied\n{_pin_fix(pin)}"
        )
    unconfirmed = [name for name in want if name not in gate[0]]
    if unconfirmed:
        raise ToolchainError(
            f"{klt} version --require exited 0 but its report's required "
            f"list ({', '.join(gate[0]) or 'empty'}) does not account for "
            f"requested command(s): {', '.join(unconfirmed)}; refusing to "
            f"report the pin as satisfied\n{_pin_fix(pin)}"
        )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="check this repo's klt toolchain pin against an install"
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="run every check and report; exit 1 on the first failure",
    )
    parser.add_argument(
        "--klt", default="klt", help="klt executable to check (default: klt)"
    )
    parser.add_argument(
        "--extra",
        default="",
        help="comma-separated extra commands to require beyond the pin",
    )
    args = parser.parse_args(argv)

    try:
        pin = load_pin()
        extra = tuple(name for name in args.extra.split(",") if name)
        report = require_commands(pin, extra, klt=args.klt)
    except ToolchainError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"klt_install:             {pin['klt_install']}")
    print(f"klt_last_verified_commit: {pin['klt_last_verified_commit']}")
    print(
        "commands ok:             "
        + ", ".join(report["required_commands"]["required"])
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
