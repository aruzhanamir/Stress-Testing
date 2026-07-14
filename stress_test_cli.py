"""
Command-Line Interface for Insurance Risk Stress-Testing Engine
Provides user-friendly interface for running stress tests without Python knowledge.
"""

import argparse
import sys
import os
from pathlib import Path
from stress_test_engine import StressTestEngine


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Insurance Risk Stress-Testing Engine - Probability of Default Calculator',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --excel data.xlsx --baseline-нмп 1.5 --baseline-нвла 0.8
  %(prog)s --excel data.xlsx --output results.csv --iterations 2000
        """
    )

    parser.add_argument(
        '--excel',
        type=str,
        required=True,
        help='Path to Excel file with historical data (sheet: "Данные")'
    )

    parser.add_argument(
        '--sheet',
        type=str,
        default='Данные',
        help='Sheet name in Excel file (default: "Данные")'
    )

    parser.add_argument(
        '--baseline-нмп',
        type=float,
        default=1.5,
        help='Baseline Solvency Margin Ratio (НМП) (default: 1.5)'
    )

    parser.add_argument(
        '--baseline-нвла',
        type=float,
        default=0.8,
        help='Baseline High-Liquidity Asset Ratio (НВЛА) (default: 0.8)'
    )

    parser.add_argument(
        '--iterations',
        type=int,
        default=1000,
        help='Number of Monte Carlo iterations (default: 1000)'
    )

    parser.add_argument(
        '--seed',
        type=int,
        default=42,
        help='Random seed for reproducibility (default: 42)'
    )

    parser.add_argument(
        '--output',
        type=str,
        default='stress_test_results.csv',
        help='Output CSV file for results (default: stress_test_results.csv)'
    )

    parser.add_argument(
        '--shock-weights',
        type=str,
        default='0.3,0.25,0.25,0.2',
        help='Comma-separated shock weights (default: 0.3,0.25,0.25,0.2)'
    )

    parser.add_argument(
        '--variables',
        type=str,
        help='Comma-separated list of columns to use (default: all numeric columns)'
    )

    args = parser.parse_args()

    # Validate Excel file exists
    if not Path(args.excel).exists():
        print(f"ERROR: Excel file not found: {args.excel}")
        sys.exit(1)

    # Parse shock weights
    try:
        weights_list = [float(w.strip()) for w in args.shock_weights.split(',')]
        shock_weights = {i: w for i, w in enumerate(weights_list)}
    except ValueError:
        print("ERROR: Invalid shock weights format. Use comma-separated numbers (e.g., 0.3,0.25,0.25,0.2)")
        sys.exit(1)

    # Parse variables (optional)
    variables = None
    if args.variables:
        variables = [v.strip() for v in args.variables.split(',')]

    # Initialize engine
    try:
        engine = StressTestEngine(
            excel_path=args.excel,
            sheet_name=args.sheet,
            num_iterations=args.iterations,
            random_seed=args.seed
        )
    except Exception as e:
        print(f"ERROR: Failed to initialize engine: {e}")
        sys.exit(1)

    # Run pipeline
    try:
        baseline_financials = {
            'НМП': args.baseline_нмп,
            'НВЛА': args.baseline_нвла
        }

        print(f"\n{'='*70}")
        print("INSURANCE RISK STRESS-TESTING ENGINE v1.0")
        print(f"{'='*70}\n")

        print(f"Configuration:")
        print(f"  Excel File: {args.excel}")
        print(f"  Sheet: {args.sheet}")
        print(f"  Baseline НМП: {args.baseline_нмп}")
        print(f"  Baseline НВЛА: {args.baseline_нвла}")
        print(f"  Iterations: {args.iterations}")
        print(f"  Random Seed: {args.seed}")
        print(f"  Output File: {args.output}\n")

        results = engine.run_full_pipeline(
            baseline_financials=baseline_financials,
            shock_weights=shock_weights,
            variables=variables
        )

        # Export results
        engine.export_results(args.output)

        print(f"\n{'='*70}")
        print(f"✓ SIMULATION COMPLETE")
        print(f"{'='*70}")
        print(f"\nFinal Results:")
        print(f"  Probability of Default (PD): {results['PD']:.4f}%")
        print(f"  Number of Defaults: {results['num_defaults']}/{args.iterations}")
        print(f"  Results saved to: {args.output}\n")

        return 0

    except Exception as e:
        print(f"\nERROR during execution: {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    sys.exit(main())
