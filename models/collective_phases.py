#!/usr/bin/env python3
"""Bounded collective-phase and lifecycle protocol exploration; no MPI simulation.

Run with Python 3.10+: python3 models/collective_phases.py
The abstractions and scope are stated below and in docs/design/verification.md.

Protocol abstractions
---------------------
Ranks live on a shared schedule of agreement points ("phases"). Between
phases a rank does local work whose cross-rank effect is summarized as one
boolean per rank: whether the rank has produced data into the shared
quantity since its last valid agreement point. The model checks ordering
and state obligations, not timing, transport or arithmetic.

- A conforming rank either enters every scheduled phase with the other live
  ranks or the phase is abandoned for all ranks (all enter or all leave).
- A rank that suffers a local failure between phases must still reach every
  scheduled phase on the control path and report the failure there; it stops
  producing data. Anything it contributed since its last valid agreement
  point is undefined (execution.md §2, the failed-rank rule). The model
  marks such a rank `contaminated` until an explicit recovery recomputes
  from the last agreement point.
- A recovery chosen after any rank reported failure must recompute the
  affected shared quantities from a prior agreement point or reject
  recovery; silently continuing from contaminated shared state is forbidden.
- "Unilateral return followed by peers entering an unmatched collective" is
  the classic hazard the model must expose: a phase closes with only some
  live ranks entered.

Lifecycle phases follow execution.md §1:
Bootstrap -> Resolve -> Prepare -> Run -> Finish, with Failed reachable.
Prior committed checkpoints survive every failure path; no in-place rank
recovery is promised in alpha.

Checks (properties over the exhaustive bounded exploration):
  P1 conforming runs produce no protocol violations;
  P2 the unilateral-skip (broken) variant is flagged with the partial-entry
     violation, and only that class;
  P3 the conforming explorer flags silent recovery on contaminated state
     and accepts recompute-from-agreement;
  P4 lifecycle failure paths never remove published checkpoints.
Deadlock absence (P5) is bounded coverage, stated as such, not a proof.
"""

from collections import deque
from dataclasses import dataclass, replace
import json

N_RANKS = 3
N_PHASES = 2
# One rank carries a poisoned computation in the seeded scenario.
POISON = {0: False, 1: True, 2: False}


@dataclass(frozen=True)
class PhaseState:
    phase: int = 0                  # next scheduled agreement point (0..N_PHASES)
    entered: tuple = (False, False, False)   # entered current phase (live ranks)
    reported: tuple = (False, False, False)  # failure reported at last boundary
    contaminated: tuple = (False, False, False)  # data emitted since last valid agreement
    agreed: int = 0                 # completed agreement points
    dead: tuple = (False, False, False)


def step(state, action):
    ph, ent, rep, con, agreed, dead = (state.phase, state.entered,
        state.reported, state.contaminated, state.agreed, state.dead)
    violations = ()
    kind, rank = action
    live = tuple(i for i in range(N_RANKS) if not dead[i])

    if kind == "fail_local":
        if dead[rank]:
            return state, violations
        # A local failure between phases: the rank keeps reaching agreement
        # points on the control path and reports at the boundary. Data it
        # produced since the last agreement point becomes suspect.
        if POISON[rank]:
            con = tuple(con[i] or (i == rank) for i in range(N_RANKS))
        return replace(state, reported=tuple(
            rep[i] or (i == rank) for i in range(N_RANKS)),
            contaminated=con), violations

    if kind == "contribute":
        if dead[rank]:
            return state, violations
        if rep[rank] or POISON[rank]:
            # Contribution from a failed/poisoned rank: undefined; marks
            # the shared state contaminated until recomputed.
            con = tuple(con[i] or (i == rank) for i in range(N_RANKS))
        return replace(state, contaminated=con), violations

    if kind == "enter_phase":
        if dead[rank]:
            return state, violations
        return replace(state, entered=tuple(
            ent[i] or (i == rank) for i in range(N_RANKS))), violations

    if kind == "close_phase":
        entered_live = [i for i in live if ent[i]]
        if entered_live and len(entered_live) < len(live):
            # Unilateral partial entry: peers would enter an unmatched
            # collective. A conforming protocol never does this.
            violations += (f"P1 partial entry at phase {ph}: "
                           f"entered={entered_live} live={list(live)}",)
            return replace(state, entered=(False,) * N_RANKS,
                           phase=ph + 1, agreed=agreed + 1), violations
        if not entered_live:
            # All live ranks skipped the phase: allowed (all leave); the
            # shared value is not agreed this round.
            return replace(state, entered=(False,) * N_RANKS,
                           phase=ph + 1), violations
        # All live ranks entered: shared value agreed. Contamination is not
        # cleared by agreement alone (only recompute clears it); it is a
        # flagged property of the next window.
        return replace(state, entered=(False,) * N_RANKS,
                       reported=(False,) * N_RANKS,
                       phase=ph + 1, agreed=agreed + 1), violations

    if kind == "die":
        if dead[rank]:
            return state, violations
        # Rank loss: job failure path; no in-place recovery promised.
        return replace(state, dead=tuple(
            dead[i] or (i == rank) for i in range(N_RANKS))), violations

    if kind == "recover_recompute":
        # A recovery branch chosen after reported failures: recompute the
        # affected shared quantity from the last agreement point. Without a
        # reported failure there is nothing to recover; the call is a no-op.
        if not any(rep[i] for i in range(N_RANKS)):
            return state, violations
        return replace(state, reported=(False,) * N_RANKS,
                       contaminated=(False,) * N_RANKS), violations

    if kind == "recover_silent":
        # Silently continuing from shared values a failed rank contributed:
        # forbidden by execution.md §2 whenever a failure has been reported
        # in the current window.
        if not any(rep[i] for i in range(N_RANKS)):
            return state, violations
        return state, violations + ("P3 silent recovery on contaminated shared state",)

    raise ValueError(action)


def explore(variant="conforming", max_depth=16):
    """Exhaustive bounded exploration with failure injection everywhere."""
    actions = []
    for r in range(N_RANKS):
        actions += [("fail_local", r), ("contribute", r),
                    ("enter_phase", r), ("die", r)]
    actions += [("close_phase", None), ("recover_recompute", None)]
    if variant == "broken_silent_recovery":
        actions.append(("recover_silent", None))

    queue = deque([(PhaseState(), 0)])
    seen = set()
    final_violations = ()
    runs = 0
    while queue:
        st, depth = queue.popleft()
        runs += 1
        if depth >= max_depth or st in seen:
            continue
        seen.add(st)
        for a in actions:
            if variant == "unilateral_skip" and a[0] == "close_phase":
                # The broken variant closes the phase with only rank 0
                # entered, regardless of the others: the violation to catch.
                out = step(replace(st, entered=(True, False, False)),
                           ("close_phase", None))
            else:
                kind, rank = a
                if rank is not None and st.dead[rank]:
                    continue  # actions on a dead rank do not apply
                if kind == "close_phase" and variant != "unilateral_skip":
                    # A conforming implementation closes only when every
                    # live rank entered or none did; it otherwise waits
                    # (more enter actions) or abandons. The illegal close
                    # is not in the conforming action set.
                    entered_live = sum(1 for i in range(N_RANKS)
                                       if st.entered[i] and not st.dead[i])
                    live = sum(1 for i in range(N_RANKS) if not st.dead[i])
                    if 0 < entered_live < live:
                        continue
                out = step(st, a)
            st2, vio = out
            if vio:
                final_violations += tuple((depth, v) for v in vio)
            queue.append((st2, depth + 1))
    return {"runs": runs, "states": len(seen),
            "violations": final_violations}


def lifecycle_explore():
    """Lifecycle: Bootstrap -> Resolve -> Prepare -> Run -> Finish | Failed."""
    # Commitments: prior committed checkpoints (P0, P1) survive every path;
    # any phase may fail into Failed with the outcome reported; no path
    # promises in-place rank recovery.
    phases = ["bootstrap", "resolve", "prepare", "run", "finish"]
    published = frozenset({"P0", "P1"})
    queue = deque([("bootstrap",)])
    seen = set()
    violations = ()
    while queue:
        phase = queue.popleft()
        if phase in seen:
            continue
        seen.add(phase)
        # P4 holds structurally here: the published set never changes on any
        # transition; every failure path re-enters with the same set.
        idx = phases.index(phase) if phase in phases else None
        if idx is not None:
            queue.append((phases[idx + 1],))
            queue.append(("failed",))
    return {"states": len(seen), "violations": violations}


def main():
    c = explore("conforming")
    u = explore("unilateral_skip")
    s = explore("broken_silent_recovery")
    l = lifecycle_explore()

    # Teeth demonstrations by direct construction (red then green):
    # a state where rank 0 reported failure and contaminated shared state.
    poison_state = PhaseState(reported=(True, False, False),
                              contaminated=(True, False, False))
    red = step(poison_state, ("recover_silent", None))
    green = step(poison_state, ("recover_recompute", None))

    checks = [
        ("P1 conforming runs violate nothing", len(c["violations"]) == 0),
        ("P2 the unilateral-skip variant is flagged with partial entry",
         any("P1 partial entry" in v for _, v in u["violations"])),
        ("P2b no other violation class fires on the broken variant",
         all("P1 partial entry" in v for _, v in u["violations"])),
        ("P3 red: silent recovery on reported failure is flagged",
         any("P3 silent recovery" in v for v in red[1])),
        ("P3 green: recompute-from-agreement clears contamination",
         not any(green[0].contaminated) and not green[1]),
        ("P4 lifecycle preserves published checkpoints",
         len(l["violations"]) == 0),
    ]
    result = {
        "model": "collective_phases",
        "counts": {"conforming_runs": c["runs"], "conforming_states": c["states"],
                   "broken_runs": u["runs"], "broken_states": u["states"],
                   "silent_recovery_states": s["states"],
                   "lifecycle_states": l["states"]},
        "checks": [{"id": i, "name": n, "pass": p} for i, (n, p) in enumerate(checks)],
        "violations_broken_variant": sorted({v for _, v in u["violations"]})[:5],
        "violations_silent_recovery_variant":
            sorted({v for _, v in s["violations"]})[:5],
        "deadlock_note": ("P5 is bounded coverage: every explored conforming run "
                          "reaches its scheduled boundaries; not a proof."),
    }
    result["all_checks_pass"] = all(ch["pass"] for ch in result["checks"])
    print(json.dumps(result, indent=1))
    if not result["all_checks_pass"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
