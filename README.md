# Insurance Risk Stress-Testing Engine

A modern Python implementation of a stochastic macro stress-testing model for calculating Probability of Default (PD) in insurance entities. Built for institutional-grade reproducibility and end-user distribution.

## Quick Start

### Option 1: Run Directly (Python Required)

```bash
pip install -r requirements.txt

python stress_test_cli.py \
  --excel data/insurance_data.xlsx \
  --baseline-нмп 1.5 \
  --baseline-нвла 0.8 \
  --iterations 1000 \
  --output results/stress_test_results.csv
```

### Option 2: Standalone Executable (No Python Required)

#### Windows
```bash
build_executable.bat
dist\InsuranceStressTest.exe --excel data.xlsx --baseline-нмп 1.5 --baseline-нвла 0.8
```

#### macOS/Linux
```bash
chmod +x build_executable.sh
./build_executable.sh
./dist/InsuranceStressTest --excel data.xlsx --baseline-нмп 1.5 --baseline-нвла 0.8
```

## What It Does

Simulates 1,000 Monte Carlo iterations of market stress scenarios to calculate the **Probability of Default** for an insurance entity based on two solvency metrics:

- **НМП** (Solvency Margin Ratio) - Regulatory capital buffer
- **НВЛА** (High-Liquidity Asset Ratio) - Short-term liquidity position

Default occurs when either metric falls below regulatory minimum (< 1.0).

## Architecture

```
Historical Data (Excel)
    ↓
Correlation Matrix Calculation + NearPD Fix
    ↓
Cholesky Decomposition
    ↓
Monte Carlo Simulation (1,000 iterations)
    ↓
Shock Application to Baseline Financials
    ↓
Default Condition Evaluation
    ↓
PD = Defaults / 1,000 × 100%
```

## Key Features

✓ **Fully Vectorized** — No Python loops, NumPy/SciPy optimized
✓ **Numerically Stable** — NearPD correction for ill-conditioned matrices
✓ **Reproducible** — Fixed random seed ensures identical results
✓ **Distributable** — PyInstaller packages everything into single .exe
✓ **Modular** — Easy to customize shock models and default logic
✓ **Well-Documented** — Technical specs, code comments, CLI help

## Files

| File | Purpose |
|------|---------|
| `stress_test_engine.py` | Core engine class (main logic) |
| `stress_test_cli.py` | Command-line interface |
| `requirements.txt` | Python dependencies |
| `pyinstaller_config.spec` | PyInstaller configuration |
| `build_executable.bat` | Windows build script |
| `build_executable.sh` | macOS/Linux build script |
| `VS_CODE_SETUP.md` | VS Code project setup guide |
| `TECHNICAL_DOCUMENTATION.md` | Detailed technical architecture |
| `README.md` | This file |

## Setup (Development)

See [VS_CODE_SETUP.md](VS_CODE_SETUP.md) for detailed instructions.

**Quick Setup**:
```bash
python3 -m venv venv
source venv/bin/activate  # macOS/Linux
# or: venv\Scripts\activate.bat  # Windows

pip install -r requirements.txt
```

## Usage Examples

### Basic Run
```bash
python stress_test_cli.py --excel data.xlsx
```

### Custom Parameters
```bash
python stress_test_cli.py \
  --excel data.xlsx \
  --sheet 'Данные' \
  --baseline-нмп 1.8 \
  --baseline-нвла 0.9 \
  --iterations 5000 \
  --seed 123 \
  --output results.csv
```

### Python API
```python
from stress_test_engine import StressTestEngine

engine = StressTestEngine('data.xlsx', num_iterations=1000)

results = engine.run_full_pipeline(
    baseline_financials={'НМП': 1.5, 'НВЛА': 0.8},
    shock_weights={0: 0.3, 1: 0.25, 2: 0.25, 3: 0.2}
)

print(f"Probability of Default: {results['PD']:.2f}%")
```

## Input Data Requirements

**Excel File**: `insurance_data.xlsx`
**Sheet Name**: 'Данные' (Data)

**Minimum Columns** (numeric):
- Inflation
- FX (Exchange Rate)
- Oil
- Premiums
- Payouts

**Minimum Rows**: 30 observations (more is better for correlation stability)

## Output

Results CSV with columns:
- `iteration`: Simulation iteration number
- `НМП`: Shocked solvency margin ratio
- `НВЛА`: Shocked liquidity asset ratio
- `default`: 1 if entity defaulted, 0 otherwise

## Building Executable

### Windows
Double-click `build_executable.bat` or run:
```cmd
build_executable.bat
```
Output: `dist\InsuranceStressTest.exe`

### macOS/Linux
```bash
chmod +x build_executable.sh
./build_executable.sh
```
Output: `dist/InsuranceStressTest`

## Performance

| Iterations | Time | Memory |
|-----------|------|--------|
| 1,000 | ~2s | ~50 MB |
| 10,000 | ~15s | ~150 MB |
| 100,000 | ~2 min | ~500 MB |

## Customization

### Shock Model
Edit `stress_test_engine.py`, method `apply_shocks_to_baseline()`:
```python
# Adjust multipliers or use additive/exponential models
adjusted_нмп = baseline_нмп * (1 + 0.5 * weighted_shocks)
```

### Default Logic
Edit `stress_test_engine.py`, method `evaluate_default_condition()`:
```python
# Change condition threshold from < 1.0 to < 0.8, etc.
condition1 = (0 < нмп) & (нмп < 1.0)
```

### Shock Weights
CLI parameter or edit baseline in `stress_test_cli.py`:
```bash
--shock-weights 0.4,0.3,0.2,0.1
```

## Libraries

- **NumPy** (1.26.4) — Array operations, matrix algebra
- **SciPy** (1.13.0) — Cholesky decomposition, statistics
- **Pandas** (2.2.0) — Excel I/O, data transformation
- **PyInstaller** (6.1.0) — Executable packaging

## Reproducibility

✓ Fixed random seed ensures identical results across runs
✓ Fully deterministic linear algebra
✓ Same output on Windows/macOS/Linux with same input

**Example**:
```python
engine1 = StressTestEngine('data.xlsx', random_seed=42)
results1 = engine1.run_full_pipeline(...)

engine2 = StressTestEngine('data.xlsx', random_seed=42)
results2 = engine2.run_full_pipeline(...)

assert results1['PD'] == results2['PD']  # ✓ Guaranteed
```

## Documentation

- **Technical Details**: See [TECHNICAL_DOCUMENTATION.md](TECHNICAL_DOCUMENTATION.md)
- **VS Code Setup**: See [VS_CODE_SETUP.md](VS_CODE_SETUP.md)
- **CLI Help**: `python stress_test_cli.py --help`

## Troubleshooting

### Excel file not found
Place your Excel file in the `data/` directory:
```bash
python stress_test_cli.py --excel data/insurance_data.xlsx
```

### "ModuleNotFoundError: No module named 'scipy'"
Install dependencies:
```bash
pip install -r requirements.txt
```

### Build fails: "pyinstaller command not found"
Install PyInstaller:
```bash
pip install pyinstaller==6.1.0
```

### Results differ between runs
Ensure you're using the same random seed:
```bash
--seed 42
```

## Technical Stack

- **Python 3.10+**
- **NumPy** — Vectorized array operations
- **SciPy** — Scientific computing (Cholesky, stats)
- **Pandas** — Data I/O and manipulation
- **PyInstaller** — Standalone executable creation

## Version

**1.0** (2026-06-12)

## License

[Specify your license here - MIT, Proprietary, etc.]

## Contact

For questions or customizations, contact the quantitative risk team.

---

**Next Steps**:
1. Place your Excel file in the `data/` directory
2. Adjust baseline values for your entity
3. Run `python stress_test_cli.py --excel data/your_file.xlsx`
4. Review results in `stress_test_results.csv`
5. Build executable: `build_executable.bat` (Windows) or `build_executable.sh` (Unix)
6. Distribute to colleagues — no Python installation required!
# Stress-testing-1ver
