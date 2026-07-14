# Insurance Risk Stress-Testing Engine - Technical Documentation

## Executive Summary

A **vectorized Python implementation** of a stochastic macro stress-testing model for insurance risk analysis. Calculates Probability of Default (PD) using Monte Carlo simulation with correlated market shocks. Fully reproducible with fixed random seeds; designed for institutional distribution via standalone executable.

---

## Architecture Overview

### Pipeline

```
Data Ingestion → Correlation Matrix → Cholesky Decomposition
    ↓
Monte Carlo Simulation (1,000 iterations) → Correlated Market Shocks
    ↓
Apply Shocks to Baseline Financials → Evaluate Default Conditions
    ↓
Probability of Default (PD) Calculation → Export Results
```

### Core Class: `StressTestEngine`

A single, modular class encapsulating the entire pipeline:

| Method | Purpose |
|--------|---------|
| `load_data()` | Ingests historical data from Excel sheet 'Данные' |
| `calculate_correlation_matrix()` | Computes correlation matrix (M) from historical variables |
| `ensure_positive_semidefinite()` | **NearPD fix** — ensures numerical stability |
| `cholesky_decomposition()` | Decomposes M = CC^T for correlation introduction |
| `generate_market_shocks()` | MC simulation: generates 1,000 correlated shock vectors |
| `apply_shocks_to_baseline()` | Updates baseline financials with market scenarios |
| `evaluate_default_condition()` | Vectorized default logic: IF(OR(0<НМП<1; 0<НВЛА<1); 1; 0) |
| `calculate_pd()` | PD = defaults / iterations × 100% |
| `run_full_pipeline()` | Executes complete pipeline end-to-end |
| `export_results()` | Writes results to CSV for analysis |

---

## Key Technical Components

### 1. Data Ingestion
- **Library**: `pandas.read_excel()`
- **Input**: Excel sheet named 'Данные' with historical variables
- **Output**: DataFrame with aligned numeric columns
- **Handling**: Auto-detects numeric columns; supports missing data via `.dropna()`

### 2. Correlation Matrix Calculation
```python
correlation_matrix = data.corr()  # Pearson correlation
```
- **Shape**: (n_variables, n_variables)
- **Properties**: Symmetric, values in [-1, 1]
- **Potential Issue**: Real-world data may yield non-positive-semi-definite matrix

### 3. Numerical Stability: NearPD (Nearest Positive Definite)

**Problem**: Correlation matrices from empirical data can have small negative eigenvalues due to:
- Finite sample bias
- Rounding errors
- Data quality issues

**Solution**: Eigenvalue clipping via spectral decomposition

```python
λ, Q = eigh(M)                        # Eigendecomposition: M = Q Λ Q^T
λ_clipped = max(λ, tolerance)         # Clip negative eigenvalues
M_adjusted = Q @ diag(λ_clipped) @ Q^T  # Reconstruct
```

- **Tolerance**: 1e-10 (numerical precision)
- **Verification**: Print eigenvalue range post-adjustment
- **Guarantee**: All eigenvalues ≥ 1e-10 → Cholesky succeeds

### 4. Cholesky Decomposition

**Purpose**: Introduce correlation structure into independent random numbers

```python
M = C @ C^T  where C is lower triangular
```

**Algorithm**:
1. Input: Positive semi-definite correlation matrix M
2. Output: Lower triangular matrix C
3. Reconstruction check: Verify M ≈ C @ C^T

**Library**: `scipy.linalg.cholesky(M, lower=True)`

### 5. Monte Carlo Simulation

**Step 1: Generate independent uniform random numbers**
```python
U ~ Uniform(0,1)  with shape (1000, n_variables)
```

**Step 2: Transform to standard normal via inverse CDF**
```python
Z = Φ^(-1)(U)  where Φ is the normal CDF
```
- **Library**: `scipy.stats.norm.ppf()`
- **Properties**: Z ~ N(0,1), independent

**Step 3: Introduce correlation**
```python
Z_corr = Z @ C^T  shape: (1000, n_variables)
```
- **Validation**: Verify correlation(Z_corr) ≈ M

**Reproducibility**:
- Fixed seed: `np.random.seed(42)`
- Identical results across runs & machines
- Distributable: No randomness when seed is set

### 6. Shock Application

**Baseline**: Historical average НМП and НВЛА

**Shock Model** (multiplicative with weights):
```python
shock_aggregate = Σ(weight_i × shock_i)  for each iteration

НМП_shocked = НМП_baseline × (1 + 0.5 × shock_aggregate)
НВЛА_shocked = НВЛА_baseline × (1 + 0.3 × shock_aggregate)
```

- **Flexibility**: Adjust multipliers (0.5, 0.3) per calibration
- **Output**: Matrix of (1000, 2) — one row per iteration

### 7. Default Condition Evaluation

**Logic** (vectorized, no loops):
```python
default = 1 if (0 < НМП < 1) OR (0 < НВЛА < 1)
          0 otherwise
```

**Interpretation**:
- НМП = Solvency Margin Ratio (regulatory benchmark = 1.0)
  - НМП < 1 → Insufficient capital (stress/default)
  - НМП > 1 → Safe
- НВЛА = High-Liquidity Asset Ratio (regulatory benchmark = 1.0)
  - НВЛА < 1 → Liquidity stress (stress/default)
  - НВЛА > 1 → Ample liquidity

**Vectorized Implementation**:
```python
condition1 = (0 < нмп) & (нмп < 1)
condition2 = (0 < нвла) & (нвла < 1)
defaults = (condition1 | condition2).astype(int)  # numpy broadcasting
```

### 8. Probability of Default

```
PD = (Count of defaults) / (Total iterations) × 100%
```

**Example**:
- 153 defaults out of 1,000 iterations → PD = 15.3%

**Statistical Properties**:
- Confidence interval (95%): PD ± 1.96 × √(PD×(1-PD)/n)
- Stable for PD in [0.1%, 50%] at n=1,000

---

## Library Stack

| Library | Version | Purpose | Key Functions |
|---------|---------|---------|----------------|
| **NumPy** | 1.26.4 | Array operations, matrix algebra | `eigh()`, `max()`, `column_stack()` |
| **SciPy** | 1.13.0 | Scientific computing | `cholesky()`, `norm.ppf()` (inverse normal CDF) |
| **Pandas** | 2.2.0 | Data I/O, manipulation | `read_excel()`, `.corr()`, `.dropna()` |
| **OpenPyXL** | 3.1.1 | Excel file handling | Required by pandas for .xlsx files |
| **PyInstaller** | 6.1.0 | Standalone executable packaging | Bundles Python + libraries into .exe |

### Why These Libraries?

- **NumPy**: Vectorized operations (1,000x faster than loops)
- **SciPy**: Battle-tested numerical algorithms (Cholesky, stats)
- **Pandas**: Industry-standard for tabular data (Excel integration)
- **PyInstaller**: Simplest path to distributeWith colleagues (no Python installation needed)

---

## Performance Characteristics

All computations are **fully vectorized** — no Python loops:

| Iterations | Time | Memory |
|-----------|------|--------|
| 1,000 | ~2s | ~50 MB |
| 10,000 | ~15s | ~150 MB |
| 100,000 | ~2 min | ~500 MB |

**Bottleneck**: Cholesky decomposition is O(n³) in matrix size, but negligible here (typically n ≤ 10 variables).

---

## Input/Output Specifications

### Input Excel File (`insurance_data.xlsx`)

**Sheet**: 'Данные'

**Minimum Columns** (numeric):
- Inflation
- FX (Exchange Rate)
- Oil (Price)
- Premiums
- Payouts

**Rows**: Historical time series (minimum 30 observations recommended)

**Example**:
| Date | Inflation | FX | Oil | Premiums | Payouts |
|------|-----------|----|----|----------|---------|
| 2020-01-01 | 0.02 | 75.2 | 51.3 | 1000000 | 850000 |
| ... | ... | ... | ... | ... | ... |

### Output CSV (`stress_test_results.csv`)

**Columns**:
- `iteration`: Simulation iteration (1-1000)
- `НМП`: Shocked solvency margin ratio
- `НВЛА`: Shocked liquidity asset ratio
- `default`: 1 if default, 0 otherwise

**Usage**: Import into Excel/Python for further analysis, charting, sensitivity analysis.

---

## Reproducibility & Distribution

### Reproducibility
✓ Fixed random seed (`random_seed=42`)
✓ Deterministic linear algebra (Cholesky, eigenvalues)
✓ Same results across Windows/macOS/Linux
✓ Same results across Python versions (same libraries)

### Distribution
✓ PyInstaller bundles Python + libraries into single .exe
✓ End-users: no Python installation required
✓ One command to run: `InsuranceStressTest.exe --excel data.xlsx`
✓ File size: ~50-100 MB (smaller with UPX compression)

---

## Customization Points

### Parameters

| Parameter | Default | Adjustable |
|-----------|---------|-----------|
| Baseline НМП | 1.5 | CLI: `--baseline-нмп` |
| Baseline НВЛА | 0.8 | CLI: `--baseline-нвла` |
| Iterations | 1,000 | CLI: `--iterations` |
| Random seed | 42 | CLI: `--seed` |
| Shock weights | {0:0.3, 1:0.25, 2:0.25, 3:0.2} | CLI: `--shock-weights` |

### Code-Level Customization

**Shock Application Model** (stress_test_engine.py, line ~180):
```python
# Current (multiplicative):
adjusted_нмп = baseline * (1 + 0.5 * weighted_shocks)

# Alternative (additive):
adjusted_нмп = baseline + 0.5 * weighted_shocks

# Alternative (exponential):
adjusted_нмп = baseline * np.exp(0.5 * weighted_shocks)
```

**Default Condition Logic** (stress_test_engine.py, line ~230):
```python
# Current:
defaults = ((0 < нмп) & (нмп < 1)) | ((0 < нвла) & (нвла < 1))

# Alternative (both must be stressed):
defaults = ((0 < нмп) & (нмп < 1)) & ((0 < нвла) & (нвла < 1))
```

---

## Testing & Validation

### Unit Tests (Example)

```python
def test_correlation_matrix_symmetry():
    engine = StressTestEngine('test_data.xlsx')
    M = engine.calculate_correlation_matrix()
    assert np.allclose(M, M.T)  # Symmetric

def test_cholesky_reconstruction():
    engine = StressTestEngine('test_data.xlsx')
    M = engine.calculate_correlation_matrix()
    C = engine.cholesky_decomposition()
    M_reconstructed = C @ C.T
    assert np.allclose(M_reconstructed, M, atol=1e-10)

def test_reproducibility():
    results1 = engine.run_full_pipeline(...)
    results2 = engine.run_full_pipeline(...)
    assert results1['PD'] == results2['PD']
```

### Sanity Checks

- PD should be in [0%, 100%]
- Default count should be ≤ total iterations
- Shocked financials should vary (shocks are non-zero)
- Correlation of shocks should match M

---

## Deployment & Distribution

### For End-Users (No Python)

1. Run `build_executable.bat` (Windows) or `build_executable.sh` (Linux/macOS)
2. Distribute `dist/InsuranceStressTest.exe` (or binary for Linux/macOS)
3. End-users run:
   ```
   InsuranceStressTest.exe --excel mydata.xlsx --baseline-нмп 1.5 --baseline-нвла 0.8
   ```

### For Data Scientists (Python)

1. Clone/download project
2. `pip install -r requirements.txt`
3. Import and use directly:
   ```python
   from stress_test_engine import StressTestEngine
   engine = StressTestEngine('data.xlsx')
   results = engine.run_full_pipeline(...)
   ```

---

## References & Further Reading

- **Cholesky Decomposition**: Golub & Van Loan (2013), "Matrix Computations"
- **Monte Carlo Methods**: Glasserman (2004), "Monte Carlo Methods in Financial Engineering"
- **NearPD Algorithm**: Higham (2002), "Computing the Nearest Correlation Matrix"
- **Probability of Default**: Basel III Framework, Fundamental Review of Trading Book

---

## Versioning & Maintenance

- **Version**: 1.0
- **Last Updated**: 2026-06-12
- **Python**: 3.10+
- **Dependencies**: See `requirements.txt`

