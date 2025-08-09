import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import statsmodels.api as sm
import warnings

warnings.filterwarnings('ignore')

from .data_loader import load_pairs_data, load_from_csv
from .spread_analysis import calculate_spread, calculate_cointegration_score
from .signal_generator import generate_signals, calculate_position_metrics

class PairsBacktest:
    def __init__(self, start_date="2022-01-01", end_date="2024-12-31", initial_capital=10000):
        self.start_date = start_date
        self.end_date = end_date
        self.df = None
        self.asset1 = None
        self.asset2 = None
        self.hedge_ratio = None
        self.results = {}
        self.initial_capital = initial_capital  # starting capital in dollars

    # -------------------- Data Loading --------------------
    def load_data(self, use_csv=True):
        """Load historical data and set asset names dynamically, normalize to avoid scale issues"""
        if use_csv:
            try:
                self.df = load_from_csv()
                self.df = self.df.loc[self.start_date:self.end_date]
            except:
                self.df = load_pairs_data(self.start_date, self.end_date)
        else:
            self.df = load_pairs_data(self.start_date, self.end_date)

        print(f"Loaded {len(self.df)} data points")

        # Detect first two columns as assets
        cols = list(self.df.columns)
        if len(cols) < 2:
            raise ValueError("Data must have at least 2 columns for asset prices")

        self.asset1, self.asset2 = cols[0], cols[1]

        # ===== NORMALIZATION STEP =====
        # Normalize both series to start at 1 (or 100) to avoid scale differences
        for col in [self.asset1, self.asset2]:
            first_valid = self.df[col].iloc[0]
            if first_valid != 0:
                self.df[col] = self.df[col] / first_valid  # normalized to 1
            else:
                raise ValueError(f"First value of {col} is zero, cannot normalize")

        return self.df

    # -------------------- Backtest Core --------------------
    def run_backtest(self,
                     entry_z=2.0,
                     exit_z=0.5,
                     stop_loss_z=3.0,
                     position_size=1.0,
                     transaction_cost=0.0005,
                     use_rolling_hedge=True,
                     hedge_window=60,
                     use_spread_filter=True,
                     spread_threshold=1.0,
                     use_atr_filter=True,
                     atr_threshold=2.0):
        """Run complete backtest with optional filters"""

        # Step 1: Calculate static spread and hedge ratio
        self.df, self.hedge_ratio = calculate_spread(self.df)

        # Step 2: Choose hedge mode (rolling vs static)
        if use_rolling_hedge:
            self.calculate_rolling_hedge(hedge_window)
            self.df['Hedge_Ratio'] = self.df['Rolling_Hedge'].fillna(method='bfill')
        else:
            self.df['Hedge_Ratio'] = self.hedge_ratio  # fallback to static

        # Step 3: Compute spread with chosen hedge ratio
        self.df['Spread'] = self.df[self.asset1] - self.df['Hedge_Ratio'] * self.df[self.asset2]
        self.df['Spread_ret'] = self.df['Spread'].pct_change()

        # Step 4: Cointegration check
        calculate_cointegration_score(self.df)

        # Step 5: Generate signals
        self.df = generate_signals(self.df, entry_z, exit_z, stop_loss_z)

        # Step 6: Apply Spread Filter
        if use_spread_filter:
            spread_std = self.df['Spread'].rolling(60).std()
            self.df['Valid_Trade'] = abs(self.df['Spread']) > spread_std * spread_threshold
        else:
            self.df['Valid_Trade'] = True

        # Step 7: Apply ATR Filter
        if use_atr_filter:
            self.df['ATR'] = self.df['Spread'].rolling(14).apply(lambda x: x.max() - x.min())
            atr_median = self.df['ATR'].median()
            self.df['Valid_Vol'] = self.df['ATR'] < atr_median * atr_threshold
        else:
            self.df['Valid_Vol'] = True

        # Combine filters → cancel invalid signals
        self.df.loc[~(self.df['Valid_Trade'] & self.df['Valid_Vol']), 'Signal'] = 0

        # Step 8: Position metrics
        self.df = calculate_position_metrics(self.df)

        # Step 9: Calculate returns dynamically for both assets
        self.df[f'{self.asset1}_ret'] = self.df[self.asset1].pct_change()
        self.df[f'{self.asset2}_ret'] = self.df[self.asset2].pct_change()

        self.df[f'{self.asset1}_cumret'] = (1 + self.df[f'{self.asset1}_ret'].fillna(0)).cumprod()
        self.df[f'{self.asset2}_cumret'] = (1 + self.df[f'{self.asset2}_ret'].fillna(0)).cumprod()

        # Strategy returns (transaction costs applied)
        # Calculate hedged return = long asset1 - hedge_ratio * short asset2
        hedged_ret = self.df[f'{self.asset1}_ret'] - self.df['Hedge_Ratio'] * self.df[f'{self.asset2}_ret']

        # Apply position signal and position size
        self.df['Strategy_ret'] = self.df['Position'].shift(1) * hedged_ret * position_size

        position_changes = self.df['Position'].diff().abs()
        transaction_costs = position_changes * transaction_cost
        self.df['Strategy_ret'] = self.df['Strategy_ret'] - transaction_costs

        # Cumulative returns and equity
        self.df['Strategy_cumret'] = (1 + self.df['Strategy_ret'].fillna(0)).cumprod()
        self.df['Strategy_equity'] = self.df['Strategy_cumret'] * self.initial_capital
        self.df[f'{self.asset1}_equity'] = self.df[f'{self.asset1}_cumret'] * self.initial_capital
        self.df[f'{self.asset2}_equity'] = self.df[f'{self.asset2}_cumret'] * self.initial_capital

        # Step 10: Calculate performance metrics
        self.calculate_performance_metrics()

        return self.df

    # -------------------- Rolling Hedge --------------------
    def calculate_rolling_hedge(self, window=60):
        """Compute rolling hedge ratio using OLS on a moving window"""
        hedge_ratios = []
        for i in range(len(self.df)):
            if i < window:
                hedge_ratios.append(np.nan)
            else:
                window_df = self.df.iloc[i - window:i]
                X = sm.add_constant(window_df[self.asset2])
                model = sm.OLS(window_df[self.asset1], X).fit()
                hedge_ratios.append(model.params[self.asset2])
        self.df['Rolling_Hedge'] = hedge_ratios

    # -------------------- Performance Metrics --------------------
    def calculate_performance_metrics(self):
        """Enhanced performance metrics with realistic Sharpe and extra ratios"""
        # Use equity % changes instead of spread-only returns
        equity = self.df['Strategy_equity']
        equity_returns = equity.pct_change().dropna()

        # --- Detect frequency ---
        freq = pd.infer_freq(self.df.index) or "D"
        if "H" in freq:
            periods_per_year = 24 * 252
        elif "T" in freq or "min" in freq:
            periods_per_year = 60 * 24 * 252
        else:
            periods_per_year = 252

        # --- Total & Annualized Return ---
        total_return = equity.iloc[-1] / equity.iloc[0] - 1
        days = (self.df.index[-1] - self.df.index[0]).days
        years = days / 365.25
        annualized_return = (1 + total_return) ** (1 / years) - 1

        # --- Volatility ---
        volatility = equity_returns.std() * np.sqrt(periods_per_year)

        # --- Sharpe Ratio (equity-based) ---
        risk_free_rate = 0.02
        sharpe_ratio = (annualized_return - risk_free_rate) / volatility if volatility > 0 else 0

        # --- Sortino Ratio (downside risk only) ---
        downside_returns = equity_returns[equity_returns < 0]
        downside_vol = downside_returns.std() * np.sqrt(periods_per_year)
        sortino_ratio = (annualized_return - risk_free_rate) / downside_vol if downside_vol > 0 else 0

        # --- Drawdown & Calmar/MAR ---
        running_max = equity.expanding().max()
        drawdown = (equity - running_max) / running_max
        max_drawdown = drawdown.min()
        calmar_ratio = annualized_return / abs(max_drawdown) if max_drawdown != 0 else 0

        # --- Trade Stats ---
        trade_returns = []
        trades = self.df[self.df['Entry'] | self.df['Exit']].copy()
        if len(trades) > 1:
            for i in range(0, len(trades) - 1, 2):
                if i + 1 < len(trades):
                    entry_idx = trades.index[i]
                    exit_idx = trades.index[i + 1]
                    trade_ret = self.df.loc[entry_idx:exit_idx, 'Strategy_ret'].sum()
                    trade_returns.append(trade_ret)

        win_rate = len([r for r in trade_returns if r > 0]) / len(trade_returns) if trade_returns else 0
        avg_win = np.mean([r for r in trade_returns if r > 0]) if trade_returns else 0
        avg_loss = np.mean([r for r in trade_returns if r < 0]) if trade_returns else 0
        profit_factor = abs(avg_win / avg_loss) if avg_loss != 0 else 0

        # --- Max Win/Loss Streaks ---
        max_win_streak = max_loss_streak = 0
        current_win_streak = current_loss_streak = 0
        for r in trade_returns:
            if r > 0:
                current_win_streak += 1
                max_win_streak = max(max_win_streak, current_win_streak)
                current_loss_streak = 0
            else:
                current_loss_streak += 1
                max_loss_streak = max(max_loss_streak, current_loss_streak)
                current_win_streak = 0

        # --- Save results ---
        self.results = {
            'Total Return': f"{total_return:.2%}",
            'Annualized Return': f"{annualized_return:.2%}",
            'Volatility': f"{volatility:.2%}",
            'Sharpe Ratio': f"{sharpe_ratio:.2f}",
            'Sortino Ratio': f"{sortino_ratio:.2f}",
            'Calmar Ratio': f"{calmar_ratio:.2f}",
            'Max Drawdown': f"{max_drawdown:.2%}",
            'Win Rate': f"{win_rate:.2%}",
            'Total Trades': len(trade_returns),
            'Profit Factor': f"{profit_factor:.2f}",
            'Avg Win': f"{avg_win:.4f}",
            'Avg Loss': f"{avg_loss:.4f}",
            'Max Win Streak': max_win_streak,
            'Max Loss Streak': max_loss_streak
        }

        print(f"\n[Info] Detected frequency: {freq} -> {periods_per_year} periods/year")

    # -------------------- Results Printing --------------------
    def print_results(self):
        print("\n" + "=" * 50)
        print("PAIRS TRADING BACKTEST RESULTS")
        print("=" * 50)
        for key, value in self.results.items():
            print(f"{key:<20}: {value}")

        final_equity = self.df['Strategy_equity'].iloc[-1]
        print(f"\nFinal Equity: ${final_equity:,.2f}")
        print(f"Hedge Ratio: {self.hedge_ratio:.4f}")
        print(f"Data Period: {self.df.index[0].strftime('%Y-%m-%d')} to {self.df.index[-1].strftime('%Y-%m-%d')}")

    # -------------------- Plot Results --------------------
    def plot_results(self, figsize=(15, 12)):
        fig, axes = plt.subplots(2, 2, figsize=figsize)
        fig.suptitle(f'Pairs Trading Strategy - {self.asset1}/{self.asset2}', fontsize=16)

        # Price series
        ax1 = axes[0, 0]
        ax1.plot(self.df.index, self.df[self.asset1], label=self.asset1, alpha=0.7)
        ax1_twin = ax1.twinx()
        ax1_twin.plot(self.df.index, self.df[self.asset2], label=self.asset2, color='orange', alpha=0.7)
        ax1.set_title('Price Series')
        ax1.legend(loc='upper left')
        ax1_twin.legend(loc='upper right')
        ax1.grid(True, alpha=0.3)

        # Z-score plot
        ax2 = axes[0, 1]
        ax2.plot(self.df.index, self.df['Zscore'], label='Z-Score', color='purple')
        ax2.axhline(y=2, color='red', linestyle='--', alpha=0.7, label='Entry Threshold')
        ax2.axhline(y=-2, color='red', linestyle='--', alpha=0.7)
        ax2.axhline(y=0.5, color='green', linestyle='--', alpha=0.7, label='Exit Threshold')
        ax2.axhline(y=-0.5, color='green', linestyle='--', alpha=0.7)
        ax2.set_title('Z-Score and Trading Thresholds')
        ax2.legend()
        ax2.grid(True, alpha=0.3)

        # Equity curve
        ax3 = axes[1, 0]
        ax3.plot(self.df.index, self.df['Strategy_equity'],
                 label='Strategy Equity ($)', linewidth=2, color='blue')
        ax3.plot(self.df.index, self.df[f'{self.asset1}_equity'],
                 label=f'{self.asset1} Equity ($)', alpha=0.7, color='green')
        ax3.plot(self.df.index, self.df[f'{self.asset2}_equity'],
                 label=f'{self.asset2} Equity ($)', alpha=0.7, color='orange')
        ax3.set_title('Equity Curve ($)')
        ax3.legend()
        ax3.grid(True, alpha=0.3)

        # Positions & signals
        ax4 = axes[1, 1]
        positions = self.df['Position']
        ax4.fill_between(self.df.index, 0, positions, alpha=0.3,
                         color='blue', label='Position')

        entries = self.df[self.df['Entry']]
        exits = self.df[self.df['Exit']]

        if len(entries) > 0:
            ax4.scatter(entries.index, entries['Position'],
                        color='green', marker='^', s=50, label='Entry', zorder=5)
        if len(exits) > 0:
            ax4.scatter(exits.index, [0] * len(exits),
                        color='red', marker='v', s=50, label='Exit', zorder=5)

        ax4.set_title('Trading Positions')
        ax4.set_ylim(-1.5, 1.5)
        ax4.legend()
        ax4.grid(True, alpha=0.3)

        plt.tight_layout()
        plt.show()
