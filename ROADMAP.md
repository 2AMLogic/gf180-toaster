# Roadmap

gf180-toaster is an open-source canary block: the whole control side of a
pop-up toaster in one mixed-signal chip on the gf180mcu open PDK, designed and
verified by AI agents through the open-source flow and
[klayout-tools](https://github.com/2AMLogic/klayout-tools)
([README](README.md), [CLAUDE.md](CLAUDE.md)). The deliverable is a basic
browning timer (timing core, temperature input, hold-down driver, cancel and
fault behaviour) that meets a ratified target specification under `spec/`,
with every claim traced to an append-only recorded result. The measure of
progress is the README's `Design stage` ladder (`spec` → `schematic-sim` →
`layout-DRC-LVS-clean` → `extracted-verified` → `silicon`) and the gap to T1
tracked in #3. Its second job is the friction protocol: every klayout-tools
gap met on the way is filed against the tool.

Status as of 2026-12-21, `main` @ `1bbf82e`. This file orders the work; it is
not evidence and not a specification. The evidence of record lives in
`sim/smoke-op/records/`, `verification/smoke/evidence/` and `layout/records/`;
the specification will live in `spec/` once ratified; `WORK_PLAN.md` is a
generated snapshot of the tracker, not direction.

## Where it stands

- **Design stage: `spec`.** Area is "not yet measured". Nothing is designed,
  taped out or measured ([README §Status](README.md#status)).
- **The specification is not ratified.** The README target table is still
  marked DRAFT, and [`spec/`](spec/README.md) is empty on `main` until #1
  closes. The draft spec and its seven decision records exist only on the
  branch of PR #7.
- **The verification harness is up, on placeholders only.** `make smoke` runs
  an analog ngspice smoke ([`sim/`](sim/README.md)), a digital cocotb + Icarus
  smoke on a stand-in counter that is not the toaster timer
  ([`verification/`](verification/README.md)), and a layout DRC smoke on a
  placeholder cell with a negative control through the pinned `klt`
  ([`layout/`](layout/README.md)). Each appends an evidence record; CI runs
  them. This is harness bring-up (#2, #16, #20), not block evidence.
- **Toolchain pins have one source each** and CI reads them through the
  runners' own loaders (#30, #40, #42, #47).
- **Empty until there is a design:** [`design/`](design/README.md),
  [`rtl/`](rtl/README.md), [`measurements/`](measurements/README.md).
  [`flow/`](flow/README.md) holds only a starter place-and-route request.

## Now

Ratifying the target specification is the only work in progress, and it gates
everything else ("before any design work lands", #1).

1. **#1, Draft and ratify the target spec** (`loom:important`). Carried by
   PR #7: a 13-row target table with a verification method per row, the 8-pin
   pin list, and decision records D-001 to D-007. Ratification is that PR
   merging after two independent reviews (engineering and market), with every
   `Status:` line flipped to `RATIFIED` in the PR itself
   ([CLAUDE.md](CLAUDE.md)). The PR is parked; see Blocked and waiting.
   - **Check before PR #7 merges: the README update.** #1's acceptance
     requires the README table to match the ratified spec and drop the DRAFT
     label. That belongs to this PR, not to later work: PR #7 (head
     `000a242`) already retitles the README heading to
     `## Target specification` and points the table at `spec/README.md`. It
     needs no issue or PR of its own.
2. **#39, the maximum cold-start browning time.** PR #46, stacked on PR #7's
   branch, records it as 240 s with a 300 s watchdog ceiling and a cold-start
   qualification gate. That selection was automatic, not an operator ruling,
   and the issue says the operator can reverse it.
3. **The evidence bar for ratification is settled** (#45, operator ruling
   2026-12-10): ratify on sound targets plus named verification methods, and
   gate measured row evidence in later per-row evidence PRs.

## Next

Once the spec is ratified, in the order the repository already fixes:

- First design issues for the basic timer. [CLAUDE.md](CLAUDE.md) names the
  three things to verify before anything else is added: the timer, the
  temperature input and the hold-down driver. The analog half (oscillator,
  comparator, driver) starts from the generic core in
  [`sim/harness/`](sim/harness/README.md); the digital half (the timer
  counter) chains to the cocotb harness under `verification/`
  ([CLAUDE.md §Harness bootstrap](CLAUDE.md#harness-bootstrap)).
- Per-row evidence PRs against the ratified table, one row's measured result
  at a time (#45). Reaching `schematic-sim` on the README ladder.

No issues are filed for these yet; they are not dispatchable until #1 closes.

## Later

- **Digital flow.** Fill in [`flow/request-par.json`](flow/request-par.json)
  once synthesis is wired up. Every digital claim built on a
  `klt place-and-route` request is gated on the three power reads in
  [`flow/README.md`](flow/README.md): `power.pdn` in the place-and-route
  response, `power_connectivity.status: "match"` from a gate-level-Verilog
  LVS, and a `klt erc` supply read. Claims not built on a place-and-route
  request are outside this gate: the timer's cocotb functional checks (see
  Next) need no routed layout and can record their evidence before one
  exists.
- **Layout to `layout-DRC-LVS-clean`**, then the first measured area: the
  README's `Area (measured, post-layout)` field takes only the as-built area
  of a DRC-clean, LVS-matched layout, against the AREA row of the spec.
- **`extracted-verified`**, and the T1 (sim-validated) award requested on #3.
- **Extra modes** (defrost, reheat, bagel) wait until the basic timer is
  verified ([README §Status](README.md#status)).
- **Silicon characterization** in `measurements/`, empty until tape-out.

## Blocked and waiting

- **PR #7 (spec ratification)** carries `loom:blocked` and `loom:operator`.
  It reached the rework cap after five consecutive reviewed heads each drew a
  blocking verdict, so automation will not revise it again; a person decides
  what happens next. The operator ruled on 2026-12-19 to keep it parked until
  its spec-decision blockers #39 and #45 are settled. #45 is closed; #39 is
  open.
- **PR #46 (decision #39)** is Judge-approved but based on PR #7's branch, so
  it cannot reach `main` ahead of PR #7. Its engineering ratification review
  at the current head requested changes (the README rows and D-007 disagree
  on what the cold-start gate covers).
- **Re-review of PR #7 under the #45 bar** waits on a reviewer-rubric update
  that #45 records as living outside this repository.
- **#3 (gap to T1)** stays `loom:blocked` until the tier award itself is
  requested on it; #1 gates the items that grade against a ratified spec.
  Its body predates the harness and still says no testbench or CI exists.

## Not planned

- **Anything that touches mains voltage.** The low-voltage supply, heating
  elements, the solenoid or its power transistor, and every safety cut-out
  are outside the chip and outside this repo; no document here gives mains
  wiring advice ([README §Status](README.md#status), [CLAUDE.md](CLAUDE.md)).
- **Modes, displays or a microcontroller** before the timer, the temperature
  input and the hold-down driver are verified ([CLAUDE.md](CLAUDE.md)).
- **Relaxing the ratified spec to make a result pass.** Spec changes go
  through `spec/` with a decision record ([CLAUDE.md](CLAUDE.md)).
- **Deleting or editing a recorded result.** A result is superseded only by a
  later record that says why ([CLAUDE.md](CLAUDE.md)).
- **A copy of the part in the post that prompted the project.** This is an
  original design of the same kind of part ([README](README.md)).
- **A 600 s browning range**, a new setting map or a counter and watchdog
  reallocation: out of scope for #39 as curated, unless the operator reverses
  the 240 s selection.

## Open direction questions

1. Does the operator confirm the automatic selection on #39 (240 s maximum,
   12 settings, 300 s watchdog ceiling), or reverse it to the 600 s option?
   PR #7 is parked until this is settled.
2. PR #7 is at the rework cap and automation will not revise it again. Should
   it be released for another revision under the #45 evidence bar, or closed
   and the spec re-drafted in a fresh PR?
3. PR #46 (D-007) makes a cold-start appliance qualification a gate *before*
   ratification, as input to the range decision. #45 moves measured PVT, LVS
   and area *row* evidence to per-row PRs *after* ratification; it does not
   name the appliance test. Does the cold-start qualification stay a
   pre-ratification gate, or does the #45 bar extend to it?
4. That qualification is an appliance-bench procedure, and nothing in this
   repository says who runs a physical toaster bench or where its record
   goes. Is it in scope for this repo, and if so where is it recorded?
5. Is tape-out intended for this block? The stage ladder ends at `silicon`
   and `measurements/` waits on tape-out, but no document or issue here
   commits to a shuttle or says what decides it.
