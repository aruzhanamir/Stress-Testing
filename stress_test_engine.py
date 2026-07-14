"""
Insurance Risk Stress-Testing Engine
Stochastic Macro Stress-Testing Model with Monte Carlo Simulation
Calculates Probability of Default (PD) based on solvency metrics (НМП, НВЛА)
"""

import numpy as np
import pandas as pd
from scipy.linalg import cholesky
from scipy.spatial.distance import squareform
from typing import Tuple, Dict
import warnings

warnings.filterwarnings('ignore')


class StressTestEngine:
    """
    Stochastic Macro Stress-Testing Engine for Insurance Risk Analysis

    Pipeline:
    1. Data Ingestion → Read historical variables (Inflation, FX, Oil, Premiums, Payouts)
    2. Correlation & Cholesky → Calculate correlation matrix, decompose via Cholesky
    3. Monte Carlo → Generate 1,000 iterations of correlated market shocks
    4. Apply Shocks → Update baseline financials with market scenarios
    5. PD Calculation → Evaluate default conditions for each iteration
    """

    def __init__(self, excel_path: str, sheet_name: str = 'Данные',
                 num_iterations: int = 1000, random_seed: int = 42):
        """
        Initialize the stress-testing engine.

        Args:
            excel_path: Path to the Excel file containing historical data
            sheet_name: Name of the sheet with historical data
            num_iterations: Number of Monte Carlo iterations (default: 1000)
            random_seed: Fixed seed for reproducibility
        """
        self.excel_path = excel_path
        self.sheet_name = sheet_name
        self.num_iterations = num_iterations
        self.random_seed = random_seed

        np.random.seed(random_seed)

        self.historical_data = None
        self.correlation_matrix = None
        self.cholesky_matrix = None
        self.market_shocks = None
        self.pd_results = {}

    def load_data(self) -> pd.DataFrame:
        """
        Step 1: Data Ingestion
        Load historical data from Excel or CSV file.

        Expected columns (minimum): Inflation, FX, Oil, Premiums, Payouts
        Adjust column names based on your actual file structure.
        """
        try:
            # Auto-detect file format
            if self.excel_path.endswith('.csv'):
                self.historical_data = pd.read_csv(self.excel_path)
                source = "CSV"
            else:
                self.historical_data = pd.read_excel(
                    self.excel_path,
                    sheet_name=self.sheet_name
                )
                source = f"Excel ('{self.sheet_name}')"

            print(f"✓ Loaded {len(self.historical_data)} rows from {source}")
            print(f"✓ Columns: {list(self.historical_data.columns)}\n")
            return self.historical_data
        except FileNotFoundError:
            raise FileNotFoundError(f"File not found: {self.excel_path}")
        except Exception as e:
            raise Exception(f"Error loading file: {e}")

    def calculate_correlation_matrix(self, variables: list = None) -> np.ndarray:
        """
        Step 2a: Calculate Correlation Matrix
        Computes the correlation matrix (M) from historical variables.

        Args:
            variables: List of column names to correlate. If None, uses all numeric columns.

        Returns:
            Correlation matrix (M)
        """
        if self.historical_data is None:
            raise ValueError("Load data first using load_data()")

        if variables is None:
            # Auto-select numeric columns
            variables = self.historical_data.select_dtypes(include=[np.number]).columns.tolist()

        data_subset = self.historical_data[variables].dropna()

        # Calculate correlation matrix
        self.correlation_matrix = data_subset.corr().values

        print(f"✓ Correlation matrix calculated ({len(variables)} variables)")
        print(f"✓ Matrix shape: {self.correlation_matrix.shape}\n")

        return self.correlation_matrix

    def ensure_positive_semidefinite(self, matrix: np.ndarray,
                                     tolerance: float = 1e-10) -> np.ndarray:
        """
        Numerical Stability: NearPD (Nearest Positive Definite)
        Fixes correlation matrices that are not perfectly positive semi-definite.

        Uses eigenvalue decomposition: if any eigenvalue is negative or near-zero,
        it's clipped to the tolerance threshold.

        Args:
            matrix: Input correlation matrix
            tolerance: Minimum eigenvalue threshold

        Returns:
            Adjusted positive semi-definite matrix
        """
        # Eigenvalue decomposition
        eigenvalues, eigenvectors = np.linalg.eigh(matrix)

        # Clip negative/small eigenvalues
        eigenvalues = np.maximum(eigenvalues, tolerance)

        # Reconstruct matrix: M = Q * Λ * Q^T
        adjusted_matrix = eigenvectors @ np.diag(eigenvalues) @ eigenvectors.T

        # Ensure symmetry (numerical precision)
        adjusted_matrix = (adjusted_matrix + adjusted_matrix.T) / 2

        print(f"✓ NearPD applied: eigenvalues range [{eigenvalues.min():.2e}, {eigenvalues.max():.2e}]")
        print(f"✓ Adjusted correlation matrix is positive semi-definite\n")

        return adjusted_matrix

    def cholesky_decomposition(self) -> np.ndarray:
        """
        Step 2b: Cholesky Decomposition
        Decomposes correlation matrix M = CC^T where C is lower triangular.

        Returns:
            Cholesky matrix (C)
        """
        if self.correlation_matrix is None:
            raise ValueError("Calculate correlation matrix first using calculate_correlation_matrix()")

        # Ensure positive semi-definite before Cholesky
        adjusted_corr = self.ensure_positive_semidefinite(self.correlation_matrix)

        try:
            self.cholesky_matrix = cholesky(adjusted_corr, lower=True)
            print(f"✓ Cholesky decomposition successful")
            print(f"✓ Cholesky matrix shape: {self.cholesky_matrix.shape}\n")
            return self.cholesky_matrix
        except np.linalg.LinAlgError as e:
            raise RuntimeError(f"Cholesky decomposition failed: {e}. "
                             f"Ensure correlation matrix is positive semi-definite.")

    def generate_market_shocks(self) -> np.ndarray:
        """
        Step 3: Monte Carlo Simulation
        Generate num_iterations of correlated market shocks.

        Process:
        1. Generate 1,000 random vectors ~ U(0,1)
        2. Normalize via inverse normal CDF (U → Z)
        3. Apply Cholesky: Z_corr = C @ Z_uncorr

        Returns:
            Market shocks matrix (num_iterations × num_variables)
        """
        if self.cholesky_matrix is None:
            raise ValueError("Perform Cholesky decomposition first using cholesky_decomposition()")

        num_variables = self.cholesky_matrix.shape[0]

        # 1. Generate uniform random numbers U(0,1)
        uniform_random = np.random.uniform(0, 1, (self.num_iterations, num_variables))

        # 2. Transform to standard normal: Z ~ N(0,1) via inverse CDF
        from scipy.stats import norm
        z_uncorrelated = norm.ppf(uniform_random)

        # 3. Apply Cholesky to introduce correlation
        # Shape: (1000, num_variables) @ (num_variables, num_variables)^T
        self.market_shocks = z_uncorrelated @ self.cholesky_matrix.T

        print(f"✓ Generated {self.num_iterations} Monte Carlo iterations")
        print(f"✓ Market shocks shape: {self.market_shocks.shape}")
        print(f"✓ Shock statistics: mean={self.market_shocks.mean():.4f}, "
              f"std={self.market_shocks.std():.4f}\n")

        return self.market_shocks

    def apply_shocks_to_baseline(self, baseline_financials: Dict[str, float],
                                  shock_weights: Dict[str, float]) -> np.ndarray:
        """
        Step 4: Apply Shocks to Baseline Financials
        Updates baseline metrics with market shocks.

        Args:
            baseline_financials: Dict with baseline values for НМП and НВЛА
                Example: {'НМП': 1.5, 'НВЛА': 0.8}
            shock_weights: Dict mapping shock indices to impact weights
                Example: {0: 0.3, 1: 0.2, ...}  (normalized to sum to 1)

        Returns:
            Adjusted financials matrix (num_iterations × num_metrics)
        """
        if self.market_shocks is None:
            raise ValueError("Generate market shocks first using generate_market_shocks()")

        # Normalize shock weights
        total_weight = sum(shock_weights.values())
        shock_weights = {k: v / total_weight for k, v in shock_weights.items()}

        # Calculate aggregate shock impact per iteration
        weighted_shocks = np.zeros(self.num_iterations)
        for idx, weight in shock_weights.items():
            weighted_shocks += self.market_shocks[:, idx] * weight

        # Apply shocks to baseline (simple multiplicative model)
        # Adjust this formula based on your specific model
        adjusted_нмп = baseline_financials['НМП'] * (1 + 0.5 * weighted_shocks)
        adjusted_нвла = baseline_financials['НВЛА'] * (1 + 0.3 * weighted_shocks)

        adjusted_financials = np.column_stack([adjusted_нмп, adjusted_нвла])

        print(f"✓ Applied shocks to baseline financials")
        print(f"✓ НМП range: [{adjusted_нмп.min():.4f}, {adjusted_нмп.max():.4f}]")
        print(f"✓ НВЛА range: [{adjusted_нвла.min():.4f}, {adjusted_нвла.max():.4f}]\n")

        return adjusted_financials

    def evaluate_default_condition(self, adjusted_financials: np.ndarray) -> np.ndarray:
        """
        Step 5a: Evaluate Default Condition
        Vectorized evaluation of: IF(OR(AND(0<НМП; НМП<1); AND(0<НВЛА; НВЛА<1)); 1; 0)

        Default occurs if:
        - НМП is between 0 and 1 (stress condition), OR
        - НВЛА is between 0 and 1 (stress condition)

        Args:
            adjusted_financials: Matrix with (НМП, НВЛА) columns

        Returns:
            Binary array: 1 if default, 0 otherwise
        """
        нмп = adjusted_financials[:, 0]
        нвла = adjusted_financials[:, 1]

        # Vectorized default condition
        condition1 = (0 < нмп) & (нмп < 1)  # НМП in stress range
        condition2 = (0 < нвла) & (нвла < 1)  # НВЛА in stress range

        defaults = ((condition1 | condition2)).astype(int)

        return defaults

    def calculate_pd(self, adjusted_financials: np.ndarray) -> float:
        """
        Step 5b: Probability of Default Calculation
        PD = (Number of defaults) / (Total iterations) × 100%

        Args:
            adjusted_financials: Matrix with adjusted solvency metrics

        Returns:
            PD percentage (0-100)
        """
        defaults = self.evaluate_default_condition(adjusted_financials)
        num_defaults = np.sum(defaults)
        pd_percentage = (num_defaults / self.num_iterations) * 100

        print(f"✓ Default condition evaluated")
        print(f"✓ Number of defaults: {num_defaults}/{self.num_iterations}")
        print(f"✓ Probability of Default (PD): {pd_percentage:.2f}%\n")

        return pd_percentage

    def run_full_pipeline(self, baseline_financials: Dict[str, float],
                         shock_weights: Dict[str, float] = None,
                         variables: list = None) -> Dict:
        """
        Execute the complete stress-testing pipeline.

        Args:
            baseline_financials: Dict with baseline НМП and НВЛА
            shock_weights: Dict mapping variable indices to impact weights
            variables: List of columns to use for correlation (None = all numeric)

        Returns:
            Dict with results: {'PD': float, 'defaults': array, 'market_shocks': array}
        """
        print("="*60)
        print("INSURANCE RISK STRESS-TESTING ENGINE")
        print("="*60 + "\n")

        # Default shock weights if not provided
        if shock_weights is None:
            shock_weights = {0: 0.3, 1: 0.25, 2: 0.25, 3: 0.2}

        # Execute pipeline
        self.load_data()
        self.calculate_correlation_matrix(variables)
        self.cholesky_decomposition()
        self.generate_market_shocks()
        adjusted_financials = self.apply_shocks_to_baseline(baseline_financials, shock_weights)
        pd = self.calculate_pd(adjusted_financials)

        self.pd_results = {
            'PD': pd,
            'num_defaults': np.sum(self.evaluate_default_condition(adjusted_financials)),
            'adjusted_financials': adjusted_financials,
            'market_shocks': self.market_shocks
        }

        print("="*60)
        print(f"FINAL RESULT: PD = {pd:.2f}%")
        print("="*60 + "\n")

        return self.pd_results

    def export_results(self, output_path: str = 'stress_test_results.csv'):
        """
        Export simulation results to CSV for further analysis.

        Args:
            output_path: Output file path
        """
        if self.pd_results.get('adjusted_financials') is None:
            raise ValueError("Run pipeline first using run_full_pipeline()")

        results_df = pd.DataFrame({
            'iteration': range(1, self.num_iterations + 1),
            'НМП': self.pd_results['adjusted_financials'][:, 0],
            'НВЛА': self.pd_results['adjusted_financials'][:, 1],
            'default': self.evaluate_default_condition(self.pd_results['adjusted_financials'])
        })

        results_df.to_csv(output_path, index=False)
        print(f"✓ Results exported to {output_path}\n")

        return results_df


def main():
    """
    Example usage of the StressTestEngine.
    Adapt these parameters to your actual Excel file structure.
    """

    # Configuration
    EXCEL_PATH = 'insurance_data.xlsx'  # Replace with your actual Excel file
    BASELINE_FINANCIALS = {
        'НМП': 1.5,      # Baseline Solvency Margin Ratio
        'НВЛА': 0.8      # Baseline High-Liquidity Asset Ratio
    }
    SHOCK_WEIGHTS = {
        0: 0.3,   # Inflation impact weight
        1: 0.25,  # FX impact weight
        2: 0.25,  # Oil impact weight
        3: 0.2    # Premium/Payout impact weight
    }

    # Initialize engine
    engine = StressTestEngine(
        excel_path=EXCEL_PATH,
        sheet_name='Данные',
        num_iterations=1000,
        random_seed=42
    )

    # Run complete pipeline
    results = engine.run_full_pipeline(
        baseline_financials=BASELINE_FINANCIALS,
        shock_weights=SHOCK_WEIGHTS
    )

    # Export results
    engine.export_results('stress_test_results.csv')

    # Return PD for further processing
    return results['PD']


if __name__ == '__main__':
    pd_result = main()
