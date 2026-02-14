# Programmatic Model Scanning with ModelScan

> Integrate ProtectAI's ModelScan into Python applications and MLOps pipelines to automatically detect serialization attacks in ML model files.

## Overview

### What is this?

Machine learning models stored in formats like Pickle, PyTorch, and TensorFlow can contain hidden malicious code that executes when the model is loaded. This project provides a Python-based workflow for scanning model files programmatically using the [ModelScan](https://github.com/protectai/modelscan) library, enabling automated detection of these threats within your own applications and pipelines.

### Why use this?

Loading an untrusted ML model can lead to arbitrary code execution on your system. Without automated scanning, you would need to manually inspect model files or rely on trust-based approaches. This workflow lets you embed model safety checks directly into your code — gating model deployments, validating uploads, or auditing model registries — with structured, machine-readable results.

### When to use this?

Use this workflow when you need to scan model files from within Python code rather than from the command line. It is designed for automated environments.

**Example use cases:**
- CI/CD pipeline gates that block unsafe models before deployment
- Model registry webhooks that validate uploads on arrival
- Batch scanning of model directories with aggregated reporting
- Custom applications that accept model file uploads and must verify safety

---

## Quick Start

### Prerequisites

- Python 3.10+
- pip

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-protectai-modelscan-programmatic-model-scanning.git
cd workflow-protectai-modelscan-programmatic-model-scanning
pip install -r requirements.txt
```

### Basic Usage

```bash
# Scan a single model file
python scripts/scan_model.py path/to/model.pkl

# Scan a directory of models
python scripts/scan_model.py path/to/models/

# Scan with JSON output
python scripts/scan_model.py model.pt --format json --output report.json

# Use as a CI/CD gate (exits with code 1 if HIGH+ issues found)
python scripts/scan_model.py model.pkl --fail-on-issues --threshold HIGH
```

---

## Project Structure

```
workflow-protectai-modelscan-programmatic-model-scanning/
├── README.md
├── requirements.txt
├── .gitignore
├── src/
│   ├── __init__.py
│   ├── scanning/                # Core scanning wrapper
│   │   ├── __init__.py
│   │   └── scanner.py           # ModelScanner class
│   ├── config/                  # Settings construction
│   │   ├── __init__.py
│   │   └── settings_builder.py  # Fluent SettingsBuilder API
│   └── reporting/               # Output formatting
│       ├── __init__.py
│       └── formatters.py        # Console and JSON formatters
├── scripts/                     # CLI entry points
│   ├── scan_model.py            # Single model scan
│   └── batch_scan.py            # Multi-model batch scan
├── examples/                    # Standalone usage examples
│   ├── basic_scan.py            # Minimal scan example
│   ├── custom_settings.py       # Custom scanner configuration
│   └── pipeline_gate.py         # CI/CD gate pattern
└── tests/                       # Unit tests
    ├── test_scanner.py
    └── test_settings_builder.py
```

**Why this structure?** This is a security scanning/integration workflow rather than a model training project. The layout separates the scanning engine (`src/scanning/`), its configuration (`src/config/`), and result formatting (`src/reporting/`) into distinct modules. Entry-point scripts live in `scripts/`, while `examples/` provides copy-paste patterns for common integration scenarios.

---

## Configuration

ModelScan behavior is controlled through a settings dictionary. The `SettingsBuilder` class provides a fluent API for constructing custom settings without modifying library defaults.

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `scanners` | Map of scanner class paths to `{enabled, supported_extensions}` | All 7 built-in scanners enabled |
| `unsafe_globals` | Severity-keyed map of Python modules/functions to flag | Covers `os`, `subprocess`, `eval`, `exec`, etc. |
| `reporting.module` | Report class to use (`ConsoleReport` or `JSONReport`) | `ConsoleReport` |
| `reporting.settings.show_skipped` | Include skipped files in output | `false` |
| `reporting.settings.output_file` | File path for JSON report output | None |

### Building Custom Settings

```python
from src.config import SettingsBuilder

settings = (
    SettingsBuilder()
    .enable_only_scanners([
        "modelscan.scanners.PickleUnsafeOpScan",
        "modelscan.scanners.PyTorchUnsafeOpScan",
    ])
    .add_unsafe_global("HIGH", "custom_module", ["dangerous_func"])
    .set_reporting_format("json", output_file="results.json")
    .build()
)
```

### Loading from TOML

```python
builder = SettingsBuilder.from_toml_file("modelscan-settings.toml")
settings = builder.build()
```

---

## Detailed Usage

### Step-by-Step Guide

The workflow follows five steps:

**1. Import and Initialize**

```python
from src.scanning import ModelScanner

# Default settings enable all scanners
scanner = ModelScanner()

# Or with custom settings
from src.config import SettingsBuilder
settings = SettingsBuilder().disable_scanner("modelscan.scanners.H5LambdaDetectScan").build()
scanner = ModelScanner(settings=settings)
```

**2. Execute Scan**

```python
results = scanner.scan("path/to/model.pkl")
# results is a dict with keys: summary, issues, errors
```

**3. Inspect Issues**

```python
# Flat list of all issues
issues = scanner.get_issues()

# Grouped by severity
by_severity = scanner.get_issues_by_severity()
critical = by_severity["CRITICAL"]

# Human-readable summary
print(scanner.issue_summary())
```

**4. Make Pipeline Decisions**

```python
if scanner.has_critical_issues():
    raise RuntimeError("Model contains critical security issues")

if scanner.has_issues_at_or_above("HIGH"):
    block_deployment()
```

**5. Generate Reports**

```python
from src.reporting import format_console_summary, save_json_report

# Console output
print(format_console_summary(results))

# JSON file
save_json_report(results, "output/scan_report.json")
```

### Supported Model Formats

| Format | Extensions | Scanner |
|--------|-----------|---------|
| Pickle | `.pkl`, `.pickle`, `.joblib`, `.dill`, `.dat`, `.data` | `PickleUnsafeOpScan` |
| PyTorch | `.bin`, `.pt`, `.pth`, `.ckpt` | `PyTorchUnsafeOpScan` |
| NumPy | `.npy` | `NumpyUnsafeOpScan` |
| Keras (H5) | `.h5` | `H5LambdaDetectScan` |
| Keras (v3) | `.keras` | `KerasLambdaDetectScan` |
| TensorFlow SavedModel | `.pb` | `SavedModelLambdaDetectScan`, `SavedModelTensorflowOpScan` |

### CLI Options

```
python scripts/scan_model.py --help

positional arguments:
  path                  Path to a model file or directory to scan

options:
  --format {console,json}   Output format (default: console)
  --output, -o PATH         Save JSON report to file
  --threshold LEVEL         Severity threshold for --fail-on-issues
  --fail-on-issues          Exit with code 1 if issues meet threshold
  --show-skipped            Include skipped files in output
  --settings-file PATH      TOML settings file
  -v, --verbose             Debug-level logging
```

---

## Development

### Running Tests

```bash
pip install pytest
pytest tests/ -v
```

### Code Style

This project uses type hints throughout. To check types:

```bash
pip install mypy
mypy src/ --ignore-missing-imports
```

---

## References

- [ModelScan GitHub Repository](https://github.com/protectai/modelscan)
- [ProtectAI — ML Security](https://protectai.com/)
- [Hugging Face — Pickle Scanning](https://huggingface.co/docs/hub/security-pickle)

---

## License

This project is provided for educational and integration purposes. ModelScan itself is licensed under Apache 2.0 — see the [ModelScan repository](https://github.com/protectai/modelscan) for details.
