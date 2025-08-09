import pandas as pd
import numpy as np
from statsmodels.regression.linear_model import OLS
from statsmodels.tools import add_constant
from statsmodels.tsa.stattools import adfuller


def calculate_spread(df, lookback_window=252):
    """Calculate spread and z-score using rolling regression"""
    df = df.copy()

    # Static hedge ratio using full dataset
    X = add_constant(df['SI'])
    model = OLS(df['GC'], X).fit()
    hedge_ratio = model.params['SI']

    print(f"Static Hedge Ratio: {hedge_ratio:.4f}")
    print(f"R-squared: {model.rsquared:.4f}")

    # Calculate spread
    df['Spread'] = df['GC'] - hedge_ratio * df['SI']

    # Rolling statistics for dynamic z-score
    df['Spread_Mean'] = df['Spread'].rolling(window=lookback_window).mean()
    df['Spread_Std'] = df['Spread'].rolling(window=lookback_window).std()
    df['Zscore'] = (df['Spread'] - df['Spread_Mean']) / df['Spread_Std']

    # Test for stationarity
    adf_result = adfuller(df['Spread'].dropna())
    print(f"ADF Statistic: {adf_result[0]:.4f}")
    print(f"P-value: {adf_result[1]:.4f}")
    print(f"Spread is {'stationary' if adf_result[1] < 0.05 else 'non-stationary'}")

    return df, hedge_ratio


def calculate_cointegration_score(df):
    """Check cointegration between the two series"""
    from statsmodels.tsa.stattools import coint

    score, pvalue, _ = coint(df['GC'], df['SI'])
    print(f"Cointegration Score: {score:.4f}")
    print(f"P-value: {pvalue:.4f}")
    print(f"Series are {'cointegrated' if pvalue < 0.05 else 'not cointegrated'}")

    return score, pvalue
