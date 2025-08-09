"""
Configuration file for Multi-Pair Trading Strategy
=================================================

This file contains all the configuration parameters and pair definitions
for easy customization without modifying the main code.
"""

from datetime import datetime, timedelta

# =============================================================================
# GENERAL SETTINGS
# =============================================================================

# Backtesting period
START_DATE = "2023-01-01"
END_DATE = "2024-12-31"

# Initial capital per pair (in USD)
INITIAL_CAPITAL = 10000

# Data frequency - Available options:
# "1m", "2m", "5m", "15m", "30m", "60m", "90m", "1h", "1d", "5d", "1wk", "1mo", "3mo"
DATA_INTERVAL = "1d"

# Parallel processing
MAX_WORKERS = 4  # Number of parallel threads for backtesting

# =============================================================================
# TRADING PARAMETERS
# =============================================================================

# Default trading parameters
DEFAULT_PARAMS = {
    'entry_z': 2.0,  # Z-score threshold for entering positions
    'exit_z': 0.5,  # Z-score threshold for exiting positions
    'stop_loss_z': 3.0,  # Z-score threshold for stop loss
    'position_size': 1.0,  # Position size multiplier
    'transaction_cost': 0.0005,  # Transaction cost per trade (0.05%)
    'use_rolling_hedge': True,  # Use rolling hedge ratio vs static
    'hedge_window': 60,  # Window for rolling hedge calculation
    'use_spread_filter': True,  # Enable spread filter
    'spread_threshold': 1.0,  # Spread filter threshold
    'use_atr_filter': True,  # Enable ATR (volatility) filter
    'atr_threshold': 2.0  # ATR filter threshold
}

# Parameter sets for optimization/comparison
PARAMETER_SETS = {
    'Conservative': {
        'entry_z': 2.5,
        'exit_z': 0.7,
        'stop_loss_z': 3.5,
        'position_size': 0.8,
        'transaction_cost': 0.0008
    },

    'Moderate': {
        'entry_z': 2.0,
        'exit_z': 0.5,
        'stop_loss_z': 3.0,
        'position_size': 1.0,
        'transaction_cost': 0.0005
    },

    'Aggressive': {
        'entry_z': 1.5,
        'exit_z': 0.3,
        'stop_loss_z': 2.5,
        'position_size': 1.2,
        'transaction_cost': 0.001
    },

    'High_Frequency': {
        'entry_z': 1.8,
        'exit_z': 0.4,
        'stop_loss_z': 2.8,
        'position_size': 0.9,
        'hedge_window': 30,  # Shorter window for faster adaptation
        'transaction_cost': 0.0015  # Higher costs for frequent trading
    }
}

# =============================================================================
# PAIR DEFINITIONS
# =============================================================================

# Currency pairs (Forex)
CURRENCY_PAIRS = {
    'EUR/USD': ('EURUSDz', 'EURUSDz'),  # Special case - single instrument
    'GBP/USD': ('GBPUSDz', 'GBPUSDz'),
    'USD/JPY': ('USDJPYz', 'USDJPYz'),
    'AUD/USD': ('AUDUSDz', 'AUDUSDz'),
    'USD/CAD': ('USDCADz', 'USDCADz'),
    'EUR/GBP': ('EURGBPz', 'EURGBPz'),
    'USD/CHF': ('USDCHFz', 'USDCHFz'),
    'NZD/USD': ('NZDUSDz', 'NZDUSDz')
}

# Commodity pairs
COMMODITY_PAIRS = {
    'Gold/Silver': ('GC=F', 'SI=F'),
    'Oil/Gas': ('CL=F', 'NG=F'),
    'Copper/Gold': ('HG=F', 'GC=F'),
    'Wheat/Corn': ('ZW=F', 'ZC=F'),
    'Coffee/Sugar': ('KC=F', 'SB=F'),
    'Soybeans/Wheat': ('ZS=F', 'ZW=F'),
    'Platinum/Gold': ('PL=F', 'GC=F'),
    'Cocoa/Coffee': ('CC=F', 'KC=F')
}

# Stock index pairs
INDEX_PAIRS = {
    'SPY/QQQ': ('SPY', 'QQQ'),  # S&P 500 vs NASDAQ
    'DIA/IWM': ('DIA', 'IWM'),  # Dow vs Russell 2000
    'VTI/VEA': ('VTI', 'VEA'),  # US vs International
    'SPY/EFA': ('SPY', 'EFA'),  # US vs European stocks
    'QQQ/IWM': ('QQQ', 'IWM'),  # NASDAQ vs Small Cap
    'VUG/VTV': ('VUG', 'VTV'),  # Growth vs Value
    'VB/VTI': ('VB', 'VTI'),  # Small vs Large Cap
}

# Sector ETF pairs
SECTOR_PAIRS = {
    'Tech/Finance': ('XLK', 'XLF'),
    'Energy/Utilities': ('XLE', 'XLU'),
    'Healthcare/Consumer': ('XLV', 'XLY'),
    'Materials/Industrials': ('XLB', 'XLI'),
    'Real Estate/REIT': ('XLRE', 'VNQ'),
    'Communication/Discretionary': ('XLC', 'XLY'),
    'Staples/Discretionary': ('XLP', 'XLY'),
    'Financials/Real Estate': ('XLF', 'XLRE')
}

# Cryptocurrency pairs
CRYPTO_PAIRS = {
    'BTC/ETH': ('BTC-USD', 'ETH-USD'),
    'BTC/ADA': ('BTC-USD', 'ADA-USD'),
    'ETH/ADA': ('ETH-USD', 'ADA-USD'),
    'BTC/SOL': ('BTC-USD', 'SOL-USD'),
    'ETH/MATIC': ('ETH-USD', 'MATIC-USD'),
    'BTC/AVAX': ('BTC-USD', 'AVAX-USD'),
    'ETH/DOT': ('ETH-USD', 'DOT-USD'),
    'BTC/LUNA': ('BTC-USD', 'LUNA-USD')
}

# Bond pairs
BOND_PAIRS = {
    'Long/Medium Bonds': ('TLT', 'IEF'),
    'Treasury/Corporate': ('TLT', 'LQD'),
    'US/International Bonds': ('BND', 'BNDX'),
    'TIPS/Treasury': ('SCHP', 'GOVT'),
    'High Yield/Treasury': ('HYG', 'TLT'),
    'Muni/Treasury': ('MUB', 'TLT')
}

# Individual stock pairs (same sector)
STOCK_PAIRS = {
    # Technology
    'AAPL/MSFT': ('AAPL', 'MSFT'),
    'GOOGL/META': ('GOOGL', 'META'),
    'AMZN/NFLX': ('AMZN', 'NFLX'),
    'NVDA/AMD': ('NVDA', 'AMD'),
    'TSLA/NIO': ('TSLA', 'NIO'),

    # Finance
    'JPM/BAC': ('JPM', 'BAC'),
    'WFC/C': ('WFC', 'C'),
    'GS/MS': ('GS', 'MS'),

    # Consumer
    'KO/PEP': ('KO', 'PEP'),
    'MCD/SBUX': ('MCD', 'SBUX'),
    'WMT/TGT': ('WMT', 'TGT'),

    # Energy
    'XOM/CVX': ('XOM', 'CVX'),
    'COP/EOG': ('COP', 'EOG'),

    # Healthcare
    'JNJ/PFE': ('JNJ', 'PFE'),
    'UNH/ANTM': ('UNH', 'ANTM')
}

# =============================================================================
# PREDEFINED PAIR COLLECTIONS
# =============================================================================

# Quick test sets
QUICK_TEST_PAIRS = ['Gold/Silver', 'SPY/QQQ', 'Tech/Finance']

CONSERVATIVE_PAIRS = ['Gold/Silver', 'Long/Medium Bonds', 'VUG/VTV', 'KO/PEP']

AGGRESSIVE_PAIRS = ['BTC/ETH', 'TSLA/NIO', 'Oil/Gas', 'NVDA/AMD']

DIVERSIFIED_PORTFOLIO = [
    'Gold/Silver',  # Commodities
    'SPY/QQQ',  # Indices
    'Tech/Finance',  # Sectors
    'AAPL/MSFT',  # Stocks
    'TLT/IEF'  # Bonds
]

# All available pairs combined
ALL_PAIRS = {
    **CURRENCY_PAIRS,
    **COMMODITY_PAIRS,
    **INDEX_PAIRS,
    **SECTOR_PAIRS,
    **CRYPTO_PAIRS,
    **BOND_PAIRS,
    **STOCK_PAIRS
}

# =============================================================================
# ANALYSIS SETTINGS
# =============================================================================

# Risk-free rate for Sharpe ratio calculation
RISK_FREE_RATE = 0.02  # 2% annual

# Performance metrics to track
METRICS = [
    'Total Return',
    'Annualized Return',
    'Volatility',
    'Sharpe Ratio',
    'Sortino Ratio',
    'Calmar Ratio',
    'Max Drawdown',
    'Win Rate',
    'Total Trades',
    'Profit Factor'
]

# Export settings
EXPORT_SETTINGS = {
    'include_individual_sheets': True,
    'max_individual_pairs': 10,  # Top N pairs to include as separate sheets
    'export_charts': False,  # Export charts as images (requires additional setup)
    'decimal_places': 4
}

# Plotting settings
PLOT_SETTINGS = {
    'figsize': (16, 12),
    'style': 'seaborn-v0_8',  # matplotlib style
    'color_palette': 'viridis',
    'save_plots': False,
    'plot_format': 'png',  # png, pdf, svg
    'dpi': 300
}

# =============================================================================
# VALIDATION RULES
# =============================================================================

# Minimum data requirements
MIN_DATA_POINTS = 100
MIN_TRADES = 5

# Valid parameter ranges for optimization
PARAM_RANGES = {
    'entry_z': (1.0, 3.0, 0.25),
    'exit_z': (0.1, 1.0, 0.1),
    'stop_loss_z': (2.0, 4.0, 0.25),
    'position_size': (0.5, 2.0, 0.25),
    'hedge_window': (20, 120, 20)
}


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_pairs_by_category(category):
    """Get pairs by category name"""
    categories = {
        'currency': CURRENCY_PAIRS,
        'commodity': COMMODITY_PAIRS,
        'index': INDEX_PAIRS,
        'sector': SECTOR_PAIRS,
        'crypto': CRYPTO_PAIRS,
        'bond': BOND_PAIRS,
        'stock': STOCK_PAIRS
    }
    return categories.get(category.lower(), {})


def get_predefined_set(set_name):
    """Get predefined pair collection"""
    sets = {
        'quick': QUICK_TEST_PAIRS,
        'conservative': CONSERVATIVE_PAIRS,
        'aggressive': AGGRESSIVE_PAIRS,
        'diversified': DIVERSIFIED_PORTFOLIO
    }
    return sets.get(set_name.lower(), [])


def validate_parameters(params):
    """Validate parameter ranges"""
    valid = True
    for param, value in params.items():
        if param in PARAM_RANGES:
            min_val, max_val, _ = PARAM_RANGES[param]
            if not (min_val <= value <= max_val):
                print(f"Warning: {param}={value} outside recommended range [{min_val}, {max_val}]")
                valid = False
    return valid


def get_recommended_params_for_category(category):
    """Get recommended parameters for different asset categories"""
    recommendations = {
        'crypto': {
            'entry_z': 2.2,
            'exit_z': 0.6,
            'stop_loss_z': 3.2,
            'transaction_cost': 0.001,
            'hedge_window': 30
        },
        'forex': {
            'entry_z': 1.8,
            'exit_z': 0.4,
            'stop_loss_z': 2.8,
            'transaction_cost': 0.0002,
            'hedge_window': 80
        },
        'commodity': {
            'entry_z': 2.0,
            'exit_z': 0.5,
            'stop_loss_z': 3.0,
            'transaction_cost': 0.0005,
            'hedge_window': 60
        },
        'stock': {
            'entry_z': 1.9,
            'exit_z': 0.4,
            'stop_loss_z': 2.9,
            'transaction_cost': 0.0003,
            'hedge_window': 50
        }
    }
    return recommendations.get(category.lower(), DEFAULT_PARAMS)


# =============================================================================
# CONFIGURATION VALIDATION
# =============================================================================

def validate_config():
    """Validate configuration settings"""
    print("Validating configuration...")

    # Check date format
    try:
        datetime.strptime(START_DATE, '%Y-%m-%d')
        datetime.strptime(END_DATE, '%Y-%m-%d')
        print("✓ Date format valid")
    except ValueError:
        print("✗ Invalid date format. Use YYYY-MM-DD")
        return False

    # Check if end date is after start date
    if START_DATE >= END_DATE:
        print("✗ End date must be after start date")
        return False

    # Validate parameters
    valid_params = validate_parameters(DEFAULT_PARAMS)
    if valid_params:
        print("✓ Default parameters valid")

    # Check pair definitions
    total_pairs = len(ALL_PAIRS)
    print(f"✓ Total pairs defined: {total_pairs}")

    print("Configuration validation complete!")
    return True


if __name__ == "__main__":
    validate_config()

    print(f"\nConfiguration Summary:")
    print(f"Period: {START_DATE} to {END_DATE}")
    print(f"Initial Capital: ${INITIAL_CAPITAL:,}")
    print(f"Data Interval: {DATA_INTERVAL}")
    print(f"Total Available Pairs: {len(ALL_PAIRS)}")
    print(f"Currency Pairs: {len(CURRENCY_PAIRS)}")
    print(f"Commodity Pairs: {len(COMMODITY_PAIRS)}")
    print(f"Stock Pairs: {len(STOCK_PAIRS)}")
    print(f"Crypto Pairs: {len(CRYPTO_PAIRS)}")