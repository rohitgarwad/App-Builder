# main.py
import argparse
import sys
import traceback

from agent.graph import (
    agent,
    build_dependency_graph,
    compute_diff_preview,
    print_dependency_graph,
    profile_coder_execution,
    run_dependency_aware_execution,
    run_planner_and_architect,
    simulate_coder_execution,
    topo_sort_with_cycle_detection,
    validate_plan_and_taskplan,
)


def run_meta_modes(args, user_prompt):
    """
    Dispatcher for all non-coder modes:
    - dry run
    - diff preview
    - coder simulation
    - plan validation
    - dependency graph
    - profiling
    - dependency-aware execution
    """

    print("\n=== DRY-RUN / SIMULATION / VALIDATION MODE ===")

    # Always run planner + architect first
    plan, task_plan = run_planner_and_architect(user_prompt)

    print("\n--- PLAN ---")
    print(plan.model_dump_json(indent=2))

    print("\n--- TASK PLAN ---")
    print(task_plan.model_dump_json(indent=2))

    # ----------------------------------------------------
    # MODE: diff preview
    # ----------------------------------------------------
    if args.dry_run_diff:
        diff = compute_diff_preview(task_plan)
        print("\n--- DIFF PREVIEW ---")
        print("\nFiles that would be CREATED:")
        for f in diff["new_files"] or ["(none)"]:
            print(f"  + {f}")

        print("\nFiles that would be OVERWRITTEN:")
        for f in diff["existing_files"] or ["(none)"]:
            print(f"  ! {f}")
        return

    # ----------------------------------------------------
    # MODE: coder simulation
    # ----------------------------------------------------
    if args.simulate_coder:
        print("\n--- CODER SIMULATION ---")
        simulations = simulate_coder_execution(task_plan)
        for sim in simulations:
            print(f"\nStep {sim['step_index']} - File: {sim['filepath']}")
            print(f"Task: {sim['task_description']}")
            print("Simulation:")
            print(sim["simulation_text"])
        return

    # ----------------------------------------------------
    # MODE: plan validation
    # ----------------------------------------------------
    if args.validate_plan:
        print("\n--- PLAN CONSISTENCY VALIDATION ---")
        report = validate_plan_and_taskplan(plan, task_plan)

        if report["issues"]:
            print("\n❌ Issues:")
            for issue in report["issues"]:
                print(f"  - {issue}")
        else:
            print("\n✔ No critical issues found.")

        if report["warnings"]:
            print("\n⚠ Warnings:")
            for w in report["warnings"]:
                print(f"  - {w}")
        else:
            print("\n✔ No warnings.")
        return

    # ----------------------------------------------------
    # MODE: dependency graph
    # ----------------------------------------------------
    if args.dep_graph:
        print("\n--- DEPENDENCY GRAPH ---")
        graph = build_dependency_graph(task_plan)
        print_dependency_graph(graph)

        order, cycle = topo_sort_with_cycle_detection(graph)
        print("\n--- TOPOLOGICAL ORDER ---")
        if cycle:
            print("❌ Cycle detected:")
            print(" → ".join(cycle))
        else:
            for f in order:
                print(f"  - {f}")
        return

    # ----------------------------------------------------
    # MODE: profiling
    # ----------------------------------------------------
    if args.profile:
        print("\n--- CODER EXECUTION PROFILE ---")
        profile = profile_coder_execution(user_prompt, recursion_limit=args.recursion_limit)

        print("\n--- PROFILE REPORT ---")
        print(profile)
        return

    # ----------------------------------------------------
    # MODE: dependency-aware execution (parallel + safe)
    # ----------------------------------------------------
    if args.dep_exec:
        print("\n--- DEPENDENCY-AWARE PARALLEL EXECUTION ---")

        result = run_dependency_aware_execution(
            task_plan,
            max_workers=args.dep_exec_workers,
        )

        print("\n--- EXECUTION RESULT ---")
        print(result)
        return

    # ----------------------------------------------------
    print("\n(No files were written because a meta mode was enabled.)")


def main():
    parser = argparse.ArgumentParser(description="Run engineering project planner")

    parser.add_argument("--recursion-limit", "-r", type=int, default=100)

    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--dry-run-diff", action="store_true")
    parser.add_argument("--simulate-coder", action="store_true")
    parser.add_argument("--validate-plan", action="store_true")
    parser.add_argument("--dep-graph", action="store_true")
    parser.add_argument("--profile", action="store_true")

    parser.add_argument("--dep-exec", action="store_true")
    parser.add_argument("--dep-exec-workers", type=int, default=4)

    args = parser.parse_args()

    try:
        user_prompt = input("Enter your project prompt: ")

        # Meta-mode dispatcher
        if (
            args.dry_run
            or args.dry_run_diff
            or args.simulate_coder
            or args.validate_plan
            or args.dep_graph
            or args.profile
            or args.dep_exec
        ):
            run_meta_modes(args, user_prompt)
            return

        # Full pipeline
        result = agent.invoke(
            {"user_prompt": user_prompt},
            {"recursion_limit": args.recursion_limit},
        )
        print("Final State:", result)

    except KeyboardInterrupt:
        print("\nOperation cancelled by user.")
        sys.exit(0)
    except Exception as e:
        traceback.print_exc()
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
