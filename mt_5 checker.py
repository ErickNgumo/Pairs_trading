import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime

# ========= CONFIGURATION =========
START_DATE = datetime(2023, 1, 1)   # Backtest start
END_DATE = datetime(2023, 12, 31)   # Backtest end
TIMEFRAME = mt5.TIMEFRAME_H1        # 1-hour data

# Categories and symbols to check
SYMBOL_CATEGORIES = {
    "Forex": [
        "EURUSDz", "GBPUSDz", "USDJPYz", "AUDUSDz", "USDCADz", "USDCHFz", "NZDUSDz", "EURGBPz"
    ],
    "Commodities": [
        "XAUUSDz",  # Gold
        "XAGUSDz",  # Silver
        "USOILz",  # WTI Oil (check naming: WTICOUSD / WTI / USOIL)
        "UKOILz",  # Brent Oil (check naming: BRENT / UKOIL)
        "XNGUSDz",   # Natural Gas
        "XCUUSDz",     # Copper (check naming)
        "COFFEEz", "SUGARz", "COTTONz", "COCOAz", "WHEATz", "CORNz", "SOYBEANz"
    ],
    "Indices": [
        "USTECz", "US500z", "US30z", "DE30z", "UK100z"
    ],
    "Crypto": [
        "BTCUSDz", "ETHUSDz", "ADAUSDz", "SOLUSDz"
    ]
}

# ========= SCRIPT LOGIC =========

def check_symbol_data(symbol, start_date, end_date, timeframe):
    """Check if symbol exists and has historical data."""
    symbol_info = mt5.symbol_info(symbol)
    if symbol_info is None:
        return False, "Symbol not found"

    # Make sure symbol is visible
    if not symbol_info.visible:
        mt5.symbol_select(symbol, True)

    # Try fetching rates
    rates = mt5.copy_rates_range(symbol, timeframe, start_date, end_date)
    if rates is None or len(rates) == 0:
        return False, "No data"

    # Return true with first/last date
    return True, f"{len(rates)} bars from {datetime.fromtimestamp(rates[0]['time'])} to {datetime.fromtimestamp(rates[-1]['time'])}"


def main():
    # Initialize MT5
    if not mt5.initialize():
        print("MT5 initialize() failed, error code:", mt5.last_error())
        quit()
    print("Connected to MT5")

    results = []

    # Loop through all categories and symbols
    for category, symbols in SYMBOL_CATEGORIES.items():
        print(f"\n=== Checking {category} symbols ===")
        for symbol in symbols:
            has_data, info = check_symbol_data(symbol, START_DATE, END_DATE, TIMEFRAME)
            print(f"{symbol}: {'✓' if has_data else '✗'} ({info})")
            results.append({
                "Symbol": symbol,
                "Category": category,
                "HasData": has_data,
                "Info": info
            })

    # Save to CSV
    df = pd.DataFrame(results)
    df.to_csv("available_symbols.csv", index=False)
    print("\nResults saved to available_symbols.csv")

    mt5.shutdown()


if __name__ == "__main__":
    main()
