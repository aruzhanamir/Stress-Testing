# -*- coding: utf-8 -*-
"""
Excel-faithful Stress-Testing Engine
Replicates the exact methodology of 'Модель макростресс-тестирования 01.01.2026.xlsm'
per insurance company (КОС and КСЖ), and validates the Python results against
the values cached inside the workbook.

Methodology per company (as implemented in the workbook):
  1. 8 variables: ВВП, Инфляция, Индекс KASE, Страховые премии, Активы, Резервы, НМП, НВЛА
     - correlation matrix: computed on quarterly chain growth rates
       (company sheet rows 2, 3, 5, 7, 9, 10, 13, 14, window K:AE)
     - mean / population std for simulation: growth rates for the first six,
       but LEVELS for НМП and НВЛА (rows 22, 23)
  2. Cholesky decomposition L (lower) of the correlation matrix; the sheet stores C^T
  3. Monte Carlo: 1000 stored uniform draws U (Stochastic sheet C2:J1001),
     Z = NORMSINV(U), sim = mean + std * (Z @ L^T)
  4. Classification of each scenario by simulated НМП / НВЛА level:
     - пессимистичный: 0 < НМП < 1  or  0 < НВЛА < 1  -> weight 1
     - граничный: stepwise coefficient by distance to 1
       (>=1.10 -> 0, [1.08,1.10) -> 0.2, [1.06,1.08) -> 0.4,
        [1.04,1.06) -> 0.6, [1.02,1.04) -> 0.8, [1.00,1.02) -> 1); max of the two
  5. Stochastic PD = (sum песс + sum гранич) / 1000
"""

import re
import numpy as np
import pandas as pd
from scipy.stats import norm
import openpyxl
import warnings

warnings.filterwarnings('ignore')

WORKBOOK = "Модель макростресс-тестирования 01.01.2026.xlsm"

# company-sheet rows used by the workbook formulas
GROWTH_ROWS = [2, 3, 5, 7, 9, 10]        # ВВП, Инфляция, KASE, Премии, Активы, Резервы (темпы роста)
CORR_ROWS = GROWTH_ROWS + [13, 14]       # + НМП, НВЛА as growth rates
MEANSTD_ROWS = GROWTH_ROWS + [22, 23]    # + НМП, НВЛА as levels
VAR_NAMES = ["ВВП", "Инфляция", "Индекс KASE", "Страховые премии",
             "Активы", "Резервы", "НМП", "НВЛА"]

SHEET_REF_RE = re.compile(r"^='?([^'!]+)'?!")
RANGE_RE = re.compile(r"\(([A-Z]+)(\d+):([A-Z]+)(\d+)\)")
STOCH_REF_RE = re.compile(r"=(Stochastic\w+)!")

# blocks of the ИТОГО sheet: (sector, first row, last row, fund-reserve row)
ITOGO_BLOCKS = (("КОС", 5, 19, 21), ("КСЖ", 27, 36, 38))


def col_index(letter: str) -> int:
    idx = 0
    for ch in letter:
        idx = idx * 26 + (ord(ch) - ord('A') + 1)
    return idx


class CompanyModel:
    """Holds inputs and results of one company's stochastic model."""

    def __init__(self, stochastic_sheet: str, company_sheet: str):
        self.stochastic_sheet = stochastic_sheet
        self.company_sheet = company_sheet
        # inputs recomputed from raw history
        self.mean = None            # (8,)
        self.std = None             # (8,)  population std (STDEVP)
        self.corr = None            # (8,8)
        self.chol_lower = None      # (8,8) L, corr = L L^T
        # cached values stored in the workbook (for validation)
        self.cached_mean = None
        self.cached_std = None
        self.cached_ct = None       # C^T as stored on the Stochastic sheet
        self.cached_sim = None      # (1000,8) simulated scenarios stored in V3:AC1002
        self.cached_pess_share = None
        self.cached_bound_share = None
        # classification thresholds read from the sheet (AI14:AK19)
        self.thr_nmp = None
        self.thr_nvla = None
        self.thr_coef = None
        self.uniforms = None        # (1000,8) stored uniform draws
        self.n_scen = 1000
        # risk-profile attributes from the ИТОГО sheet (None for свод sheets)
        self.sector = None
        self.order = None
        self.full_name = ""
        self.short_name = stochastic_sheet
        self.rating = ""
        self.rating_pd = None
        self.reserve_total = None
        self.reserve_guaranteed = None
        self.fund_reserve = None

    # ------------------------------------------------------------------ input
    def compute_statistics(self, series: dict):
        """series: row -> np.array of the K:AE window (NaN where blank)."""
        def nanmean(a):
            return float(np.nanmean(a))

        def nanstdp(a):
            return float(np.nanstd(a, ddof=0))  # STDEVP

        self.mean = np.array([nanmean(series[r]) for r in MEANSTD_ROWS])
        self.std = np.array([nanstdp(series[r]) for r in MEANSTD_ROWS])

        # pairwise-complete correlation, like CORREL on each pair
        df = pd.DataFrame({r: series[r] for r in CORR_ROWS})
        self.corr = df.corr(min_periods=2).values

        self.chol_lower = np.linalg.cholesky(self.corr)

    # ------------------------------------------------------------- simulation
    def simulate(self, uniforms: np.ndarray = None,
                 use_cached_stats: bool = False) -> dict:
        """Run the Monte Carlo exactly as the workbook does.

        uniforms: (N,8) draws in (0,1); defaults to the ones stored in Excel.
        use_cached_stats: use mean/std/Cholesky cached in the workbook instead
        of the ones recomputed from raw history (isolates the MC stage).
        """
        u = self.uniforms if uniforms is None else uniforms
        z = norm.ppf(u)
        if use_cached_stats:
            mean, std, ct = self.cached_mean, self.cached_std, self.cached_ct
        else:
            mean, std, ct = self.mean, self.std, self.chol_lower.T
        sim = z @ ct * std + mean

        nmp, nvla = sim[:, 6], sim[:, 7]
        pess = (((0 < nmp) & (nmp < 1)) | ((0 < nvla) & (nvla < 1))).astype(float)
        bound = np.where(pess == 0,
                         np.maximum(self._step_coef(nmp, self.thr_nmp),
                                    self._step_coef(nvla, self.thr_nvla)),
                         0.0)
        n = len(u)
        return {
            "sim": sim,
            "pess_share": pess.sum() / n,
            "bound_share": bound.sum() / n,
            "pd": (pess.sum() + bound.sum()) / n,
        }

    def _step_coef(self, x: np.ndarray, thresholds: np.ndarray) -> np.ndarray:
        """Stepwise coefficient (AE/AF columns): thresholds descending
        [1.1, 1.08, 1.06, 1.04, 1.02, 1.0] -> coef [0, 0.2, 0.4, 0.6, 0.8, 1];
        below the last threshold -> 0 (those scenarios are пессимистичные)."""
        coef = np.zeros_like(x)
        t, c = thresholds, self.thr_coef
        coef[x >= t[0]] = c[0]
        for k in range(1, len(t)):
            coef[(x >= t[k]) & (x < t[k - 1])] = c[k]
        return coef

    @property
    def excel_pd(self):
        return self.cached_pess_share + self.cached_bound_share


# ---------------------------------------------------------------------- load
def _read_block(ws, min_row, max_row, min_col, max_col):
    return [list(r) for r in ws.iter_rows(min_row=min_row, max_row=max_row,
                                          min_col=min_col, max_col=max_col,
                                          values_only=True)]


def load_models(workbook_path: str = WORKBOOK, verbose: bool = True) -> list:
    """Load every Stochastic* sheet and its source company sheet."""
    if verbose:
        print(f"Loading workbook (values): {workbook_path}")
    wbv = openpyxl.load_workbook(workbook_path, read_only=True, data_only=True)
    if verbose:
        print("Loading workbook (formulas)...")
    wbf = openpyxl.load_workbook(workbook_path, read_only=True, data_only=False)

    models = []
    for sheet in wbv.sheetnames:
        if not sheet.startswith("Stochastic"):
            continue
        wsf = wbf[sheet]
        # company sheet is referenced by the mean formula in M2
        m2 = _read_block(wsf, 2, 2, 13, 13)[0][0]
        m = SHEET_REF_RE.match(str(m2) if m2 else "")
        if not m:
            if verbose:
                print(f"  ! {sheet}: cannot resolve source sheet from M2={m2!r}, skipped")
            continue
        company_sheet = m.group(1)
        model = CompanyModel(sheet, company_sheet)

        wsv = wbv[sheet]
        # stored uniforms C2:J1001, scenarios 1..1000
        model.uniforms = np.array(_read_block(wsv, 2, 1001, 3, 10), dtype=float)
        # cached mean/std M2:T3 and C^T M7:T14
        model.cached_mean = np.array(_read_block(wsv, 2, 2, 13, 20)[0], dtype=float)
        model.cached_std = np.array(_read_block(wsv, 3, 3, 13, 20)[0], dtype=float)
        model.cached_ct = np.array(_read_block(wsv, 7, 14, 13, 20), dtype=float)
        # cached simulated scenarios V3:AC1002
        model.cached_sim = np.array(_read_block(wsv, 3, 1002, 22, 29), dtype=float)
        # cached shares AJ2 (песс), AJ3 (гранич)
        shares = _read_block(wsv, 2, 3, 36, 36)
        model.cached_pess_share = float(shares[0][0])
        model.cached_bound_share = float(shares[1][0])
        # thresholds AI14:AK19
        thr = _read_block(wsv, 14, 19, 35, 37)
        model.thr_nmp = np.array([r[0] for r in thr], dtype=float)
        model.thr_nvla = np.array([r[1] for r in thr], dtype=float)
        model.thr_coef = np.array([r[2] for r in thr], dtype=float)

        # raw history: window parsed from the AVERAGE formula in AF{row}
        wsc_f = wbf[company_sheet]
        wsc_v = wbv[company_sheet]
        af_formulas = {r: _read_block(wsc_f, r, r, 32, 32)[0][0] for r in MEANSTD_ROWS}
        series = {}
        window = None
        for r in sorted(set(CORR_ROWS + MEANSTD_ROWS)):
            f = af_formulas.get(r)
            rng = RANGE_RE.search(str(f)) if f else None
            if rng:
                window = (col_index(rng.group(1)), col_index(rng.group(3)))
            if window is None:
                raise ValueError(f"{company_sheet}: cannot parse data window for row {r}")
            c1, c2 = window
            vals = _read_block(wsc_v, r, r, c1, c2)[0]
            series[r] = np.array(
                [float(v) if isinstance(v, (int, float)) else np.nan for v in vals])
        model.compute_statistics(series)
        models.append(model)
        if verbose:
            print(f"  + {sheet:<24} <- {company_sheet}")

    _load_itogo(wbv, wbf, models)
    wbv.close()
    wbf.close()
    return models


def _load_itogo(wbv, wbf, models):
    """Read company names, ratings, rating PDs and reserves from the ИТОГО sheet."""
    by_sheet = {m.stochastic_sheet: m for m in models}
    vals = _read_block(wbv["ИТОГО"], 1, 40, 1, 12)
    fmls = _read_block(wbf["ИТОГО"], 1, 40, 1, 12)
    for sector, r1, r2, fund_row in ITOGO_BLOCKS:
        fund_reserve = vals[fund_row - 1][6]
        for r in range(r1, r2 + 1):
            ref = STOCH_REF_RE.match(str(fmls[r - 1][3] or ""))
            if not ref or ref.group(1) not in by_sheet:
                continue
            m = by_sheet[ref.group(1)]
            row = vals[r - 1]
            m.sector = sector
            m.order = row[0]
            m.full_name = str(row[1]).replace("\n", " ") if row[1] else ""
            m.short_name = str(row[2]) if row[2] else m.stochastic_sheet
            m.reserve_total = row[4]
            m.reserve_guaranteed = row[5]
            m.rating = str(row[8]) if row[8] else ""
            m.rating_pd = float(row[9]) if row[9] is not None else None
            m.fund_reserve = float(fund_reserve) if fund_reserve is not None else None


# -------------------------------------------------------------- risk profiling
def risk_profile(models: list, output_csv: str = "риск_профиль.csv") -> pd.DataFrame:
    """Main product: the per-company risk profile.

    For every company: Stochastic PD from the Monte Carlo, the blend with the
    rating-implied PD («итого»), and the expected loss against the guaranteed
    reserves. Свод sheets (market aggregates) are excluded.
    """
    rows = []
    for m in models:
        if m.sector is None:
            continue
        pd_stoch = m.simulate()["pd"]
        itogo = (pd_stoch + m.rating_pd) / 2 if m.rating else pd_stoch
        expected_loss = itogo * (m.reserve_guaranteed or 0)
        rows.append({
            "Сектор": m.sector,
            "№": m.order,
            "Компания": m.short_name,
            "Полное наименование": m.full_name,
            "Рейтинг": m.rating,
            "Stochastic PD, %": 100 * pd_stoch,
            "PD по рейтингу, %": 100 * m.rating_pd if m.rating else None,
            "Вероятность возникновения риска (итого), %": 100 * itogo,
            "Резерв гарантированных классов, тыс. тг": m.reserve_guaranteed,
            "Ожидаемый убыток, тыс. тг": expected_loss,
        })
    df = pd.DataFrame(rows).sort_values(["Сектор", "№"])
    df.to_csv(output_csv, index=False, encoding="utf-8-sig", sep=";", decimal=",")
    return df


def print_risk_profile(models: list, df: pd.DataFrame):
    fund = {m.sector: m.fund_reserve for m in models if m.sector}
    titles = {"КОС": "КОС — компании общего страхования",
              "КСЖ": "КСЖ — компании страхования жизни"}
    for sector in ("КОС", "КСЖ"):
        sub = df[df["Сектор"] == sector]
        print(f"\n{'=' * 78}\n{titles[sector]}\n{'=' * 78}")
        view = sub[["Компания", "Рейтинг", "Stochastic PD, %",
                    "Вероятность возникновения риска (итого), %",
                    "Ожидаемый убыток, тыс. тг"]]
        print(view.to_string(index=False,
                             formatters={
                                 "Stochastic PD, %": lambda v: f"{v:8.2f}",
                                 "Вероятность возникновения риска (итого), %": lambda v: f"{v:8.2f}",
                                 "Ожидаемый убыток, тыс. тг": lambda v: f"{v:>15,.0f}",
                             }))
        total_loss = sub["Ожидаемый убыток, тыс. тг"].sum()
        reserve = fund.get(sector) or 0
        diff = reserve - total_loss
        print(f"\n  Ожидаемый убыток по сектору: {total_loss:>18,.0f} тыс. тг")
        print(f"  Резерв гарантирования:       {reserve:>18,.0f} тыс. тг")
        print(f"  {'Профицит' if diff >= 0 else 'Дефицит'} резерва:            "
              f"{diff:>+18,.0f} тыс. тг")


# ----------------------------------------------------------------- validation
def validate(models: list, output_csv: str = "validation_report.csv") -> pd.DataFrame:
    """Recompute every stage from raw history and compare with the workbook."""
    rows = []
    for m in models:
        res = m.simulate()                                # full pipeline, recomputed stats
        res_cached = m.simulate(use_cached_stats=True)    # isolate the MC stage
        rows.append({
            "Sheet": m.stochastic_sheet,
            "Компания": m.company_sheet,
            "Excel PD, %": 100 * m.excel_pd,
            "Python PD, %": 100 * res["pd"],
            "Расхождение, п.п.": 100 * abs(res["pd"] - m.excel_pd),
            "PD (кэш. статистики), %": 100 * res_cached["pd"],
            "max |Δ mean|": np.max(np.abs(m.mean - m.cached_mean)),
            "max |Δ std|": np.max(np.abs(m.std - m.cached_std)),
            "max |Δ Cholesky|": np.max(np.abs(m.chol_lower.T - m.cached_ct)),
            "max |Δ сценарии|": np.max(np.abs(res["sim"] - m.cached_sim)),
        })
    df = pd.DataFrame(rows)
    df.to_csv(output_csv, index=False, encoding="utf-8-sig", sep=";")
    return df


def main():
    import argparse
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(
        description="Стресс-тестирование страхового сектора: риск-профиль по компаниям "
                    "(КОС и КСЖ) по методологии Excel-модели")
    parser.add_argument("--workbook", default=WORKBOOK)
    parser.add_argument("--validate", action="store_true",
                        help="режим сверки: сравнить каждый этап расчёта с Excel-книгой")
    parser.add_argument("--fresh", type=int, metavar="N", default=0,
                        help="дополнительно: свежая симуляция с N итераций на компанию")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    models = load_models(args.workbook)
    pd.set_option("display.width", 200)

    if args.validate:
        print(f"\nСверка {len(models)} моделей с Excel-книгой...\n")
        df = validate(models)
        print(df[["Sheet", "Excel PD, %", "Python PD, %", "Расхождение, п.п.",
                  "max |Δ сценарии|"]].to_string(index=False,
                  float_format=lambda v: f"{v:.6g}"))
        exact = (df["Расхождение, п.п."] < 1e-9).sum()
        print(f"\nИтог: {exact}/{len(df)} моделей совпадают с Excel точно "
              f"(расхождение < 1e-9 п.п.)")
        print("Отчёт: validation_report.csv")
    else:
        print("\nРасчёт риск-профиля страхового сектора "
              "(1000 сценариев Монте-Карло на компанию)...")
        df = risk_profile(models)
        print_risk_profile(models, df)
        print("\nРиск-профиль сохранён: риск_профиль.csv")

    if args.fresh:
        print(f"\nFresh Monte Carlo, {args.fresh} итераций, seed={args.seed}:")
        rng = np.random.default_rng(args.seed)
        rows = []
        for m in models:
            u = rng.uniform(0, 1, (args.fresh, 8))
            r = m.simulate(uniforms=u)
            rows.append({"Sheet": m.stochastic_sheet,
                         "Excel PD, %": 100 * m.excel_pd,
                         f"PD ({args.fresh} итер.), %": 100 * r["pd"]})
        fresh_df = pd.DataFrame(rows)
        print(fresh_df.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
        fresh_df.to_csv("fresh_simulation.csv", index=False,
                        encoding="utf-8-sig", sep=";")
        print("Отчёт: fresh_simulation.csv")


if __name__ == "__main__":
    main()
