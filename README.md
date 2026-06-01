# Ada/SPARK Security Automata Prototype

This project is a **security system concept prototype** built in Ada with a SPARK-oriented core.

It models:

- A 2D memory/integrity grid (`Dead`/`Alive` cells)
- Conway's Game of Life for expected system evolution
- Periodic deterministic corruption (simulated anomalies)
- Langton-like ant agents that inspect cells, detect deviations, and repair them
- Console logging for anomaly events and simple grid visualization

## Project Structure

- `simulation_config.ads`  
  Central configuration constants (grid size, ant count, simulation length, anomaly frequency).

- `cell_grid.ads`, `cell_grid.adb`  
  Core grid data model and evolution rules (SPARK mode enabled).

- `ant_agents.ads`, `ant_agents.adb`  
  Ant data structures and movement/inspection/repair behavior.

- `anomaly_logger.ads`, `anomaly_logger.adb`  
  Logs integrity deviations and tracks total anomaly count.

- `grid_renderer.ads`, `grid_renderer.adb`  
  Console text rendering (`#` for alive, `.` for dead).

- `main.adb`  
  End-to-end simulation driver.

- `ada_security_automata.gpr`  
  GNAT project file used for compilation.

## Requirements

Install an Ada toolchain that includes `gprbuild` (GNAT community/professional distributions are typical choices).

Optional for SPARK analysis:

- SPARK tools such as `gnatprove`

## Compile

From the project directory:

```bash
gprbuild -P ada_security_automata.gpr
```

This builds the `main` executable.

## Run

```bash
./main
```

## Ada Harddrive Integrity Tool

The Ada codebase now includes a real filesystem integrity checker:

- `disk_integrity.ads`, `disk_integrity.adb` - baseline/verify logic over real files
- `harddrive_integrity_main.adb` - command-line entrypoint

It scans files under a directory, splits them into blocks, computes per-block hashes, and compares current disk state to a saved baseline.

### Build

```bash
gprbuild -P ada_security_automata.gpr
```

### Create Baseline

```bash
./harddrive_integrity_main baseline /path/to/monitor baselines/main_integrity.txt 4096 2000
```

Arguments:

1. mode: `baseline`
2. root directory to scan
3. baseline file output path
4. block size in bytes (optional, default `4096`)
5. max files to scan (optional, default `2000`)

### Verify Against Baseline

```bash
./harddrive_integrity_main verify /path/to/monitor baselines/main_integrity.txt 4096 2000
```

Verification output reports:

- `[added]` blocks not present in baseline
- `[removed]` blocks missing from current scan
- `[modified]` blocks with changed hash

Then prints a summary with total added/removed/modified counts.

The program prints:

- Step-by-step grid states
- Anomaly log lines when ants detect mismatches
- Final count of repaired anomalies

## How to Use / Customize

Edit constants in `simulation_config.ads`:

- `Grid_Width`, `Grid_Height` - size of simulated memory space
- `Ant_Count` - number of integrity-checking agents
- `Simulation_Steps` - total number of update cycles
- `Corrupt_Every` - corruption injection interval in steps

Then rebuild and rerun:

```bash
gprbuild -P ada_security_automata.gpr
./main
```

## Simulation Semantics

- `Expected` grid: evolves only via Life rules (reference integrity model).
- `Actual` grid: also evolves via Life but receives periodic corruption flips.
- Ants compare `Actual` vs `Expected` at visited cells:
  - If equal: no anomaly.
  - If different: anomaly is logged and the cell is repaired to expected value.

This represents a simple model of **runtime integrity monitoring + self-healing**.

## SPARK-Oriented Notes

- Core grid logic is designed with SPARK mode and contracts in mind.
- I/O and logging are intentionally separated into non-SPARK packages.
- This split allows you to focus formal analysis on the computational core while keeping practical simulation output.

## Troubleshooting

- `gprbuild: command not found`  
  Install GNAT/Ada tools and ensure binaries are on your `PATH`.

- Executable not found after build  
  Re-run the build command and check for compile errors in output.

## Python App

There is also a production-style Python implementation with package structure, CLI subcommands, config files, and persistent run artifacts.

### Entry Points

- Recommended: `python3 -m security_automata_app ...`
- Backward-compatible wrapper: `python3 security_automata_demo.py ...`

### Run with Defaults

```bash
python3 -m security_automata_app run
```

### Use JSON Config

```bash
python3 -m security_automata_app run --config configs/default_config.json
```

### Save Run Artifact

```bash
python3 -m security_automata_app run --save-run
```

This writes a timestamped JSON report under `runs/`.

### Validate Config File

```bash
python3 -m security_automata_app validate-config configs/default_config.json
```

### Inspect Existing Run

```bash
python3 -m security_automata_app show-run runs/<report>.json
python3 -m security_automata_app show-run runs/<report>.json --json
```

### Real Filesystem Integrity Mode

This mode works on real disk data (read-only scan) by hashing file blocks and comparing current state to a baseline.

Create a baseline snapshot:

```bash
python3 -m security_automata_app baseline /path/to/monitor --snapshot baselines/main.json
```

Verify current disk state against baseline:

```bash
python3 -m security_automata_app verify /path/to/monitor --snapshot baselines/main.json
```

Get full machine-readable verification output:

```bash
python3 -m security_automata_app verify /path/to/monitor --snapshot baselines/main.json --json --output runs/verify.json
```

Useful options:

- `--block-size 4096` sets bytes per hashed block
- `--max-files 2000` limits scan scope
- `--include-hidden` includes hidden files/directories
- `--ant-count`, `--scan-steps`, `--grid-width` tune ant-based traversal

Safety notes:

- The tool does **not** modify files.
- "Repair" in filesystem mode is reporting-only; you can wire your own recovery workflow on top of report outputs.

### RAM Integrity Mode

You can also baseline and verify real process memory-region state.

Create RAM baseline for a PID:

```bash
python3 -m security_automata_app ram-baseline --pid 12345 --snapshot baselines/ram_12345.json
```

Verify same PID against RAM baseline:

```bash
python3 -m security_automata_app ram-verify --pid 12345 --snapshot baselines/ram_12345.json
```

Notes:

- On macOS this uses `vmmap -summary` region data.
- If `vmmap` permissions block access, macOS falls back to `ps`-based RAM metrics hashing.
- If process inspection tools are blocked (sandbox/permissions), it falls back to current-process Python runtime memory metrics.
- On Linux this uses `/proc/<pid>/maps`.
- This is read-only and does not modify process memory.
- Permissions can restrict visibility for some target PIDs; start by testing with your own process.

### Run Tests

```bash
python3 -m unittest tests/test_simulator.py tests/test_disk_integrity.py tests/test_ram_integrity.py
```
