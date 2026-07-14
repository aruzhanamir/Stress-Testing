"""
Excel Data Adapter for Insurance Stress-Testing Engine
Extracts macro-economic data from the specific Excel structure:
'Модель макростресс-тестирования 01.01.2026.xlsm'

This adapter transforms the Excel data into a format compatible with StressTestEngine.
"""

import pandas as pd
import numpy as np
from typing import Dict, Tuple
import warnings

warnings.filterwarnings('ignore')


class ExcelDataAdapter:
    """
    Adapter for the insurance model Excel file structure.

    sheet structure (Данные):
    - Row 2: Dates (Q1 2018 to present)
    - Row 3: GDP, mln.tenge
    - Row 4: Inflation (%)
    - Row 5: Exchange KZT/USD
    - Row 6: Index KASE
    - Row 7: Brent oil price
    - Row 9: Insurance premiums (КОС aggregated)
    - Row 10: Insurance payouts (КОС aggregated)
    - Row 11: Assets (КОС aggregated)
    - Row 12: Reserves (КОС aggregated)
    - Row 13: Equity Capital (Собственный капитал) (КОС aggregated)
    - Row 14: Undistributed Income (Нераспределенный доход) (КОС aggregated)
    - Row 15: НМП (Solvency Margin Ratio) (КОС aggregated)
    - Row 16: НВЛА (High-Liquidity Asset Ratio) (КОС aggregated)
    - Row 18: Insurance premiums (КСЖ aggregated)
    - Row 19: Insurance payouts (КСЖ aggregated)
    - Row 20: Assets (КСЖ aggregated)
    - Row 21: Reserves (КСЖ aggregated)
    - Row 22: Equity Capital (Собственный капитал) (КСЖ aggregated
    - Row 23: Undistributed Income (Нераспределенный доход) (КСЖ aggregated)
    - Row 24: НМП (Solvency Margin Ratio) (КСЖ aggregated)
    - Row 25: НВЛА (High-Liquidity Asset Ratio) (КСЖ aggregated)
    """

    def __init__(self, excel_path: str):
        """
        Initialize adapter with Excel file path.

        Args:
            excel_path: Path to the Excel file
        """
        self.excel_path = excel_path
        self.raw_data = None
        self.macro_data = None
        self.entity_data = {}

    def load_macro_data(self) -> pd.DataFrame:
        """
        Extract macro-economic data from 'Данные' sheet.

        Returns:
            DataFrame with columns: Date, Inflation, FX, KASE, Oil, Premiums, Payouts
        """
        # Read raw data without headers
        raw = pd.read_excel(self.excel_path, sheet_name='Данные', header=None)

        # Extract dates from row 1 (0-indexed)
        dates_row = raw.iloc[1, 3:].values
        dates = pd.to_datetime([d for d in dates_row if pd.notna(d)])

        # Extract macro variables
        # Row 2: GDP
        gdp_row = raw.iloc[2, 3:]
        gdp = pd.to_numeric(gdp_row, errors='coerce').values[:len(dates)]

        # Row 3: Inflation (%)
        inflation_row = raw.iloc[3, 3:]
        inflation = pd.to_numeric(inflation_row, errors='coerce').values[:len(dates)]

        # Row 4: Exchange KZT/USD
        fx_row = raw.iloc[4, 3:]
        fx = pd.to_numeric(fx_row, errors='coerce').values[:len(dates)]

        # Row 5: Index KASE
        kase_row = raw.iloc[5, 3:]
        kase = pd.to_numeric(kase_row, errors='coerce').values[:len(dates)]

        # Row 6: Brent oil price
        oil_row = raw.iloc[6, 3:]
        oil = pd.to_numeric(oil_row, errors='coerce').values[:len(dates)]

        # Row 8: Insurance premiums (КОС aggregated)
        premiums_row = raw.iloc[8, 3:]
        premiums = pd.to_numeric(premiums_row, errors='coerce').values[:len(dates)]

        # Row 9: Insurance payouts (КОС aggregated)
        payouts_row = raw.iloc[9, 3:]
        payouts = pd.to_numeric(payouts_row, errors='coerce').values[:len(dates)]

        # Row 10: Assets (КОС aggregated) - not used in correlation but can be included if needed

        # Row 14: НМП (Solvency Margin Ratio)
        hmp_row = raw.iloc[14, 3:]
        hmp = pd.to_numeric(hmp_row, errors='coerce').values[:len(dates)]

        # Row 15: НВЛА (High-Liquidity Asset Ratio)
        hvla_row = raw.iloc[15, 3:]
        hvla = pd.to_numeric(hvla_row, errors='coerce').values[:len(dates)]

        # Create DataFrame
        self.macro_data = pd.DataFrame({
            'Date': dates,
            'Inflation': inflation,
            'FX': fx,
            'KASE': kase,
            'Oil': oil,
            'Premiums': premiums,
            'Payouts': payouts,
            'НМП': hmp,
            'НВЛА': hvla
        })

        # Remove NaN rows
        self.macro_data = self.macro_data.dropna()

        print(f"✓ Loaded macro data: {len(self.macro_data)} observations")
        print(f"✓ Date range: {self.macro_data['Date'].min()} to {self.macro_data['Date'].max()}")
        print(f"✓ Variables: {list(self.macro_data.columns[1:])}\n")

        return self.macro_data

    def extract_entity_data(self, entity_name: str, sheet_name: str) -> Dict:
        """
        Extract baseline financial metrics for a specific insurance entity.

        Args:
            entity_name: Name of the entity (e.g., 'КСЖ Халык', 'КОС Евразия')
            sheet_name: Sheet name containing the entity data

        Returns:
            Dict with 'НМП' and 'НВЛА' baseline values
        """
        try:
            df = pd.read_excel(self.excel_path, sheet_name=sheet_name, header=None, nrows=20)

            # Last row typically contains current НМП
            # Row with НМП is usually row 18-20 from the start
            hmp_row = None
            hvla_row = None

            for idx in range(15, min(25, len(df))):
                first_col = str(df.iloc[idx, 0])
                if 'НМП' in first_col or 'Solvency' in first_col:
                    hmp_row = idx
                elif 'НВЛА' in first_col or 'Liquidity' in first_col:
                    hvla_row = idx

            # Extract latest values (rightmost numeric value)
            hmp_value = None
            hvla_value = None

            if hmp_row is not None:
                row_data = pd.to_numeric(df.iloc[hmp_row, 3:], errors='coerce')
                hmp_value = row_data.dropna().iloc[-1] if len(row_data.dropna()) > 0 else 1.5

            if hvla_row is not None:
                row_data = pd.to_numeric(df.iloc[hvla_row, 3:], errors='coerce')
                hvla_value = row_data.dropna().iloc[-1] if len(row_data.dropna()) > 0 else 0.8

            self.entity_data[entity_name] = {
                'НМП': hmp_value if hmp_value else 1.5,
                'НВЛА': hvla_value if hvla_value else 0.8
            }

            print(f"✓ Extracted {entity_name}: НМП={self.entity_data[entity_name]['НМП']:.4f}, "
                  f"НВЛА={self.entity_data[entity_name]['НВЛА']:.4f}")

            return self.entity_data[entity_name]

        except Exception as e:
            print(f"⚠ Error extracting {entity_name}: {e}")
            return {'НМП': 1.5, 'НВЛА': 0.8}

    def get_correlation_variables(self) -> list:
        """
        Get the list of variables to use for correlation matrix.

        Returns:
            List of variable names (excluding Date and solvency metrics)
        """
        if self.macro_data is None:
            raise ValueError("Load macro data first using load_macro_data()")

        # Use macro variables (not the solvency metrics themselves)
        correlation_vars = ['Inflation', 'FX', 'KASE', 'Oil', 'Premiums', 'Payouts']
        return correlation_vars

    def export_for_stress_test(self, output_path: str = 'macro_data_for_stress_test.csv') -> pd.DataFrame:
        """
        Export macro data in format compatible with StressTestEngine.

        Args:
            output_path: Output CSV path

        Returns:
            DataFrame ready for StressTestEngine
        """
        if self.macro_data is None:
            raise ValueError("Load macro data first using load_macro_data()")

        # Select only numeric variables (exclude Date)
        export_df = self.macro_data[['Inflation', 'FX', 'KASE', 'Oil', 'Premiums', 'Payouts']]

        export_df.to_csv(output_path, index=False)
        print(f"✓ Exported macro data to {output_path}\n")

        return export_df

    def print_summary(self):
        """Print summary of extracted data."""
        if self.macro_data is None:
            raise ValueError("Load macro data first using load_macro_data()")

        print("=" * 70)
        print("MACRO DATA SUMMARY")
        print("=" * 70)
        print(self.macro_data.describe())
        print("\n" + "=" * 70)


def main():
    """
    Example usage of ExcelDataAdapter.
    """
    excel_file = "Модель макростресс-тестирования 01.01.2026.xlsm"

    print("=" * 70)
    print("EXCEL DATA ADAPTER FOR STRESS-TESTING ENGINE")
    print("=" * 70 + "\n")

    # Initialize adapter
    adapter = ExcelDataAdapter(excel_file)

    # Load macro data
    macro_df = adapter.load_macro_data()

    # Print summary
    adapter.print_summary()

    # Export for stress test
    adapter.export_for_stress_test('macro_data_for_stress_test.csv')

    # Get correlation variables
    corr_vars = adapter.get_correlation_variables()
    print(f"Variables for correlation: {corr_vars}\n")

    # Extract baseline data for specific entities (examples)
    print("=" * 70)
    print("EXTRACTING ENTITY BASELINE DATA")
    print("=" * 70 + "\n")

    entities = [
        ('КОС', 'StochasticNonLife'),
        ('КСЖ', 'StochasticLife'),
    ]

    for entity_name, sheet_name in entities:
        adapter.extract_entity_data(entity_name, sheet_name)

    print("\n" + "=" * 70)
    print("ADAPTER COMPLETE")
    print("=" * 70)
    print("\nNext steps:")
    print("1. Use macro_data_for_stress_test.csv with StressTestEngine")
    print("2. Use extracted baseline values for each entity")
    print("3. Run stress test with: python stress_test_cli.py --excel macro_data_for_stress_test.csv")


if __name__ == '__main__':
    main()
