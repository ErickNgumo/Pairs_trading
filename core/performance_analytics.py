import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats


class PerformanceAnalytics:
    def __init__(self, returns_series):
        self.returns = returns_series.dropna()
        self.cumulative_returns = (1 + self.returns).cumprod()

    def calculate_all_metrics(self):
        """Calculate comprehensive performance metrics"""
        metrics = {}

        # Basic return metrics
        metrics['Total Return'] = self.cumulative_returns.iloc[-1] - 1
        metrics['Annualized Return'] = (1 + metrics['Total Return']) ** (252 / len(self.returns)) - 1
        metrics['Volatility'] = self.returns.std() * np.sqrt(252)

        # Risk-adjusted metrics
        risk_free_rate = 0.02
        excess_returns = self.returns.mean() * 252 - risk_free_rate
        metrics['Sharpe Ratio'] = excess_returns / metrics['Volatility'] if metrics['Volatility'] > 0 else 0

        # Sortino Ratio (using downside deviation)
        downside_returns = self.returns[self.returns < 0]
        downside_std = downside_returns.std() * np.sqrt(252)
        metrics['Sortino Ratio'] = excess_returns / downside_std if downside_std > 0 else 0

        # Calmar Ratio
        max_dd = self.calculate_max_drawdown()
        metrics['Calmar Ratio'] = metrics['Annualized Return'] / abs(max_dd) if max_dd != 0 else 0

        # Drawdown metrics
        metrics['Max Drawdown'] = max_dd
        metrics['Avg Drawdown'] = self.calculate_avg_drawdown()

        # Distribution metrics
        metrics['Skewness'] = stats.skew(self.returns)
        metrics['Kurtosis'] = stats.kurtosis(self.returns)

        # Win/Loss metrics
        winning_trades = self.returns[self.returns > 0]
        losing_trades = self.returns[self.returns < 0]

        metrics['Win Rate'] = len(winning_trades) / len(self.returns) if len(self.returns) > 0 else 0
        metrics['Avg Win'] = winning_trades.mean() if len(winning_trades) > 0 else 0
        metrics['Avg Loss'] = losing_trades.mean() if len(losing_trades) > 0 else 0
        metrics['Profit Factor'] = abs(metrics['Avg Win'] / metrics['Avg Loss']) if metrics['Avg Loss'] != 0 else 0

        # Consistency metrics
        monthly_returns = self.returns.resample('M').apply(lambda x: (1 + x).prod() - 1)
        metrics['Monthly Win Rate'] = len(monthly_returns[monthly_returns > 0]) / len(monthly_returns) if len(
            monthly_returns) > 0 else 0

        return metrics

    def calculate_max_drawdown(self):
        """Calculate maximum drawdown"""
        running_max = self.cumulative_returns.expanding().max()
        drawdown = (self.cumulative_returns - running_max) / running_max
        return drawdown.min()

    def calculate_avg_drawdown(self):
        """Calculate average drawdown"""
        running_max = self.cumulative_returns.expanding().max()
        drawdown = (self.cumulative_returns - running_max) / running_max
        return drawdown[drawdown < 0].mean()

    def plot_performance_dashboard(self, figsize=(16, 12)):
        """Create comprehensive performance dashboard"""
        fig = plt.figure(figsize=figsize)
        gs = fig.add_gridspec(3, 3, hspace=0.3, wspace=0.3)

        # 1. Cumulative Returns
        ax1 = fig.add_subplot(gs[0, :2])
        ax1.plot(self.cumulative_returns.index, (self.cumulative_returns - 1) * 100,
                 linewidth=2, color='blue')
        ax1.set_title('Cumulative Returns (%)', fontsize=14, fontweight='bold')
        ax1.grid(True, alpha=0.3)
        ax1.set_ylabel('Return (%)')

        # 2. Drawdown
        ax2 = fig.add_subplot(gs[1, :2])
        running_max = self.cumulative_returns.expanding().max()
        drawdown = (self.cumulative_returns - running_max) / running_max * 100
        ax2.fill_between(drawdown.index, drawdown, 0, alpha=0.3, color='red')
        ax2.plot(drawdown.index, drawdown, color='red', linewidth=1)
        ax2.set_title('Drawdown (%)', fontsize=14, fontweight='bold')
        ax2.grid(True, alpha=0.3)
        ax2.set_ylabel('Drawdown (%)')

        # 3. Monthly Returns Heatmap
        ax3 = fig.add_subplot(gs[2, :2])
        monthly_returns = self.returns.resample('M').apply(lambda x: (1 + x).prod() - 1)
        monthly_returns_df = monthly_returns.to_frame('Returns')
        monthly_returns_df['Year'] = monthly_returns_df.index.year
        monthly_returns_df['Month'] = monthly_returns_df.index.month

        if len(monthly_returns_df) > 0:
            heatmap_data = monthly_returns_df.pivot(index='Year', columns='Month', values='Returns')
            sns.heatmap(heatmap_data * 100, annot=True, fmt='.1f', cmap='RdYlGn',
                        center=0, ax=ax3, cbar_kws={'label': 'Return (%)'})
            ax3.set_title('Monthly Returns Heatmap (%)', fontsize=14, fontweight='bold')

        # 4. Return Distribution
        ax4 = fig.add_subplot(gs[0, 2])
        ax4.hist(self.returns * 100, bins=50, alpha=0.7, color='skyblue', edgecolor='black')
        ax4.axvline(self.returns.mean() * 100, color='red', linestyle='--',
                    label=f'Mean: {self.returns.mean() * 100:.3f}%')
        ax4.set_title('Return Distribution', fontsize=12, fontweight='bold')
        ax4.set_xlabel('Daily Return (%)')
        ax4.set_ylabel('Frequency')
        ax4.legend()
        ax4.grid(True, alpha=0.3)

        # 5. Rolling Sharpe Ratio
        ax5 = fig.add_subplot(gs[1, 2])
        rolling_sharpe = self.returns.rolling(252).mean() / self.returns.rolling(252).std() * np.sqrt(252)
        ax5.plot(rolling_sharpe.index, rolling_sharpe, color='green', linewidth=2)
        ax5.axhline(y=1, color='red', linestyle='--', alpha=0.7, label='Sharpe = 1')
        ax5.set_title('Rolling Sharpe Ratio (252d)', fontsize=12, fontweight='bold')
        ax5.set_ylabel('Sharpe Ratio')
        ax5.legend()
        ax5.grid(True, alpha=0.3)

        # 6. Key Metrics Table
        ax6 = fig.add_subplot(gs[2, 2])
        ax6.axis('off')

        metrics = self.calculate_all_metrics()
        metrics_text = []
        for key, value in list(metrics.items())[:10]:  # Show first 10 metrics
            if isinstance(value, float):
                if 'Ratio' in key or 'Return' in key or 'Drawdown' in key or 'Rate' in key:
                    metrics_text.append(f"{key}: {value:.3f}")
                else:
                    metrics_text.append(f"{key}: {value:.4f}")
            else:
                metrics_text.append(f"{key}: {value}")

        ax6.text(0.1, 0.9, '\n'.join(metrics_text), transform=ax6.transAxes,
                 fontsize=10, verticalalignment='top', fontfamily='monospace',
                 bbox=dict(boxstyle="round,pad=0.3", facecolor="lightgray", alpha=0.5))
        ax6.set_title('Key Metrics', fontsize=12, fontweight='bold')

        plt.suptitle('Strategy Performance Dashboard', fontsize=16, fontweight='bold', y=0.98)
        plt.tight_layout()
        plt.show()


# Enhanced main execution with risk management
def run_enhanced_backtest():
    """Run enhanced backtest with risk management and detailed analytics"""

    # Initialize backtest
    backtest = PairsBacktest(start_date="2022-01-01", end_date="2024-12-31")

    # Load data
    print("Loading data...")
    backtest.load_data(use_csv=False)

    # Initialize risk manager
    risk_manager = RiskManager(max_position_size=1.0, max_drawdown=0.20)

    # Run backtest
    print("Running enhanced backtest...")
    df = backtest.run_backtest(entry_z=2.0, exit_z=0.5, stop_loss_z=3.0)

    # Calculate dynamic position sizing
    print("Calculating risk-adjusted position sizes...")
    position_sizes = []
    for i in range(len(df)):
        if i < 252:  # Need enough history
            position_sizes.append(0.1)  # Default small size
        else:
            current_vol = df['Strategy_ret'].iloc[max(0, i - 252):i].std()
            size = risk_manager.calculate_position_size(
                df.iloc[:i], current_vol, account_balance=100000
            )
            position_sizes.append(size)

    df['Position_Size'] = position_sizes

    # Recalculate returns with dynamic sizing
    df['Strategy_ret_adjusted'] = df['Strategy_ret'] * df['Position_Size']
    df['Strategy_cumret_adjusted'] = (1 + df['Strategy_ret_adjusted'].fillna(0)).cumprod()

    # Performance analytics
    print("Calculating performance analytics...")
    analytics = PerformanceAnalytics(df['Strategy_ret_adjusted'])
    metrics = analytics.calculate_all_metrics()

    # Print enhanced results
    print("\n" + "=" * 60)
    print("ENHANCED PAIRS TRADING BACKTEST RESULTS")
    print("=" * 60)

    for key, value in metrics.items():
        if isinstance(value, float):
            if 'Return' in key or 'Drawdown' in key or 'Rate' in key:
                print(f"{key:<25}: {value:.2%}")
            else:
                print(f"{key:<25}: {value:.4f}")
        else:
            print(f"{key:<25}: {value}")

    print(f"\nHedge Ratio: {backtest.hedge_ratio:.4f}")
    print(f"Average Position Size: {df['Position_Size'].mean():.2%}")
    print(f"Data Period: {df.index[0].strftime('%Y-%m-%d')} to {df.index[-1].strftime('%Y-%m-%d')}")

    # Plot enhanced results
    analytics.plot_performance_dashboard()

    # Plot original backtest results for comparison
    backtest.plot_results()

    return df, analytics, backtest


# Execute enhanced backtest
if __name__ == "__main__":
    print("Starting Enhanced Pairs Trading Backtest...")
    df, analytics, backtest = run_enhanced_backtest()

    print("\nBacktest completed successfully!")
    print("Check the plots for detailed performance analysis.")