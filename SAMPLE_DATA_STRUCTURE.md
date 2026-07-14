# Sample Data Structure for Insurance Stress-Testing Engine

## Expected Excel File Format

### File Details
- **Format**: .xlsm (Excel 2010+)
- **Sheet Name**: 'Данные' (Data)
- **Required Columns**: Numeric time series data
- **Minimum Rows**: 30 observations (more is better)
- **Data Type**: Floating point numbers (not text)

---

## Column Specifications

### Recommended Columns (Minimum Set)

| Column Name | Description | Unit | Range | Example |
|------------|-------------|------|-------|---------|
| **Inflation** | Year-over-year inflation rate | % or decimal | 0.01–0.05 | 0.023 (2.3%) |
| **FX** | Exchange rate (domestic/USD or local) | rate | 70–150 | 85.5 |
| **Oil** | Oil price (Brent or WTI) | USD/barrel | 40–150 | 62.3 |
| **Premiums** | Total insurance premiums collected | Currency unit | 500K–10M | 2500000 |
| **Payouts** | Total insurance payouts | Currency unit | 400K–8M | 1800000 |

### Additional Columns (Optional but Recommended)

| Column Name | Description | Use Case |
|------------|-------------|----------|
| **Date** | Observation date (YYYY-MM-DD) | Time series tracking, validation |
| **GDP** | Gross domestic product growth | Economic context |
| **InterestRate** | Central bank rate or average borrowing rate | Financial stress indicator |
| **Unemployment** | Unemployment rate | Economic cycle indicator |
| **CreditSpread** | Corporate bond spread | Credit market stress |
| **VolatilityIndex** | Market volatility (VIX equivalent) | Market turbulence |

---

## Sample Data (Excel Sheet 'Данные')

### Format 1: Date-indexed (Recommended)

| Date | Inflation | FX | Oil | Premiums | Payouts | GDP |
|------|-----------|----|----|----------|---------|-----|
| 2020-01-01 | 0.023 | 84.5 | 51.3 | 2500000 | 1800000 | 0.024 |
| 2020-02-01 | 0.024 | 85.2 | 48.1 | 2600000 | 1750000 | 0.022 |
| 2020-03-01 | 0.022 | 82.1 | 32.2 | 2300000 | 2100000 | -0.058 |
| 2020-04-01 | 0.021 | 80.5 | 21.5 | 2100000 | 1900000 | -0.094 |
| ... | ... | ... | ... | ... | ... | ... |
| 2025-11-01 | 0.032 | 95.3 | 78.5 | 3200000 | 2500000 | 0.031 |
| 2025-12-01 | 0.033 | 97.2 | 82.3 | 3300000 | 2600000 | 0.028 |

**Total Rows**: 72 months (6 years) minimum; 120+ rows recommended.

### Format 2: Index-only (If Date unavailable)

| Inflation | FX | Oil | Premiums | Payouts |
|-----------|----|----|----------|---------|
| 0.023 | 84.5 | 51.3 | 2500000 | 1800000 |
| 0.024 | 85.2 | 48.1 | 2600000 | 1750000 |
| 0.022 | 82.1 | 32.2 | 2300000 | 2100000 |
| ... | ... | ... | ... | ... |

---

## Data Preparation Checklist

### ✓ Data Quality

- [ ] **No missing values** in numeric columns
  - If missing, use forward-fill or interpolation
  - Example: `df.fillna(method='ffill')`
  
- [ ] **No text, symbols, or special characters**
  - Use numeric values only (e.g., 0.023, not "2.3%")
  
- [ ] **Consistent units across rows**
  - FX: always domestic/USD (not mixed)
  - Inflation: consistent decimal format (0.023 vs 2.3)
  - Premiums/Payouts: same currency throughout

- [ ] **Numeric data type (not text)**
  - Excel format: Number, not Text
  - Check: Values right-aligned (not left)

### ✓ Time Series Properties

- [ ] **Sufficient observations** (minimum 30, ideally 60+)
  - More data = more stable correlation matrix
  
- [ ] **Consistent frequency** (monthly, quarterly, annual)
  - Do not mix frequencies in same sheet
  
- [ ] **No duplicates or reversed rows**
  - Data should be in chronological order

### ✓ Statistical Validation

- [ ] **No extreme outliers** (>10σ from mean)
  - Example: Oil price = 999 instead of 50
  - Check with: min, max, mean, std
  
- [ ] **Reasonable ranges**
  - Inflation: typically 0.01–0.10 (1%–10%)
  - Oil: typically 20–150 (USD/barrel)
  - Premiums/Payouts: positive, Premiums > Payouts

---

## How the Engine Uses Your Data

### 1. Data Ingestion
```python
data = pd.read_excel('insurance_data.xlsx', sheet_name='Данные')
# Selects all numeric columns automatically
# Ignores Date column (non-numeric)
```

### 2. Correlation Calculation
```python
# Computes Pearson correlation between ALL numeric columns
# Example for 5-variable case: 5×5 symmetric matrix
```

### 3. Monte Carlo Shocks
- **Shocks are applied as weighted sums** of correlated random variables
- **Shock weights** default to: {0: 0.3, 1: 0.25, 2: 0.25, 3: 0.2}
  - Position 0 → Inflation weight: 0.3
  - Position 1 → FX weight: 0.25
  - Position 2 → Oil weight: 0.25
  - Position 3 → Premiums weight: 0.2
  - Position 4 (if exists) → Payouts weight: remainder

### 4. Financial Adjustments
```python
# Baseline НМП (e.g., 1.5) is shocked by weighted macro shocks:
НМП_shocked = НМП_baseline × (1 + 0.5 × aggregate_shock)

# Baseline НВЛА (e.g., 0.8) is shocked similarly:
НВЛА_shocked = НВЛА_baseline × (1 + 0.3 × aggregate_shock)
```

---

## Example: Currency & Units

### Scenario 1: Rubles (RUB)
| Column | Value | Interpretation |
|--------|-------|-----------------|
| FX | 85.5 | 1 USD = 85.5 RUB |
| Premiums | 2,500,000 | 2.5M RUB |
| Payouts | 1,800,000 | 1.8M RUB |

### Scenario 2: US Entity (USD)
| Column | Value | Interpretation |
|--------|-------|-----------------|
| FX | 1.0 | Base currency (USD) |
| Inflation | 0.023 | 2.3% YoY |
| Premiums | 50,000,000 | $50M |
| Payouts | 35,000,000 | $35M |

**⚠️ Important**: Column units must be **consistent within each column** but can differ across columns.

---

## Common Data Issues & Fixes

### Issue 1: Missing Values
**Problem**: Some cells have no data
```
Inflation: 0.023, 0.024, [blank], 0.021
```
**Fix**: Use forward-fill or interpolate
```python
df['Inflation'] = df['Inflation'].fillna(method='ffill')
```

### Issue 2: Text Values
**Problem**: Values stored as text (not numbers)
```
Oil: "51.3", "48.1", "32.2"  ← Text (left-aligned)
```
**Fix**: Convert to numeric
```python
df['Oil'] = pd.to_numeric(df['Oil'], errors='coerce')
```

### Issue 3: Percentage Format
**Problem**: Inflation stored as 2.3 (%) instead of 0.023
```
Inflation: 2.3, 2.4, 2.2  ← Should be 0.023, 0.024, 0.022
```
**Fix**: Divide by 100
```python
df['Inflation'] = df['Inflation'] / 100
```

### Issue 4: Currency Symbols or Commas
**Problem**: Premiums stored as "2,500,000" or "$2.5M"
```
Premiums: "2,500,000", "2,600,000"
```
**Fix**: Remove symbols and convert
```python
df['Premiums'] = df['Premiums'].str.replace(',', '').astype(float)
```

### Issue 5: Different Sheet Name
**Problem**: Data is in 'Data' instead of 'Данные'
**Fix**: Use CLI parameter
```bash
python stress_test_cli.py --excel data.xlsx --sheet 'Data'
```

---

## Data Validation Script (Python)

Run this before stress testing to ensure data quality:

```python
import pandas as pd
import numpy as np

# Load data
df = pd.read_excel('insurance_data.xlsx', sheet_name='Данные')

print("=" * 60)
print("DATA VALIDATION REPORT")
print("=" * 60)

# 1. Shape
print(f"\n✓ Rows: {len(df)}, Columns: {len(df.columns)}")

# 2. Column names
print(f"✓ Columns: {list(df.columns)}")

# 3. Data types
print(f"\n✓ Data Types:")
print(df.dtypes)

# 4. Missing values
print(f"\n✓ Missing Values:")
print(df.isnull().sum())

# 5. Summary statistics
print(f"\n✓ Summary Statistics:")
print(df.describe())

# 6. Correlation matrix
print(f"\n✓ Correlation Matrix:")
print(df.corr())

# 7. Check for extreme outliers (>10σ)
print(f"\n✓ Outlier Check (>10σ):")
for col in df.select_dtypes(include=[np.number]).columns:
    mean, std = df[col].mean(), df[col].std()
    outliers = df[(df[col] > mean + 10*std) | (df[col] < mean - 10*std)]
    if len(outliers) > 0:
        print(f"  ⚠ {col}: {len(outliers)} outliers found")
    else:
        print(f"  ✓ {col}: No extreme outliers")

# 8. Check consistency
print(f"\n✓ Consistency Checks:")
if 'Premiums' in df.columns and 'Payouts' in df.columns:
    if (df['Premiums'] > df['Payouts']).all():
        print(f"  ✓ Premiums > Payouts (always)")
    else:
        print(f"  ⚠ Some rows have Payouts > Premiums")

print("\n" + "=" * 60)
print("READY FOR STRESS TESTING" if df.isnull().sum().sum() == 0 else "FIX ISSUES FIRST")
print("=" * 60)
```

---

## Next Steps

1. **Prepare your Excel file** with the structure above
2. **Save as `.xlsx`** (Excel 2010+ format)
3. **Name the sheet** 'Данные' (Data)
4. **Run validation** script to check data quality
5. **Place in project directory** or in `data/` subdirectory
6. **Run the engine**:
   ```bash
   python stress_test_cli.py --excel data.xlsx
   ```

---

## Support

If your data structure differs from the above:
1. **Review TECHNICAL_DOCUMENTATION.md** for customization options
2. **Adjust column names** in `stress_test_engine.py` if needed
3. **Modify shock weights** via CLI if impact changes
4. **Contact** the quantitative risk team for non-standard scenarios
