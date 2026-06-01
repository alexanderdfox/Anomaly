from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .disk_integrity import (
    DiskSnapshotConfig,
    ant_inspect_snapshot,
    compare_snapshots,
    create_snapshot,
    read_snapshot,
    write_snapshot,
)
from .models import SimulationConfig
from .ram_integrity import RamSnapshotConfig, create_ram_snapshot, default_pid
from .simulator import SecurityAutomataSimulator
from .storage import default_run_path, load_json_file, write_run_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="security-automata",
        description="Security automata app (Life + ant integrity agents)",
    )
    sub = parser.add_subparsers(dest="command")

    run = sub.add_parser("run", help="Run a simulation")
    _add_common_flags(run)
    run.add_argument("--config", type=Path, help="Path to JSON config file")
    run.add_argument("--quiet", action="store_true", help="Suppress per-step output")
    run.add_argument("--json", action="store_true", help="Print final result JSON")
    run.add_argument("--save-run", action="store_true", help="Persist run report under ./runs")
    run.add_argument("--output", type=Path, help="Write report JSON to explicit path")

    validate = sub.add_parser("validate-config", help="Validate a JSON config file")
    validate.add_argument("config", type=Path, help="Path to JSON config file")

    replay = sub.add_parser("show-run", help="Print summary from an existing run report JSON")
    replay.add_argument("report", type=Path, help="Path to saved run JSON")
    replay.add_argument("--json", action="store_true", help="Print full report")

    baseline = sub.add_parser("baseline", help="Create baseline snapshot from real filesystem data")
    baseline.add_argument("root", type=Path, help="Directory root to snapshot")
    baseline.add_argument("--snapshot", type=Path, required=True, help="Output snapshot JSON path")
    baseline.add_argument("--block-size", type=int, default=4096, help="Bytes per integrity block")
    baseline.add_argument("--max-files", type=int, default=2000, help="Maximum files to include")
    baseline.add_argument("--include-hidden", action="store_true", help="Include hidden files/directories")

    verify = sub.add_parser("verify", help="Verify filesystem against a baseline snapshot")
    verify.add_argument("root", type=Path, help="Directory root to verify")
    verify.add_argument("--snapshot", type=Path, required=True, help="Baseline snapshot JSON path")
    verify.add_argument("--block-size", type=int, default=4096, help="Bytes per integrity block")
    verify.add_argument("--max-files", type=int, default=2000, help="Maximum files to include")
    verify.add_argument("--include-hidden", action="store_true", help="Include hidden files/directories")
    verify.add_argument("--ant-count", type=int, default=4, help="Ant agents used for anomaly traversal")
    verify.add_argument("--scan-steps", type=int, default=300, help="Ant traversal steps")
    verify.add_argument("--grid-width", type=int, default=64, help="Traversal grid width")
    verify.add_argument("--json", action="store_true", help="Print full verification report JSON")
    verify.add_argument("--output", type=Path, help="Write verification report JSON to explicit path")

    ram_baseline = sub.add_parser("ram-baseline", help="Create RAM baseline snapshot for a process")
    ram_baseline.add_argument("--pid", type=int, default=default_pid(), help="PID to snapshot (default: current process)")
    ram_baseline.add_argument("--snapshot", type=Path, required=True, help="Output RAM snapshot JSON path")
    ram_baseline.add_argument("--max-regions", type=int, default=5000, help="Max regions/lines captured")

    ram_verify = sub.add_parser("ram-verify", help="Verify RAM snapshot against baseline for a process")
    ram_verify.add_argument("--pid", type=int, default=default_pid(), help="PID to verify (default: current process)")
    ram_verify.add_argument("--snapshot", type=Path, required=True, help="Baseline RAM snapshot JSON path")
    ram_verify.add_argument("--max-regions", type=int, default=5000, help="Max regions/lines captured")
    ram_verify.add_argument("--ant-count", type=int, default=4, help="Ant agents used for anomaly traversal")
    ram_verify.add_argument("--scan-steps", type=int, default=300, help="Ant traversal steps")
    ram_verify.add_argument("--grid-width", type=int, default=64, help="Traversal grid width")
    ram_verify.add_argument("--json", action="store_true", help="Print full verification report JSON")
    ram_verify.add_argument("--output", type=Path, help="Write verification report JSON to explicit path")
    return parser


def _add_common_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--width", type=int, default=20)
    parser.add_argument("--height", type=int, default=12)
    parser.add_argument("--ants", type=int, default=3)
    parser.add_argument("--steps", type=int, default=20)
    parser.add_argument("--corrupt-every", type=int, default=5)
    parser.add_argument("--injection-mode", choices=("ant", "random"), default="ant")
    parser.add_argument("--render-every", type=int, default=1)
    parser.add_argument("--max-anomaly-log", type=int, default=200)
    parser.add_argument("--seed", type=int, default=42)


def _config_from_args(args: argparse.Namespace) -> SimulationConfig:
    merged: dict[str, Any] = {
        "width": args.width,
        "height": args.height,
        "ants": args.ants,
        "steps": args.steps,
        "corrupt_every": args.corrupt_every,
        "injection_mode": args.injection_mode,
        "render_every": args.render_every,
        "max_anomaly_log": args.max_anomaly_log,
        "seed": args.seed,
    }
    if args.config:
        file_data = load_json_file(args.config)
        merged.update(file_data)
    cfg = SimulationConfig(**merged)
    cfg.validate()
    return cfg


def _summarize(report: dict[str, Any]) -> str:
    return (
        "Simulation complete. "
        f"injections={report['total_injections']} "
        f"anomalies={report['total_anomalies_detected']} "
        f"final_alive_cells={report['final_alive_cells']}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        args = parser.parse_args(["run"])

    try:
        if args.command == "validate-config":
            cfg_data = load_json_file(args.config)
            cfg = SimulationConfig(**cfg_data)
            cfg.validate()
            print(f"Config is valid: {args.config}")
            return 0

        if args.command == "show-run":
            report = load_json_file(args.report)
            if args.json:
                print(json.dumps(report, indent=2))
            else:
                print(_summarize(report))
            return 0

        if args.command == "baseline":
            snapshot_cfg = DiskSnapshotConfig(
                root=args.root,
                block_size=args.block_size,
                max_files=args.max_files,
                include_hidden=args.include_hidden,
            )
            snapshot = create_snapshot(snapshot_cfg)
            write_snapshot(snapshot, args.snapshot)
            print(
                "Baseline created. "
                f"files={snapshot.metadata['file_count']} blocks={snapshot.metadata['block_count']} "
                f"path={args.snapshot}"
            )
            return 0

        if args.command == "verify":
            baseline_snapshot = read_snapshot(args.snapshot)
            current_cfg = DiskSnapshotConfig(
                root=args.root,
                block_size=args.block_size,
                max_files=args.max_files,
                include_hidden=args.include_hidden,
            )
            current_snapshot = create_snapshot(current_cfg)
            diffs = compare_snapshots(baseline_snapshot, current_snapshot)
            ant_events = ant_inspect_snapshot(
                baseline_snapshot,
                current_snapshot,
                ant_count=args.ant_count,
                scan_steps=args.scan_steps,
                width=args.grid_width,
            )
            report = {
                "mode": "filesystem_verify",
                "root": str(args.root.resolve()),
                "baseline_metadata": baseline_snapshot.metadata,
                "current_metadata": current_snapshot.metadata,
                "diff_count": len(diffs),
                "ant_event_count": len(ant_events),
                "diffs": [d.to_dict() for d in diffs],
                "ant_events": [e.to_dict() for e in ant_events],
            }
            if args.json:
                print(json.dumps(report, indent=2))
            else:
                print(
                    "Verification complete. "
                    f"diffs={report['diff_count']} ant_events={report['ant_event_count']}"
                )
            if args.output:
                write_run_report(report, args.output)
                print(f"Wrote report to {args.output}")
            return 0

        if args.command == "ram-baseline":
            snapshot = create_ram_snapshot(RamSnapshotConfig(pid=args.pid, max_regions=args.max_regions))
            write_snapshot(snapshot, args.snapshot)
            print(
                "RAM baseline created. "
                f"pid={args.pid} regions={snapshot.metadata['region_count']} path={args.snapshot}"
            )
            return 0

        if args.command == "ram-verify":
            baseline_snapshot = read_snapshot(args.snapshot)
            current_snapshot = create_ram_snapshot(RamSnapshotConfig(pid=args.pid, max_regions=args.max_regions))
            diffs = compare_snapshots(baseline_snapshot, current_snapshot)
            ant_events = ant_inspect_snapshot(
                baseline_snapshot,
                current_snapshot,
                ant_count=args.ant_count,
                scan_steps=args.scan_steps,
                width=args.grid_width,
            )
            report = {
                "mode": "ram_verify",
                "pid": args.pid,
                "baseline_metadata": baseline_snapshot.metadata,
                "current_metadata": current_snapshot.metadata,
                "diff_count": len(diffs),
                "ant_event_count": len(ant_events),
                "diffs": [d.to_dict() for d in diffs],
                "ant_events": [e.to_dict() for e in ant_events],
            }
            if args.json:
                print(json.dumps(report, indent=2))
            else:
                print(
                    "RAM verification complete. "
                    f"diffs={report['diff_count']} ant_events={report['ant_event_count']}"
                )
            if args.output:
                write_run_report(report, args.output)
                print(f"Wrote report to {args.output}")
            return 0

        cfg = _config_from_args(args)
        simulator = SecurityAutomataSimulator(cfg)
        result = simulator.run(quiet=args.quiet)
        report = result.to_dict()

        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(_summarize(report))

        if args.output:
            write_run_report(report, args.output)
            print(f"Wrote report to {args.output}")
        elif args.save_run:
            path = default_run_path()
            write_run_report(report, path)
            print(f"Wrote report to {path}")
        return 0

    except (OSError, ValueError, TypeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
