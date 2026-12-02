# Reproducible Python Type Checker Benchmark

Reproduces the 201-file (17,999-line) cold type-checking benchmark and typing edge-case checks from:
- EN: [ty 1.0 vs. Pyrefly vs. Zuban vs. Pyright vs. mypy](https://www.alekseialeinikov.com/en/blog/topics/programming/ty-vs-pyrefly-vs-zuban-vs-pyright-vs-mypy)
- DE: [ty 1.0 vs. Pyrefly vs. Zuban vs. Pyright vs. mypy Vergleich](https://www.alekseialeinikov.com/de/blog/topics/programming/ty-vs-pyrefly-vs-zuban-vs-pyright-vs-mypy-vergleich)

## Files

- `run_benchmark.py` — generates the 201-file typed Python codebase in a temporary directory, clears caches between runs, and measures 3 cold runs per checker (`wall time` + `Peak RSS`).
- `cases/edge_cases.py` — standalone `Protocol`, `Generic`, `TypedDict`, `TypeGuard`, and `ParamSpec` edge cases.
- `pyproject.toml` — shared Python 3.12 configuration for `ty`, `mypy`, `pyright`, and `zuban`.
- `vscode-settings.json` — snippet to disable Pylance duplicate diagnostics when switching to `ty` or `Pyrefly`.

## Tested Versions

- `ty==1.0.0`
- `pyrefly==1.5.1`
- `zuban==0.11.1`
- `mypy==2.4.1`
- `pyright==1.1.414`

## Run Locally

```bash
python3 -m venv .venv-bench
.venv-bench/bin/pip install ty==1.0.0 pyrefly==1.5.1 zuban==0.11.1 mypy==2.4.1 pyright==1.1.414
.venv-bench/bin/python run_benchmark.py
```
