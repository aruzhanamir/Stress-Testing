# Quick Start Guide - Insurance Stress-Testing Engine

## 5-Minute Setup

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Extract Your Excel Data
Your Excel file is `Модель макростресс-тестирования 01.01.2026.xlsm`

Run the data adapter to extract macro data:
```bash
py excel_data_adapter.py
```

This creates: `macro_data_for_stress_test.csv`

### Step 3: Run Stress Test
```bash
py stress_test_cli.py --excel macro_data_for_stress_test.csv
```

### Step 4: Check Results
Open `stress_test_results.csv` — your Probability of Default is printed to console.

---

## Common Use Cases

### Use Case 1: Test Default КОС (Non-Life Insurance)
```bash
python stress_test_cli.py \
  --excel macro_data_for_stress_test.csv \
  --baseline-нмп 5.76 \
  --baseline-нвла 2.36 \
  --iterations 1000 \
  --output results_КОС.csv
```

### Use Case 2: Test Default КСЖ (Life Insurance)
```bash
python stress_test_cli.py \
  --excel macro_data_for_stress_test.csv \
  --baseline-нмп 7.28 \
  --baseline-нвла 3.61 \
  --iterations 1000 \
  --output results_КСЖ.csv
```

### Use Case 3: Higher Iterations (More Accurate)
```bash
python stress_test_cli.py \
  --excel macro_data_for_stress_test.csv \
  --baseline-нмп 5.8 \
  --baseline-нвла 2.9 \
  --iterations 10000 \
  --output results_10K.csv
```

### Use Case 4: Custom Shock Weights
```bash
python stress_test_cli.py \
  --excel macro_data_for_stress_test.csv \
  --baseline-нмп 5.8 \
  --baseline-нвла 2.9 \
  --shock-weights 0.4,0.2,0.2,0.1,0.05,0.05 \
  --output results_custom.csv
```

---

## Understanding the Output

### Console Output
```
Probability of Default (PD): 1.70%
Number of Defaults: 17/1000
Results saved to: stress_test_results_DEMO.csv
```

**Interpretation**:
- **PD = 1.70%**: 1.7% probability the entity defaults within the stress scenarios
- **17 defaults**: Out of 1,000 Monte Carlo iterations, 17 hit the default condition
- **Default condition**: НМП < 1.0 OR НВЛА < 1.0 (breach of regulatory minimums)

### Results CSV Columns
- **iteration**: MC iteration number (1-1000)
- **НМП**: Shocked Solvency Margin Ratio
- **НВЛА**: Shocked Liquidity Ratio
- **default**: 1 if defaulted, 0 if survived

---

## Baseline Values Reference

From your Excel file (macro data as of 2026-01-01):

| Entity | НМП (Latest) | НВЛА (Latest) |
|--------|-------------|---------------|
| **Overall НМП/НВЛА** | 3.876 | 2.13 |
| **КОС (Non-Life)** | Variable | Variable |
| **КСЖ (Life)** | Variable | Variable |

To find correct baseline values for a specific entity:
1. Open the Excel file
2. Go to the entity's stochastic sheet (e.g., "StochasticNonLife")
3. Find the latest quarter's НМП and НВЛА rows
4. Use those values in `--baseline-нмп` and `--baseline-нвла`

---

## Interpreting PD Results

| PD Range | Interpretation |
|----------|-----------------|
| 0-1% | Very low stress, healthy buffer |
| 1-5% | Low-moderate stress, acceptable |
| 5-15% | Moderate stress, monitor closely |
| 15-30% | High stress, consider interventions |
| 30%+ | Very high stress, urgent action needed |

**Remember**: These are *hypothetical* stress scenarios, not predictions. A 5% PD means 5% of adverse scenarios hit the default threshold, not that there's a 5% chance of actual default.

---

## Next Steps

### Advanced Usage
- **Python API**: See `stress_test_engine.py` for advanced customization
- **Custom shock model**: Edit `apply_shocks_to_baseline()` method
- **Custom default logic**: Edit `evaluate_default_condition()` method
- **Data validation**: Run `python3 -c "import pandas as pd; df=pd.read_csv('macro_data_for_stress_test.csv'); print(df.describe())"`

### Build Standalone .exe (Windows)
```bash
build_executable.bat
```
Then distribute `dist\InsuranceStressTest.exe` to colleagues.

### Deep Documentation
- **TECHNICAL_DOCUMENTATION.md** — Math, algorithms, libraries
- **VS_CODE_SETUP.md** — Development environment
- **SAMPLE_DATA_STRUCTURE.md** — Data format details
- **NOTION_REFERENCE.md** — Copy-paste reference card

---

## Troubleshooting

### "File not found"
```bash
# Make sure you're in the project directory
cd "/Users/aru/Desktop/stress- testing ver 1"
python stress_test_cli.py --excel macro_data_for_stress_test.csv
```

### "ModuleNotFoundError"
```bash
# Install dependencies
pip install -r requirements.txt
```

### Different PD from Excel?
1. Check baseline values (--baseline-нмп, --baseline-нвла)
2. Check iterations (--iterations)
3. Check shock weights (--shock-weights)
4. Review TECHNICAL_DOCUMENTATION.md for logic details

### Need help with baseline values?
Open the original Excel file and check:
- Sheet "StochasticNonLife" (КОС) → rows with НМП, НВЛА
- Sheet "StochasticLife" (КСЖ) → rows with НМП, НВЛА
- Use the latest quarter's values

---

## Key Files at a Glance

| File | Purpose | When to Use |
|------|---------|-----------|
| `stress_test_cli.py` | Run stress tests | Always for daily use |
| `excel_data_adapter.py` | Extract macro data | When you get updated Excel |
| `stress_test_engine.py` | Core engine | Python API, advanced customization |
| `macro_data_for_stress_test.csv` | Extracted data | Input to stress_test_cli.py |
| `stress_test_results_*.csv` | Output results | Analyze, chart, report |

---

## Example Workflow (Day 1)

```bash
# 1. Extract macro data from your Excel file
python excel_data_adapter.py

# 2. Run stress test with baseline values
python stress_test_cli.py \
  --excel macro_data_for_stress_test.csv \
  --baseline-нмп 5.8 \
  --baseline-нвла 2.9 \
  --output my_stress_test.csv

# 3. Check results
cat my_stress_test.csv | head -10

# 4. Sensitivity test: try different baselines
python stress_test_cli.py \
  --excel macro_data_for_stress_test.csv \
  --baseline-нмп 7.0 \
  --baseline-нвла 3.5 \
  --output my_stress_test_scenario2.csv

# 5. Compare PD across scenarios
```

---

## Command Reference

```bash
# Basic (uses defaults)
python stress_test_cli.py --excel data.xlsx

# Full parameters
python stress_test_cli.py \
  --excel data.xlsx \
  --sheet 'Данные' \
  --baseline-нмп 5.8 \
  --baseline-нвла 2.9 \
  --iterations 1000 \
  --seed 42 \
  --output results.csv \
  --shock-weights 0.3,0.25,0.25,0.2 \
  --variables Inflation,FX,Oil,Premiums

# Help
python stress_test_cli.py --help
```

---

## Support

For more information, see:
- `README.md` — Full project overview
- `TECHNICAL_DOCUMENTATION.md` — Deep technical details
- `NOTION_REFERENCE.md` — Quick reference (copy-paste ready)
- `VS_CODE_SETUP.md` — Development environment setup

Good luck! 🎯
