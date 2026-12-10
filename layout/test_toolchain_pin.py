#!/usr/bin/env python3
"""Stdlib unittest coverage for layout/toolchain_pin.py (issue #16, #40) and
the PDK-pin assertions of layout/run_smoke.py (issue #20).

Runs from anywhere (the module under test is found via its own directory):
    python3 layout/test_toolchain_pin.py
    make test-unit

No klt install needed: the klt executable is faked as a small Python script
emulating ``klt version --require ... --format json`` (klayout-tools >=
0.10.0). The real ``layout/toolchain.json`` and ``sim/toolchain.json`` are
read for the pin values, so these tests also guard both documents' filled
state.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

LAYOUT_DIR = Path(__file__).resolve().parent
ROOT = LAYOUT_DIR.parent

sys.path.insert(0, str(LAYOUT_DIR))

import run_smoke as smoke  # noqa: E402
import toolchain_pin as mod  # noqa: E402

#: Emulates the upstream contract (klayout-tools docs/cli/version.md): the
#: report always goes to stdout; exit 3 plus a stderr line naming the missing
#: verbs when any is lacking; exit 2 when the flag is unknown (an install that
#: predates ``--require``) or names nothing. Every invocation is appended as
#: one JSON argv line to ``cfg["log"]`` so a test can count klt calls. Modes
#: other than "ok" reproduce contract violations the preflight must refuse to
#: read as "pin satisfied".
_FAKE_KLT_TEMPLATE = '''\
#!{python}
import json
import sys

cfg = {config!r}
argv = sys.argv[1:]
with open(cfg["log"], "a", encoding="utf-8") as handle:
    handle.write(json.dumps(argv) + "\\n")
if argv[0] != "version":
    sys.stderr.write("fake klt: only `klt version` is emulated, got %r\\n" % argv)
    sys.exit(1)
if cfg["mode"] == "usage-error":
    sys.stderr.write(
        "usage: klt [-h] [--version] <command> ...\\n"
        "klt: error: unrecognized arguments: --require "
        + argv[argv.index("--require") + 1] + "\\n"
    )
    sys.exit(2)
required = []
fmt = "text"
rest = argv[1:]
while rest:
    flag = rest.pop(0)
    if flag == "--require":
        required.append(rest.pop(0))
    elif flag == "--format":
        fmt = rest.pop(0)
names = []
for value in required:
    names += [token.strip() for token in value.split(",") if token.strip()]
if not names:
    sys.stderr.write("klt: --require names no command\\n")
    sys.exit(2)
missing = [name for name in names if name not in cfg["provided"]]
report = {{
    "schema_version": 1,
    "version": cfg["version"],
    "git_commit": cfg["commit"],
    "reinstall_spec": cfg["reinstall_spec"],
    "klayout_version": "0.30.14",
    "klayout_version_expected": "0.30.13",
    "commands": [
        {{"name": name, "summary": "stub"}} for name in sorted(cfg["provided"])
    ],
    "required_commands": {{"required": names, "missing": missing}},
}}
if cfg["mode"] == "partial-required":
    report["required_commands"] = {{
        "required": [name for name in names if name in cfg["provided"]],
        "missing": [],
    }}
    missing = []
if cfg["mode"] == "no-required-commands":
    del report["required_commands"]
if cfg["mode"] == "no-required-list":
    del report["required_commands"]["required"]
if cfg["mode"] == "garbage":
    sys.stdout.write("klt: not json today")
else:
    sys.stdout.write(json.dumps(report) if fmt == "json" else "klt " + cfg["version"] + "\\n")
if missing and cfg["mode"] != "exit0-with-missing":
    sys.stderr.write("klt: missing required command(s): " + ", ".join(missing) + "\\n")
    if cfg["reinstall_spec"] is not None:
        sys.stderr.write(
            'klt: this build can be reinstalled with: uvx --from "'
            + cfg["reinstall_spec"]
            + '" klt ...\\n'
        )
    sys.exit(3)
sys.exit(0)
'''

#: A dev build, deliberately NOT the project pin: upstream's own diagnostic
#: points at this reinstall spec, and the preflight's must not -- the running
#: build is exactly what failed the pin.
FAKE_VERSION = "0.10.1.dev959+g97fc6b7a6464"
FAKE_COMMIT = "97fc6b7a6464c7949683498e5d1279296679a3e9"
FAKE_REINSTALL_SPEC = (
    "klayout-tools @ git+https://github.com/2AMLogic/klayout-tools@"
    "97fc6b7a6464c7949683498e5d1279296679a3e9"
)
ALL_COMMANDS = ("drc", "gen", "version")

_PIN = {
    "klt_install": "klayout-tools==0.10.0",
    "klt_required_commands": list(ALL_COMMANDS),
    "klt_last_verified_commit": FAKE_COMMIT,
}


def _write_fake_klt(
    directory: str,
    provided: tuple[str, ...] = ALL_COMMANDS,
    *,
    mode: str = "ok",
    version: str = FAKE_VERSION,
    commit: str = FAKE_COMMIT,
    reinstall_spec: str | None = FAKE_REINSTALL_SPEC,
) -> str:
    """Create an executable faking ``klt version --require``; return its path."""
    path = os.path.join(directory, "klt")
    config = {
        "log": path + ".log",
        "mode": mode,
        "provided": list(provided),
        "version": version,
        "commit": commit,
        "reinstall_spec": reinstall_spec,
    }
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(_FAKE_KLT_TEMPLATE.format(python=sys.executable, config=config))
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR | stat.S_IXGRP)
    return path


def _calls(fake: str) -> list[list[str]]:
    """Every argv the fake klt at ``fake`` was invoked with, in order."""
    if not os.path.exists(fake + ".log"):
        return []
    with open(fake + ".log", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def _pin(path: Path) -> dict:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


class ToolchainPinTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.fake_dir = self._tmp.name
        self._saved_cwd = os.getcwd()
        self.addCleanup(os.chdir, self._saved_cwd)

    # -- the real pin document -----------------------------------------

    def test_real_pin_is_filled(self) -> None:
        """layout/toolchain.json parses and carries no FILL placeholder."""
        pin = mod.load_pin()
        self.assertIsInstance(pin["klt_required_commands"], list)
        self.assertTrue(pin["klt_required_commands"])
        for field in (
            "klt_install",
            "klt_last_verified_commit",
            "klayout_package_min",
        ):
            value = pin[field]
            self.assertIsInstance(value, str, field)
            self.assertTrue(value.strip(), field)
            self.assertNotIn(mod.FILL_MARKER, value, field)

    def test_repo_root_finds_the_pin_document(self) -> None:
        # Default start (this module's own directory) resolves to the repo
        # holding layout/toolchain.json -- what every runner relies on.
        root = mod.repo_root()
        self.assertTrue(os.path.isfile(os.path.join(root, mod.TOOLCHAIN_JSON)))

    def test_repo_root_outside_a_repo_raises(self) -> None:
        with self.assertRaises(mod.ToolchainError):
            mod.repo_root(self.fake_dir)

    # -- require_commands -----------------------------------------------

    def test_missing_command_raises_naming_command_and_install_line(self) -> None:
        """The loud failure: missing verb + the project's pinned install.

        The acceptance criterion for issue #16, kept through the move to the
        upstream check (issue #40): a missing required command must fail
        naming the command and the install line that fixes it. Upstream's
        stderr line re-obtains the *running* build; that must not leak into
        the diagnostic, which names the pin instead.
        """
        fake = _write_fake_klt(self.fake_dir, ("drc", "version"))
        pin = {**_PIN, "klt_required_commands": ["drc", "gen"]}
        with self.assertRaises(mod.ToolchainError) as ctx:
            mod.require_commands(pin, klt=fake)
        message = str(ctx.exception)
        self.assertIn("missing required command(s): gen", message)
        self.assertIn("klt_install = 'klayout-tools==0.10.0'", message)
        self.assertIn(mod.TOOLCHAIN_JSON, message)  # where the pin lives
        self.assertNotIn(FAKE_REINSTALL_SPEC, message)  # not the running build

    def test_all_commands_present_returns_the_report(self) -> None:
        """On success the ``klt version`` report comes back for reuse.

        It is the same identity document a runner holds to
        ``klt_last_verified_commit`` and ``klayout_package_min`` -- one klt
        call covers the capability gate and the identity checks.
        """
        fake = _write_fake_klt(self.fake_dir, ALL_COMMANDS)
        report = mod.require_commands(_PIN, klt=fake)
        self.assertEqual(
            report["required_commands"],
            {"required": ["drc", "gen", "version"], "missing": []},
        )
        self.assertEqual(report["git_commit"], _PIN["klt_last_verified_commit"])
        self.assertEqual(report["version"], FAKE_VERSION)
        self.assertEqual(report["klayout_version"], "0.30.14")

    def test_pin_list_is_handed_to_require_in_one_call(self) -> None:
        """Exactly one klt invocation: ``version --require <pin> --format json``."""
        fake = _write_fake_klt(self.fake_dir, ALL_COMMANDS)
        mod.require_commands(_PIN, klt=fake)
        self.assertEqual(
            _calls(fake),
            [["version", "--require", "drc,gen,version", "--format", "json"]],
        )

    def test_extra_command_reported_like_a_pinned_one(self) -> None:
        fake = _write_fake_klt(self.fake_dir, ("drc",))
        pin = {**_PIN, "klt_required_commands": ["drc"]}
        with self.assertRaises(mod.ToolchainError) as ctx:
            mod.require_commands(pin, ("extract",), klt=fake)
        message = str(ctx.exception)
        self.assertIn("missing required command(s): extract", message)
        self.assertIn("klt_install = 'klayout-tools==0.10.0'", message)
        self.assertEqual(_calls(fake)[0][2], "drc,extract")

    def test_empty_requirement_refuses_rather_than_passes(self) -> None:
        """A pin naming no command is not a satisfied gate.

        Upstream rejects ``--require`` that names nothing (exit 2); the
        preflight refuses in terms of the pin document instead of passing
        on an empty list, which the old membership test satisfied vacuously.
        """
        fake = _write_fake_klt(self.fake_dir, ALL_COMMANDS)
        pin = {**_PIN, "klt_required_commands": []}
        with self.assertRaises(mod.ToolchainError) as ctx:
            mod.require_commands(pin, klt=fake)
        self.assertIn("klt_required_commands", str(ctx.exception))
        self.assertEqual(_calls(fake), [])  # klt is never run on an empty gate

    def test_exit_3_without_a_report_still_names_the_pin(self) -> None:
        """Exit 3 is the signal; an unreadable report must not soften it."""
        fake = _write_fake_klt(self.fake_dir, ("drc", "version"), mode="garbage")
        pin = {**_PIN, "klt_required_commands": ["drc", "gen"]}
        with self.assertRaises(mod.ToolchainError) as ctx:
            mod.require_commands(pin, klt=fake)
        message = str(ctx.exception)
        self.assertIn("exited 3", message)
        self.assertIn("drc, gen", message)  # what was required, not a guess
        self.assertIn("klt_install = 'klayout-tools==0.10.0'", message)

    def test_exit_0_with_missing_listed_refuses_rather_than_passes(self) -> None:
        """Exit code and report disagree: fail loudly, never 'pin satisfied'."""
        fake = _write_fake_klt(
            self.fake_dir, ("drc", "version"), mode="exit0-with-missing"
        )
        pin = {**_PIN, "klt_required_commands": ["drc", "gen"]}
        with self.assertRaises(mod.ToolchainError) as ctx:
            mod.require_commands(pin, klt=fake)
        message = str(ctx.exception)
        self.assertIn("refusing to report the pin as satisfied", message)
        self.assertIn("gen", message)
        self.assertIn("klt_install = 'klayout-tools==0.10.0'", message)

    def test_exit_0_partial_required_list_refuses_rather_than_passes(self) -> None:
        """``missing: []`` with a ``required`` list that omits a requested
        name (or a comma-bearing pin entry) must not pass."""
        fake = _write_fake_klt(
            self.fake_dir, ALL_COMMANDS, mode="partial-required"
        )
        with self.assertRaises(mod.ToolchainError) as ctx:
            mod.require_commands(_PIN, ("nosuchverb",), klt=fake)
        self.assertIn("nosuchverb", str(ctx.exception))
        pin = {**_PIN, "klt_required_commands": ["drc", "gen,version"]}
        with self.assertRaises(mod.ToolchainError) as ctx:
            mod.require_commands(pin, klt=fake)
        message = str(ctx.exception)
        self.assertIn("gen,version", message)
        self.assertIn("klt_install = 'klayout-tools==0.10.0'", message)

    def test_exit_0_without_required_commands_refuses_rather_than_passes(self) -> None:
        fake = _write_fake_klt(
            self.fake_dir, ALL_COMMANDS, mode="no-required-commands"
        )
        with self.assertRaises(mod.ToolchainError) as ctx:
            mod.require_commands(_PIN, klt=fake)
        self.assertIn("refusing to report the pin as satisfied", str(ctx.exception))

    def test_exit_0_without_the_required_list_refuses_rather_than_passes(self) -> None:
        """``missing: []`` alone is not a report a runner may list commands
        from: the smoke prints ``required``, so the gate must vouch for it."""
        fake = _write_fake_klt(self.fake_dir, ALL_COMMANDS, mode="no-required-list")
        with self.assertRaises(mod.ToolchainError) as ctx:
            mod.require_commands(_PIN, klt=fake)
        self.assertIn("refusing to report the pin as satisfied", str(ctx.exception))

    def test_install_predating_require_fails_loudly(self) -> None:
        """``--require`` is 0.10.0+; an older install rejects the flag (exit 2)."""
        fake = _write_fake_klt(self.fake_dir, ALL_COMMANDS, mode="usage-error")
        with self.assertRaises(mod.ToolchainError) as ctx:
            mod.require_commands(_PIN, klt=fake)
        message = str(ctx.exception)
        self.assertIn("exited 2", message)
        self.assertIn("unrecognized arguments", message)
        self.assertIn("klayout-tools>=0.10.0", message)  # where the flag arrived
        self.assertIn("klt_install = 'klayout-tools==0.10.0'", message)

    def test_unrunnable_klt_raises(self) -> None:
        with self.assertRaises(mod.ToolchainError):
            mod.require_commands(_PIN, klt=os.path.join(self.fake_dir, "absent"))

    # -- load_pin guards -------------------------------------------------

    def test_fill_placeholder_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pin_path = os.path.join(tmp, "layout", "toolchain.json")
            os.makedirs(os.path.dirname(pin_path))
            with open(pin_path, "w", encoding="utf-8") as handle:
                json.dump(
                    {
                        "klt_install": "<!-- FILL: choose a pin -->",
                        "klt_required_commands": ["drc"],
                        "klt_last_verified_commit": "0" * 40,
                    },
                    handle,
                )
            with self.assertRaises(mod.ToolchainError) as ctx:
                mod.load_pin(tmp)
            self.assertIn("klt_install", str(ctx.exception))
            self.assertIn("placeholder", str(ctx.exception))

    # -- CLI -----------------------------------------------------------

    def test_cli_check_missing_command_exits_1(self) -> None:
        """`python3 layout/toolchain_pin.py --check --klt <fake>` exit path."""
        fake = _write_fake_klt(self.fake_dir, ("drc",))
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            code = mod.main(["--check", "--klt", fake])
        self.assertEqual(code, 1)
        message = stderr.getvalue()
        self.assertIn("error:", message)
        # names a required command the fake lacks (the real pin includes
        # more than drc) and the real install line from the real pin file
        self.assertIn("missing required command", message)
        self.assertIn("klt_install = " + repr(mod.load_pin()["klt_install"]), message)

    def test_cli_check_passing_install_exits_0(self) -> None:
        pin = mod.load_pin()
        fake = _write_fake_klt(self.fake_dir, tuple(pin["klt_required_commands"]))
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = mod.main(["--check", "--klt", fake])
        self.assertEqual(code, 0)
        self.assertIn("commands ok:", stdout.getvalue())
        self.assertIn(pin["klt_install"], stdout.getvalue())
        self.assertEqual(
            _calls(fake),
            [
                [
                    "version",
                    "--require",
                    ",".join(sorted(set(pin["klt_required_commands"]))),
                    "--format",
                    "json",
                ]
            ],
        )

    def test_cli_check_extra_is_required_beyond_the_pin(self) -> None:
        """``--extra`` rides the same upstream check as the pin's own list."""
        pin = mod.load_pin()
        fake = _write_fake_klt(self.fake_dir, tuple(pin["klt_required_commands"]))
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            code = mod.main(["--check", "--klt", fake, "--extra", "extract,lvs"])
        self.assertEqual(code, 1)
        self.assertIn("missing required command(s): extract, lvs", stderr.getvalue())
        self.assertEqual(_calls(fake)[0][2], "drc,extract,gen,lvs,version")


class SmokePreflightEntryTest(unittest.TestCase):
    """issue #40: the smoke's preflight through its real entry point.

    The scratch checkout includes the layout runners, simulation harness,
    and both committed pin files. Run ``layout/run_smoke.py`` against fake
    klt and check its exit code, stderr, evidence directory, and klt calls.
    """

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = os.path.join(self._tmp.name, "checkout")
        layout = os.path.join(self.root, "layout")
        os.makedirs(os.path.join(self.root, "sim"))
        os.makedirs(layout)
        for name in ("run_smoke.py", "toolchain_pin.py", "toolchain.json"):
            shutil.copy2(LAYOUT_DIR / name, os.path.join(layout, name))
        self.sim_pin = Path(self.root) / "sim" / "toolchain.json"
        shutil.copy2(ROOT / "sim" / "toolchain.json", self.sim_pin)
        shutil.copytree(ROOT / "sim" / "harness", self.sim_pin.parent / "harness")
        self.pin = _pin(LAYOUT_DIR / "toolchain.json")
        self.records = os.path.join(layout, "records")
        #: the argv that satisfies the real pin: its commands, sorted, in
        #: one `--require` value
        self.require_argv = [
            "version",
            "--require",
            ",".join(sorted(set(self.pin["klt_required_commands"]))),
            "--format",
            "json",
        ]

    def _pinned_fake(self, provided: tuple[str, ...]) -> str:
        """A fake reporting exactly the real pin's identity (so only the
        command gate can fail it)."""
        return _write_fake_klt(
            self._tmp.name,
            provided,
            version=self.pin["klt_install"].split("==")[1],
            commit=self.pin["klt_last_verified_commit"],
            reinstall_spec=self.pin["klt_install"],
        )

    def _smoke(self, fake: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                os.path.join(self.root, "layout", "run_smoke.py"),
                "--klt",
                fake,
            ],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )

    def test_missing_verb_names_the_project_pin_and_writes_no_bundle(self) -> None:
        fake = self._pinned_fake(("drc", "version"))
        proc = self._smoke(fake)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("missing required command(s): gen", proc.stderr)
        self.assertIn(
            f"layout/toolchain.json pins klt_install = {self.pin['klt_install']!r}",
            proc.stderr,
        )
        self.assertFalse(
            os.path.exists(self.records), "a failed preflight created evidence"
        )
        self.assertEqual(_calls(fake), [self.require_argv])

    def test_duplicate_pdk_version_stops_before_generation(self) -> None:
        version = json.dumps(_pin(self.sim_pin)["pdk_version"])
        self.sim_pin.write_text(
            f'{{"pdk_version": {version}, "pdk_version": {version}}}',
            encoding="utf-8",
        )
        fake = self._pinned_fake(tuple(self.pin["klt_required_commands"]))
        proc = self._smoke(fake)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("toolchain pin check failed", proc.stderr)
        self.assertIn("sim/toolchain.json", proc.stderr)
        self.assertIn("duplicate JSON object key 'pdk_version'", proc.stderr)
        self.assertEqual(_calls(fake), [self.require_argv])
        self.assertFalse(os.path.exists(self.records))

    def test_passing_preflight_makes_one_klt_call_before_generation(self) -> None:
        """Capabilities and identity come from one `klt version --require`.

        The fake emulates only ``klt version``, so the smoke stops at the
        first generation call -- which is exactly where this test looks:
        before it there is one klt call, and no ``--help`` scrape.
        """
        fake = self._pinned_fake(tuple(self.pin["klt_required_commands"]))
        proc = self._smoke(fake)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("klt gen (placeholder) failed", proc.stderr)
        calls = _calls(fake)
        self.assertEqual(calls[0], self.require_argv)
        self.assertEqual(calls[1][0], "gen")
        self.assertEqual(len(calls), 2)
        self.assertNotIn("--help", [arg for call in calls for arg in call])


class LoadPdkVersionTest(unittest.TestCase):
    """issue #20: the open_pdks pin is read from sim/toolchain.json, once."""

    @staticmethod
    def _write_sim_pin(tmp: str, doc: object) -> None:
        os.makedirs(os.path.join(tmp, "sim"), exist_ok=True)
        with open(
            os.path.join(tmp, "sim", "toolchain.json"), "w", encoding="utf-8"
        ) as handle:
            if isinstance(doc, str):
                handle.write(doc)
            else:
                json.dump(doc, handle)

    def test_real_pin_is_an_open_pdks_revision(self) -> None:
        """The real sim/toolchain.json carries a full open_pdks revision."""
        self.assertRegex(mod.load_pdk_version(), r"^open_pdks [0-9a-f]{40}$")

    def test_missing_pdk_version_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self._write_sim_pin(tmp, {"ngspice_min_major": 42})
            with self.assertRaises(mod.ToolchainError) as ctx:
                mod.load_pdk_version(tmp)
            self.assertIn("pdk_version", str(ctx.exception))

    def test_empty_pdk_version_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self._write_sim_pin(tmp, {"pdk_version": ""})
            with self.assertRaises(mod.ToolchainError):
                mod.load_pdk_version(tmp)

    def test_invalid_json_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self._write_sim_pin(tmp, "{not json")
            with self.assertRaises(mod.ToolchainError):
                mod.load_pdk_version(tmp)

    def test_invalid_ngspice_floor_raises_with_valid_pdk_version(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self._write_sim_pin(
                tmp, {"pdk_version": "revision", "ngspice_min_major": 0}
            )
            with self.assertRaisesRegex(mod.ToolchainError, "ngspice_min_major"):
                mod.load_pdk_version(tmp)

    def test_absent_file_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(mod.ToolchainError):
                mod.load_pdk_version(tmp)


class PdkProvenanceCheckTest(unittest.TestCase):
    """issue #20: the DRC report's PDK revision is enforced, not recorded."""

    PIN = "open_pdks " + "1" * 40

    @staticmethod
    def _provenance(version: object) -> dict:
        return {"pdk": {"name": "gf180mcuD", "version": version}}

    def test_matching_revision_passes(self) -> None:
        smoke._check_pdk_version(self._provenance(self.PIN), self.PIN)

    def test_absent_pdk_block_fails(self) -> None:
        with self.assertRaises(smoke.SmokeError) as ctx:
            smoke._check_pdk_version({}, self.PIN)
        self.assertIn("provenance.pdk.version", str(ctx.exception))

    def test_missing_version_fails_not_silently(self) -> None:
        with self.assertRaises(smoke.SmokeError):
            smoke._check_pdk_version({"pdk": {"name": "gf180mcuD"}}, self.PIN)

    def test_empty_version_fails(self) -> None:
        with self.assertRaises(smoke.SmokeError):
            smoke._check_pdk_version(self._provenance(""), self.PIN)

    def test_mismatch_names_both_values(self) -> None:
        other = "open_pdks " + "2" * 40
        with self.assertRaises(smoke.SmokeError) as ctx:
            smoke._check_pdk_version(self._provenance(other), self.PIN)
        message = str(ctx.exception)
        self.assertIn(other, message)  # the revision the report claims
        self.assertIn(self.PIN, message)  # the pin it must match


class PdkEnvironmentLineTest(unittest.TestCase):
    """issue #20: ambiguous_sources disclosed in the record's Environment."""

    PROV = {
        "name": "gf180mcuD",
        "version": "open_pdks " + "f" * 40,
        "source": "search root: ~/.ciel",
    }

    def test_no_ambiguity_line_is_unchanged(self) -> None:
        """Empty or absent ambiguous_sources -> exactly the pre-#20 line."""
        expected = (
            f"- PDK: gf180mcuD (open_pdks {'f' * 40}, "
            "via search root: ~/.ciel)"
        )
        self.assertEqual(smoke._pdk_environment_line(dict(self.PROV)), expected)
        self.assertEqual(
            smoke._pdk_environment_line({**self.PROV, "ambiguous_sources": []}),
            expected,
        )

    def test_ambiguous_sources_listed_next_to_source(self) -> None:
        line = smoke._pdk_environment_line(
            {**self.PROV, "ambiguous_sources": ["search root: ~/.volare"]}
        )
        self.assertIn("ambiguous_sources: search root: ~/.volare", line)
        # the chosen source still leads, inside the same parenthetical
        self.assertLess(line.index("~/.ciel"), line.index("ambiguous_sources"))
        self.assertTrue(line.endswith(")"))

    def test_multiple_sources_all_listed(self) -> None:
        line = smoke._pdk_environment_line(
            {
                **self.PROV,
                "ambiguous_sources": ["search root: ~/.volare", "path: /opt/pdk"],
            }
        )
        self.assertIn("search root: ~/.volare", line)
        self.assertIn("path: /opt/pdk", line)


if __name__ == "__main__":
    unittest.main()
