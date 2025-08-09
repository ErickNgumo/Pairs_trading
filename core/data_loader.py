import pandas as pd
import yfinance as yf
import os

def get_data(ticker, start="2023-01-01", end="2025-01-01", interval="1h"):
    """
    Download data for a single ticker using yfinance.
    """
    try:
        # If hourly or lower timeframe, enforce 730 days
        if interval in ["1h", "30m", "15m", "5m", "1m"]:
            df = yf.download(ticker, period="730d", interval=interval, progress=False)
        else:
            df = yf.download(ticker, start=start, end=end, interval=interval, progress=False)

        if df.empty:
            raise ValueError(f"No data returned for {ticker} with interval {interval}")

        return df[['Close']].rename(columns={'Close': ticker})

    except Exception as e:
        print(f"Error downloading {ticker}: {e}")
        return None


def load_pairs_data(pair_name, tickers, start="2024-01-01", end="2025-01-01", interval="1h"):
    """
    Load and combine data for any given pair dynamically.
    Example: load_pairs_data("SPY/QQQ", ("SPY", "QQQ"))
    """
    print(f"Downloading data for {pair_name} ({tickers[0]}/{tickers[1]})...")

    df1 = get_data(tickers[0], start, end, interval)
    df2 = get_data(tickers[1], start, end, interval)

    if df1 is None or df2 is None:
        print(f"✗ Failed: {pair_name} - No data available")
        return None

    df = pd.concat([df1, df2], axis=1).dropna()

    # Rename columns for backtest compatibility
    df.columns = ["Asset1", "Asset2"]

    # Save file
    os.makedirs('data', exist_ok=True)
    filename = f"data/{pair_name.replace('/', '_')}_{interval}.csv"
    df.to_csv(filename)

    print(f"✓ Data loaded successfully for {pair_name}: {len(df)} rows from {df.index[0]} to {df.index[-1]}")
    return df


def load_from_csv(pair_name, interval="1h"):
    """
    Load saved CSV file, fallback to download if not found.
    """
    filepath = f"data/{pair_name.replace('/', '_')}_{interval}.csv"

    if os.path.exists(filepath):
        return pd.read_csv(filepath, index_col=0, parse_dates=True)
    else:
        print("CSV file not found, downloading fresh data...")
        # NOTE: must specify tickers manually if downloading fresh
        return None
