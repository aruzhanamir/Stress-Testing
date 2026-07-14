# Insurance Stress-Testing Engine — Notion Reference Card

## Overview

**Project**: Python-based stochastic macro stress-testing model for insurance entities
**Purpose**: Calculate Probability of Default (PD) using Monte Carlo simulation
**Status**: Production-Ready v1.0

---

## Pipeline Summary

```
Data Ingestion
  ↓ (Excel sheet 'Данные')
Correlation Matrix + NearPD Correction
  ↓ (Ensure positive semi-definite)
Cholesky Decomposition (M = CC^T)
  ↓ (Introduce correlation structure)
Monte Carlo Simulation (1,000 iterations)
  ↓ (Generate correlated market shocks)
Shock Application to Baseline Financials
  ↓ (НМП, НВЛА adjustments)
Default Condition Evaluation
  ↓ (IF(OR(0<НМП<1; 0<НВЛА<1); 1; 0))
Probability of Default Calculation
  ↓ (PD = defaults / 1,000 × 100%)
Export Results (CSV)
```

---

## Key Technical Components

### 1. Data Ingestion
- **Input**: Excel file with sheet 'Данные'
- **Columns**: Inflation, FX, Oil, Premiums, Payouts (minimum)
- **Processing**: Auto-detects numeric columns, handles missing data
- **Library**: `pandas.read_excel()`

### 2. Correlation Matrix
- **Calculation**: Pearson correlation from historical variables
- **Shape**: (n_variables × n_variables), symmetric
- **Issue**: Real-world data may not be positive semi-definite
- **Fix**: NearPD eigenvalue clipping (tolerance = 1e-10)

### 3. Cholesky Decomposition
- **Purpose**: Factorize M = CC^T (C = lower triangular)
- **Use**: Introduce correlation into independent random shocks
- **Library**: `scipy.linalg.cholesky()`
- **Guarantee**: Works if M is positive semi-definite

### 4. Monte Carlo Simulation
- **Iterations**: 1,000 (adjustable)
- **Process**:
  1. Generate U(0,1) random numbers
  2. Transform via inverse normal CDF → N(0,1)
  3. Apply Cholesky → Correlated shocks
- **Output**: (1000 × n_variables) shock matrix
- **Library**: `scipy.stats.norm.ppf()` for inverse CDF

### 5. Shock Application
- **Model**: Multiplicative with weighted aggregation
- **Formula**: 
  ```
  shocked_value = baseline × (1 + multiplier × aggregate_shock)
  ```
- **Example**:
  ```
  НМП_shocked = 1.5 × (1 + 0.5 × weighted_shock)
  НВЛА_shocked = 0.8 × (1 + 0.3 × weighted_shock)
  ```

### 6. Default Logic (Vectorized)
```
Default = 1 if (0 < НМП < 1) OR (0 < НВЛА < 1)
Default = 0 otherwise
```
- **Interpretation**: Either metric below regulatory minimum = stress condition
- **Implementation**: NumPy broadcasting (no loops)

### 7. PD Calculation
```
PD (%) = (Count of defaults) / (Total iterations) × 100%
```
- **Example**: 153 defaults / 1,000 iterations = 15.3%
- **Confidence**: 95% CI ≈ PD ± 1.96√(PD×(1-PD)/n)

---

## Core Class Interface

### `StressTestEngine`

```python
from stress_test_engine import StressTestEngine

engine = StressTestEngine(
    excel_path='data.xlsx',
    sheet_name='Данные',
    num_iterations=1000,
    random_seed=42
)

results = engine.run_full_pipeline(
    baseline_financials={'НМП': 1.5, 'НВЛА': 0.8},
    shock_weights={0: 0.3, 1: 0.25, 2: 0.25, 3: 0.2},
    variables=['Inflation', 'FX', 'Oil', 'Premiums']
)

print(f"PD: {results['PD']:.2f}%")
```

### Key Methods

| Method | Returns | Purpose |
|--------|---------|---------|
| `load_data()` | DataFrame | Ingest Excel data |
| `calculate_correlation_matrix()` | ndarray | Compute M |
| `ensure_positive_semidefinite()` | ndarray | NearPD fix |
| `cholesky_decomposition()` | ndarray | Decompose to C |
| `generate_market_shocks()` | ndarray | MC simulation |
| `apply_shocks_to_baseline()` | ndarray | Adjust financials |
| `evaluate_default_condition()` | ndarray | Binary defaults |
| `calculate_pd()` | float | Final PD (%) |
| `run_full_pipeline()` | dict | Execute all steps |
| `export_results()` | None | Write CSV |

---

## Library Stack

| Library | Version | Use Case |
|---------|---------|----------|
| **NumPy** | 1.26.4 | Matrix ops, vectorization, broadcasting |
| **SciPy** | 1.13.0 | Cholesky, inverse normal CDF, eigenvalue decomposition |
| **Pandas** | 2.2.0 | Excel I/O, DataFrame operations |
| **OpenPyXL** | 3.1.1 | .xlsx file handling (required by pandas) |
| **PyInstaller** | 6.1.0 | Bundle into standalone .exe |

### Why These?
- ✓ NumPy vectorization: 1000x faster than Python loops
- ✓ SciPy battle-tested algorithms: Cholesky, stats
- ✓ Pandas: Industry-standard for tabular data
- ✓ PyInstaller: No Python installation required for end-users

---

## Performance Profile

| Scenario | Time | Memory |
|----------|------|--------|
| 1,000 iterations, 5 variables | ~2 seconds | ~50 MB |
| 10,000 iterations, 5 variables | ~15 seconds | ~150 MB |
| 100,000 iterations, 5 variables | ~2 minutes | ~500 MB |

**Vectorization**: 100% — all operations use NumPy/SciPy arrays, no Python loops.

---

## Input/Output Specifications

### Input Requirements
- **File Format**: Excel (.xlsx)
- **Sheet Name**: 'Данные'
- **Data Type**: Numeric time series (minimum 30 observations)
- **Columns**: Inflation, FX, Oil, Premiums, Payouts (+ any others)

### Output Format
**CSV File** with columns:
- `iteration` — Simulation step (1-1000)
- `НМП` — Shocked solvency margin ratio
- `НВЛА` — Shocked liquidity asset ratio
- `default` — 1 if defaulted, 0 otherwise

---

## Reproducibility

✓ **Fixed Random Seed**: `random_seed=42` (default)
✓ **Deterministic Algorithms**: Eigendecomposition, Cholesky
✓ **Cross-Platform**: Same results on Windows/macOS/Linux
✓ **Version Stable**: Same output with fixed library versions

**Guarantee**: Running the engine twice with identical inputs yields identical PD results.

---

## CLI Usage

```bash
# Basic
python stress_test_cli.py --excel data.xlsx

# Full parameters
python stress_test_cli.py \
  --excel data.xlsx \
  --sheet 'Данные' \
  --baseline-нмп 1.5 \
  --baseline-нвла 0.8 \
  --iterations 1000 \
  --seed 42 \
  --output results.csv \
  --shock-weights 0.3,0.25,0.25,0.2 \
  --variables Inflation,FX,Oil,Premiums

# Help
python stress_test_cli.py --help
```

---

## Standalone Executable

### Build

**Windows**:
```cmd
build_executable.bat
→ dist\InsuranceStressTest.exe (~80 MB)
```

**macOS/Linux**:
```bash
chmod +x build_executable.sh
./build_executable.sh
→ dist/InsuranceStressTest (~80 MB)
```

### Distribution
- ✓ No Python required on end-user machines
- ✓ Single .exe file, all dependencies bundled
- ✓ Same functionality as Python version
- ✓ Standalone & portable

### Run (End-User)
```cmd
InsuranceStressTest.exe --excel mydata.xlsx --baseline-нмп 1.5 --baseline-нвла 0.8
```

---

## Customization Points

### 1. Shock Model
**File**: `stress_test_engine.py` line ~180
**Current**: Multiplicative (baseline × (1 + multiplier × shock))
**Alternatives**: Additive, exponential, piecewise-linear

### 2. Default Condition
**File**: `stress_test_engine.py` line ~230
**Current**: OR logic (either metric can trigger default)
**Alternatives**: AND logic (both must be stressed), different thresholds

### 3. Baseline Values
**CLI**: `--baseline-нмп` and `--baseline-нвла`
**Python API**: Pass `baseline_financials` dict to `run_full_pipeline()`

### 4. Shock Weights
**CLI**: `--shock-weights 0.3,0.25,0.25,0.2`
**Python API**: Pass `shock_weights` dict to `run_full_pipeline()`

### 5. Iterations
**CLI**: `--iterations 5000`
**Python API**: Pass `num_iterations` to `StressTestEngine()` constructor

---

## Numerical Stability: NearPD

### Problem
Empirical correlation matrices may have small negative eigenvalues → Cholesky fails.

**Root Causes**:
- Finite sample bias
- Rounding errors
- Multicollinearity in data

### Solution: Eigenvalue Clipping
```python
λ, Q = eigh(M)  # M = Q Λ Q^T
λ = max(λ, 1e-10)  # Clip negatives to tolerance
M_fixed = Q @ diag(λ) @ Q^T
```

### Verification
- Print eigenvalue range: `[λ_min, λ_max]`
- All λ ≥ 1e-10 → Positive semi-definite ✓
- Cholesky guaranteed to succeed

---

## Testing & Validation

### Basic Sanity Checks
1. PD ∈ [0%, 100%] ✓
2. Default count ≤ iterations ✓
3. Shocked values vary (shocks ≠ 0) ✓
4. Correlation(shocks) ≈ input correlation ✓

### Reproducibility Check
```python
engine1 = StressTestEngine('data.xlsx', random_seed=42)
results1 = engine1.run_full_pipeline(...)

engine2 = StressTestEngine('data.xlsx', random_seed=42)
results2 = engine2.run_full_pipeline(...)

assert results1['PD'] == results2['PD']  # ✓ Should pass
```

---

## Deployment Checklist

- [ ] Excel file prepared and validated
- [ ] Column names documented
- [ ] Baseline values confirmed with stakeholders
- [ ] Shock weights calibrated
- [ ] Local testing complete (matches expectations)
- [ ] Executable built: `build_executable.bat` or `build_executable.sh`
- [ ] Executable tested on clean machine (no Python)
- [ ] Results CSV reviewed (no NaN, defaults reasonable)
- [ ] Documentation updated with entity-specific notes
- [ ] Distributed to colleagues with CLI instructions

---

## Key Files

| File | Purpose | Size |
|------|---------|------|
| `stress_test_engine.py` | Core class, all pipeline logic | ~350 lines |
| `stress_test_cli.py` | CLI wrapper for end-users | ~150 lines |
| `requirements.txt` | Python dependencies | ~5 lines |
| `pyinstaller_config.spec` | Executable build config | ~40 lines |
| `build_executable.bat` | Windows build script | ~30 lines |
| `build_executable.sh` | Unix build script | ~40 lines |
| `TECHNICAL_DOCUMENTATION.md` | Deep technical reference | ~600 lines |
| `VS_CODE_SETUP.md` | Development environment setup | ~200 lines |
| `README.md` | User-facing documentation | ~300 lines |

---

## Version & Maintenance

- **Current Version**: 1.0
- **Release Date**: 2026-06-12
- **Python**: 3.10+
- **Status**: Production-Ready

### Future Enhancements (Out of Scope v1.0)
- GUI interface (PyQt, Streamlit)
- Batch processing (multiple entities)
- Sensitivity analysis (Tornado charts)
- Historical backtesting
- Model validation metrics

---

## Support & Troubleshooting

### "Excel file not found"
→ Place in `data/` directory: `--excel data/your_file.xlsx`

### "ModuleNotFoundError: scipy"
→ Install dependencies: `pip install -r requirements.txt`

### Results differ between runs
→ Use same random seed: `--seed 42`

### Build fails
→ Ensure PyInstaller installed: `pip install pyinstaller==6.1.0`

### Different PD from Excel VBA version
→ Check: baseline values, shock weights, default condition logic, rounding

---

## References

- **Cholesky**: Golub & Van Loan (2013), Matrix Computations
- **Monte Carlo**: Glasserman (2004), Monte Carlo Methods in Financial Engineering
- **NearPD**: Higham (2002), Computing the Nearest Correlation Matrix
- **PD Modeling**: Basel III, BCBS framework documents

---

**Last Updated**: 2026-06-12 | **Maintainer**: Quantitative Risk Team
