# VS Code Project Setup Guide

## Project Structure

```
stress-testing-ver-1/
├── excel_replica_engine.py         # Core engine (main class)
├── requirements.txt                # Python dependencies
├── pyinstaller_config.spec         # PyInstaller configuration
├── build_executable.bat            # Windows build script
├── build_executable.sh             # macOS/Linux build script
├── .vscode/
│   ├── settings.json               # VS Code workspace settings
│   ├── launch.json                 # Debugging configuration
│   └── extensions.json             # Recommended extensions
├── data/
│   └── Модель макростресс-тестирования 01.01.2026.xlsm         # Input data (your Excel file)
├── results/
│   └── риск_профиль.csv             # Output results (auto-generated)
|   └──`fresh_simulation.csv`        # Результаты свежего прогона на 10 000 итераций 
|   └──`VALIDATION_NOTES.md`         # Методология и результаты валидации — «паспорт модели»
|   └── validation_report.csv        # Сверка Python с Excel по всем 27 моделям и всем этапам расчёта
└── README.md                        # Project documentation

```

## Step 1: Install VS Code Extensions

1. **Python** - ms-python.python
2. **Pylance** - ms-python.vscode-pylance
3. **Python Debugger** - ms-python.debugpy

Extensions > Search for each name > Install

## Step 2: Create Virtual Environment

Open integrated terminal in VS Code (`Ctrl+` or `⌘+`):

```bash
# macOS/Linux
python3 -m venv venv
source venv/bin/activate

# Windows (Command Prompt)
python -m venv venv
venv\Scripts\activate.bat

# Windows (PowerShell)
python -m venv venv
venv\Scripts\Activate.ps1
```

## Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 4: Configure VS Code

### .vscode/settings.json

```json
{
  "python.defaultInterpreterPath": "${workspaceFolder}/venv/bin/python",
  "python.linting.enabled": true,
  "python.linting.pylintEnabled": true,
  "python.formatting.provider": "black",
  "editor.formatOnSave": true,
  "editor.rulers": [88, 120],
  "[python]": {
    "editor.defaultFormatter": "ms-python.python",
    "editor.formatOnSave": true,
    "editor.codeActionsOnSave": {
      "source.organizeImports": "explicit"
    }
  }
}
```

### .vscode/launch.json

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Python: Stress Test",
      "type": "python",
      "request": "launch",
      "program": "${workspaceFolder}/stress_test_cli.py",
      "console": "integratedTerminal",
      "justMyCode": true,
      "args": [
        "--excel",
        "data/insurance_data.xlsx",
        "--baseline-нмп",
        "1.5",
        "--baseline-нвла",
        "0.8"
      ]
    },
    {
      "name": "Python: Current File",
      "type": "python",
      "request": "launch",
      "program": "${file}",
      "console": "integratedTerminal",
      "justMyCode": true
    }
  ]
}
```

## Step 5: Test Installation

```bash
python stress_test_cli.py --help
```

Expected output: Help message with all available arguments.

## Running the Stress Test

### Option A: From Command Line

```bash
python stress_test_cli.py \
  --excel data/insurance_data.xlsx \
  --baseline-нмп 1.5 \
  --baseline-нвла 0.8 \
  --iterations 1000 \
  --output results/stress_test_results.csv
```

### Option B: Debug in VS Code

1. Open `stress_test_cli.py`
2. Press `F5` to start debugging
3. View output in Debug Console

### Option C: Python Interactive

```python
from stress_test_engine import StressTestEngine

engine = StressTestEngine(
    excel_path='data/insurance_data.xlsx',
    num_iterations=1000,
    random_seed=42
)

results = engine.run_full_pipeline(
    baseline_financials={'НМП': 1.5, 'НВЛА': 0.8}
)

print(f"PD: {results['PD']:.2f}%")
```

## Build Standalone Executable

### Windows

Double-click `build_executable.bat` or run in terminal:

```cmd
build_executable.bat
```

Executable created: `dist\InsuranceStressTest.exe`

### macOS/Linux

Make script executable:

```bash
chmod +x build_executable.sh
./build_executable.sh
```

Executable created: `dist/InsuranceStressTest`

## Troubleshooting

### Import Error: pandas, numpy, scipy not found

```bash
# Ensure virtual environment is activated
pip install -r requirements.txt
```

### Excel file not found

Place your Excel file in the `data/` directory and reference it as:

```bash
--excel data/insurance_data.xlsx
```

### "python is not recognized" (Windows)

Ensure Python is installed from python.org with **"Add Python to PATH"** checkbox enabled.

### Build fails: "No module named PyInstaller"

```bash
pip install pyinstaller==6.1.0
```

## Performance Notes

- **1,000 iterations**: ~2-3 seconds
- **10,000 iterations**: ~15-20 seconds
- **100,000 iterations**: ~2-3 minutes

All computations are **vectorized** (no Python loops) for maximum performance.

## Next Steps

1. Place your Excel file in `data/` directory
2. Update column names in `stress_test_engine.py` if needed
3. Adjust baseline values and shock weights for your entity
4. Run the CLI or build the executable for distribution
