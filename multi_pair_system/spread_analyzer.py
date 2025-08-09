import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.express as px
from datetime import datetime, timedelta
import MetaTrader5 as mt5
from scipy import stats
import warnings

warnings.filterwarnings('ignore')


class SpreadAnalyzer:
    """
    Enhanced spread analyzer with interactive Plotly visualizations
    for identifying optimal z-score entry and exit points
    """

    def __init__(self,
                 start_date: str = "2022-01-01",
                 end_date: str = "2024-12-31",
                 timeframe: int = mt5.TIMEFRAME_H1):
        """
        Initialize the spread analyzer
        """
        self.start_date = start_date
        self.end_date = end_date
        self.timeframe = timeframe
        self.mt5_initialized = False

        # Timeframe mapping for display
        self.timeframe_names = {
            mt5.TIMEFRAME_M1: "1M",
            mt5.TIMEFRAME_M5: "5M",
            mt5.TIMEFRAME_M15: "15M",
            mt5.TIMEFRAME_M30: "30M",
            mt5.TIMEFRAME_H1: "1H",
            mt5.TIMEFRAME_H4: "4H",
            mt5.TIMEFRAME_D1: "1D",
            mt5.TIMEFRAME_W1: "1W",
            mt5.TIMEFRAME_MN1: "1MN"
        }

    def initialize_mt5(self) -> bool:
        """Initialize MT5 connection"""
        if self.mt5_initialized:
            return True

        try:
            if not mt5.initialize():
                print(f"MT5 initialization failed: {mt5.last_error()}")
                return False

            print("MT5 initialized successfully")
            self.mt5_initialized = True
            return True

        except Exception as e:
            print(f"Error initializing MT5: {e}")
            return False

    def shutdown_mt5(self):
        """Shutdown MT5 connection"""
        if self.mt5_initialized:
            mt5.shutdown()
            self.mt5_initialized = False
            print("MT5 connection closed")

    def get_pair_data(self, asset1_symbol: str, asset2_symbol: str, pair_name: str) -> pd.DataFrame:
        """
        Get data from MT5 for a pair of symbols
        """
        try:
            if not self.initialize_mt5():
                print(f"✗ Failed to initialize MT5 for {pair_name}")
                return None

            print(
                f"Downloading {self.timeframe_names.get(self.timeframe, 'Unknown')} data for {pair_name} ({asset1_symbol}/{asset2_symbol})...")

            # Convert date strings to datetime objects
            start_dt = pd.to_datetime(self.start_date)
            end_dt = pd.to_datetime(self.end_date)

            # Get data for both symbols
            rates1 = mt5.copy_rates_range(asset1_symbol, self.timeframe, start_dt, end_dt)
            rates2 = mt5.copy_rates_range(asset2_symbol, self.timeframe, start_dt, end_dt)

            if rates1 is None or len(rates1) == 0:
                print(f"✗ No data for {asset1_symbol}")
                return None

            if rates2 is None or len(rates2) == 0:
                print(f"✗ No data for {asset2_symbol}")
                return None

            # Convert to DataFrames
            df1 = pd.DataFrame(rates1)
            df2 = pd.DataFrame(rates2)

            # Convert time to datetime and set as index
            df1['time'] = pd.to_datetime(df1['time'], unit='s')
            df2['time'] = pd.to_datetime(df2['time'], unit='s')

            df1.set_index('time', inplace=True)
            df2.set_index('time', inplace=True)

            # Align data on common index
            common_index = df1.index.intersection(df2.index)
            if len(common_index) == 0:
                print(f"✗ Failed: {pair_name} - No overlapping timestamps")
                return None

            # Create aligned dataframe
            df = pd.DataFrame({
                'Asset1_Price': df1.loc[common_index, 'close'],
                'Asset2_Price': df2.loc[common_index, 'close'],
                'Asset1_Volume': df1.loc[common_index, 'tick_volume'],
                'Asset2_Volume': df2.loc[common_index, 'tick_volume'],
            }).dropna()

            if len(df) < 100:
                print(f"✗ Failed: {pair_name} - Insufficient data ({len(df)} points)")
                return None

            print(f"✓ Successfully loaded {len(df)} points for {pair_name}")
            return df

        except Exception as e:
            print(f"✗ Error downloading {pair_name}: {str(e)}")
            return None

    def calculate_spread_metrics(self, df: pd.DataFrame, lookback_window: int = 20) -> pd.DataFrame:
        """
        Calculate comprehensive spread metrics
        """
        # Calculate spread (ratio)
        df['spread'] = df['Asset1_Price'] / df['Asset2_Price']

        # Log spread for better stationarity
        df['log_spread'] = np.log(df['spread'])

        # Rolling statistics
        df['spread_mean'] = df['spread'].rolling(window=lookback_window).mean()
        df['spread_std'] = df['spread'].rolling(window=lookback_window).std()
        df['log_spread_mean'] = df['log_spread'].rolling(window=lookback_window).mean()
        df['log_spread_std'] = df['log_spread'].rolling(window=lookback_window).std()

        # Z-scores
        df['z_score'] = (df['spread'] - df['spread_mean']) / df['spread_std']
        df['log_z_score'] = (df['log_spread'] - df['log_spread_mean']) / df['log_spread_std']

        # Bollinger Bands
        df['bb_upper'] = df['spread_mean'] + (2 * df['spread_std'])
        df['bb_lower'] = df['spread_mean'] - (2 * df['spread_std'])

        # Spread percentile rank (normalized)
        df['spread_percentile'] = df['spread'].rolling(window=lookback_window).apply(
            lambda x: stats.percentileofscore(x[:-1], x.iloc[-1]) / 100 if len(x) > 1 else 0.5
        )

        # Returns for both assets
        df['asset1_return'] = df['Asset1_Price'].pct_change()
        df['asset2_return'] = df['Asset2_Price'].pct_change()
        df['spread_return'] = df['spread'].pct_change()

        # Rolling correlation
        df['correlation'] = df['asset1_return'].rolling(window=lookback_window).corr(
            df['asset2_return']
        )

        # Volatility metrics
        df['asset1_vol'] = df['asset1_return'].rolling(window=lookback_window).std()
        df['asset2_vol'] = df['asset2_return'].rolling(window=lookback_window).std()
        df['spread_vol'] = df['spread_return'].rolling(window=lookback_window).std()

        return df

    def analyze_z_score_performance(self, df: pd.DataFrame,
                                    entry_thresholds: list = [1.0, 1.5, 2.0, 2.5, 3.0],
                                    exit_thresholds: list = [0.1, 0.3, 0.5, 0.7, 1.0]) -> pd.DataFrame:
        """
        Analyze performance of different z-score entry/exit combinations
        """
        results = []

        for entry_z in entry_thresholds:
            for exit_z in exit_thresholds:
                if exit_z >= entry_z:  # Skip invalid combinations
                    continue

                # Simulate trading signals
                signals = self.generate_trading_signals(df, entry_z, exit_z)
                performance = self.calculate_signal_performance(df, signals)

                results.append({
                    'entry_z': entry_z,
                    'exit_z': exit_z,
                    'total_trades': performance['total_trades'],
                    'win_rate': performance['win_rate'],
                    'avg_holding_period': performance['avg_holding_period'],
                    'total_return': performance['total_return'],
                    'sharpe_ratio': performance['sharpe_ratio'],
                    'max_drawdown': performance['max_drawdown'],
                    'profit_factor': performance['profit_factor']
                })

        return pd.DataFrame(results).sort_values('sharpe_ratio', ascending=False)

    def generate_trading_signals(self, df: pd.DataFrame, entry_z: float, exit_z: float) -> pd.DataFrame:
        """
        Generate trading signals based on z-score thresholds
        """
        df_signals = df.copy()
        df_signals['position'] = 0
        df_signals['entry_signal'] = 0
        df_signals['exit_signal'] = 0

        current_position = 0

        for i in range(len(df_signals)):
            z_score = df_signals['z_score'].iloc[i]

            if np.isnan(z_score):
                continue

            if current_position == 0:  # No position
                if z_score > entry_z:
                    current_position = -1  # Short spread
                    df_signals.iloc[i, df_signals.columns.get_loc('entry_signal')] = -1
                elif z_score < -entry_z:
                    current_position = 1  # Long spread
                    df_signals.iloc[i, df_signals.columns.get_loc('entry_signal')] = 1

            else:  # Have position
                if (current_position > 0 and z_score > -exit_z) or \
                        (current_position < 0 and z_score < exit_z):
                    df_signals.iloc[i, df_signals.columns.get_loc('exit_signal')] = -current_position
                    current_position = 0

            df_signals.iloc[i, df_signals.columns.get_loc('position')] = current_position

        return df_signals

    def calculate_signal_performance(self, df: pd.DataFrame, signals: pd.DataFrame) -> dict:
        """
        Calculate performance metrics for trading signals
        """
        # Find trade entry and exit points
        entry_points = signals[signals['entry_signal'] != 0].copy()
        exit_points = signals[signals['exit_signal'] != 0].copy()

        if len(entry_points) == 0 or len(exit_points) == 0:
            return {
                'total_trades': 0,
                'win_rate': 0,
                'avg_holding_period': 0,
                'total_return': 0,
                'sharpe_ratio': 0,
                'max_drawdown': 0,
                'profit_factor': 0
            }

        trades = []

        # Match entries with exits
        for i, (entry_time, entry_row) in enumerate(entry_points.iterrows()):
            # Find corresponding exit
            future_exits = exit_points[exit_points.index > entry_time]

            if len(future_exits) > 0:
                exit_time = future_exits.index[0]
                exit_row = future_exits.iloc[0]

                entry_spread = entry_row['spread']
                exit_spread = signals.loc[exit_time, 'spread']
                position = entry_row['entry_signal']

                # Calculate return based on position
                if position > 0:  # Long spread
                    trade_return = (exit_spread - entry_spread) / entry_spread
                else:  # Short spread
                    trade_return = (entry_spread - exit_spread) / entry_spread

                holding_period = (exit_time - entry_time).total_seconds() / 3600  # hours

                trades.append({
                    'entry_time': entry_time,
                    'exit_time': exit_time,
                    'position': position,
                    'entry_spread': entry_spread,
                    'exit_spread': exit_spread,
                    'return': trade_return,
                    'holding_period': holding_period
                })

        if not trades:
            return {
                'total_trades': 0,
                'win_rate': 0,
                'avg_holding_period': 0,
                'total_return': 0,
                'sharpe_ratio': 0,
                'max_drawdown': 0,
                'profit_factor': 0
            }

        trades_df = pd.DataFrame(trades)

        # Calculate metrics
        total_trades = len(trades_df)
        winning_trades = len(trades_df[trades_df['return'] > 0])
        win_rate = winning_trades / total_trades
        avg_holding_period = trades_df['holding_period'].mean()
        total_return = trades_df['return'].sum()

        returns = trades_df['return'].values
        sharpe_ratio = np.mean(returns) / np.std(returns) if np.std(returns) > 0 else 0

        # Calculate drawdown
        cumulative_returns = (1 + trades_df['return']).cumprod()
        running_max = cumulative_returns.cummax()
        drawdown = (cumulative_returns - running_max) / running_max
        max_drawdown = drawdown.min()

        # Profit factor
        gross_profit = trades_df[trades_df['return'] > 0]['return'].sum()
        gross_loss = abs(trades_df[trades_df['return'] < 0]['return'].sum())
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')

        return {
            'total_trades': total_trades,
            'win_rate': win_rate,
            'avg_holding_period': avg_holding_period,
            'total_return': total_return,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'profit_factor': profit_factor
        }

    def plot_comprehensive_spread_analysis(self, asset1_symbol: str, asset2_symbol: str,
                                           pair_name: str, lookback_window: int = 20):
        """
        Create comprehensive interactive Plotly visualization for spread analysis
        """
        # Get data
        df = self.get_pair_data(asset1_symbol, asset2_symbol, pair_name)
        if df is None:
            print("Could not load data for analysis")
            return None

        # Calculate spread metrics
        df = self.calculate_spread_metrics(df, lookback_window)

        # Create subplots
        fig = make_subplots(
            rows=6, cols=1,
            subplot_titles=[
                f'{pair_name} - Asset Prices',
                'Price Spread with Bollinger Bands',
                'Z-Score Analysis with Entry/Exit Levels',
                'Spread Percentile & Correlation',
                'Volatility Analysis',
                'Volume Analysis'
            ],
            vertical_spacing=0.08,
            row_heights=[0.15, 0.2, 0.25, 0.15, 0.15, 0.1]
        )

        # 1. Asset Prices
        fig.add_trace(
            go.Scatter(x=df.index, y=df['Asset1_Price'],
                       name=f'{asset1_symbol}', line=dict(color='blue')),
            row=1, col=1
        )

        fig.add_trace(
            go.Scatter(x=df.index, y=df['Asset2_Price'],
                       name=f'{asset2_symbol}', line=dict(color='red'),
                       yaxis='y2'),
            row=1, col=1
        )

        # 2. Spread with Bollinger Bands
        fig.add_trace(
            go.Scatter(x=df.index, y=df['spread'],
                       name='Price Spread', line=dict(color='purple', width=2)),
            row=2, col=1
        )

        fig.add_trace(
            go.Scatter(x=df.index, y=df['spread_mean'],
                       name='Mean', line=dict(color='orange', dash='dash')),
            row=2, col=1
        )

        fig.add_trace(
            go.Scatter(x=df.index, y=df['bb_upper'],
                       name='BB Upper', line=dict(color='green', dash='dot')),
            row=2, col=1
        )

        fig.add_trace(
            go.Scatter(x=df.index, y=df['bb_lower'],
                       name='BB Lower', line=dict(color='green', dash='dot')),
            row=2, col=1
        )

        # Fill between Bollinger Bands
        fig.add_trace(
            go.Scatter(x=df.index, y=df['bb_upper'],
                       fill=None, mode='lines', line=dict(color='rgba(0,0,0,0)'),
                       showlegend=False),
            row=2, col=1
        )

        fig.add_trace(
            go.Scatter(x=df.index, y=df['bb_lower'],
                       fill='tonexty', mode='lines',
                       line=dict(color='rgba(0,0,0,0)'),
                       fillcolor='rgba(0,255,0,0.1)', name='BB Range'),
            row=2, col=1
        )

        # 3. Z-Score with entry/exit levels
        fig.add_trace(
            go.Scatter(x=df.index, y=df['z_score'],
                       name='Z-Score', line=dict(color='black', width=2)),
            row=3, col=1
        )

        # Entry/Exit levels
        entry_levels = [2.0, -2.0]
        exit_levels = [0.5, -0.5]

        for level in entry_levels:
            fig.add_hline(y=level, line_dash="dash", line_color="red",
                          annotation_text=f"Entry: {level}", row=3, col=1)

        for level in exit_levels:
            fig.add_hline(y=level, line_dash="dot", line_color="green",
                          annotation_text=f"Exit: {level}", row=3, col=1)

        # Zero line
        fig.add_hline(y=0, line_dash="solid", line_color="gray",
                      line_width=1, row=3, col=1)

        # Color background for extreme z-scores
        fig.add_hrect(y0=2, y1=5, fillcolor="rgba(255,0,0,0.1)",
                      layer="below", row=3, col=1)
        fig.add_hrect(y0=-5, y1=-2, fillcolor="rgba(255,0,0,0.1)",
                      layer="below", row=3, col=1)

        # 4. Spread Percentile and Correlation
        fig.add_trace(
            go.Scatter(x=df.index, y=df['spread_percentile'] * 100,
                       name='Spread Percentile', line=dict(color='orange')),
            row=4, col=1
        )

        fig.add_trace(
            go.Scatter(x=df.index, y=df['correlation'] * 100,
                       name='Correlation x100', line=dict(color='brown'),
                       yaxis='y8'),
            row=4, col=1
        )

        # 5. Volatility Analysis
        fig.add_trace(
            go.Scatter(x=df.index, y=df['asset1_vol'] * 100,
                       name=f'{asset1_symbol} Vol%', line=dict(color='blue')),
            row=5, col=1
        )

        fig.add_trace(
            go.Scatter(x=df.index, y=df['asset2_vol'] * 100,
                       name=f'{asset2_symbol} Vol%', line=dict(color='red')),
            row=5, col=1
        )

        fig.add_trace(
            go.Scatter(x=df.index, y=df['spread_vol'] * 100,
                       name='Spread Vol%', line=dict(color='purple')),
            row=5, col=1
        )

        # 6. Volume Analysis
        fig.add_trace(
            go.Bar(x=df.index, y=df['Asset1_Volume'],
                   name=f'{asset1_symbol} Volume', opacity=0.7,
                   marker_color='lightblue'),
            row=6, col=1
        )

        fig.add_trace(
            go.Bar(x=df.index, y=df['Asset2_Volume'],
                   name=f'{asset2_symbol} Volume', opacity=0.7,
                   marker_color='lightcoral', yaxis='y12'),
            row=6, col=1
        )

        # Update layout
        fig.update_layout(
            height=1200,
            title_text=f"{pair_name} - Comprehensive Spread Analysis ({self.timeframe_names.get(self.timeframe, 'Unknown')} Data)",
            title_x=0.5,
            showlegend=True,
            hovermode='x unified'
        )

        # Update y-axes labels
        fig.update_yaxes(title_text="Price", row=1, col=1)
        fig.update_yaxes(title_text="Spread Ratio", row=2, col=1)
        fig.update_yaxes(title_text="Z-Score", row=3, col=1)
        fig.update_yaxes(title_text="Percentile %", row=4, col=1)
        fig.update_yaxes(title_text="Volatility %", row=5, col=1)
        fig.update_yaxes(title_text="Volume", row=6, col=1)

        # Update x-axes
        fig.update_xaxes(title_text="Date", row=6, col=1)

        return fig, df

    def plot_z_score_optimization_heatmap(self, asset1_symbol: str, asset2_symbol: str,
                                          pair_name: str, lookback_window: int = 20):
        """
        Create interactive heatmap showing optimal z-score entry/exit combinations
        """
        # Get data
        df = self.get_pair_data(asset1_symbol, asset2_symbol, pair_name)
        if df is None:
            return None

        # Calculate spread metrics
        df = self.calculate_spread_metrics(df, lookback_window)

        # Analyze z-score performance
        performance_results = self.analyze_z_score_performance(df)

        if performance_results.empty:
            print("No performance results to display")
            return None

        # Create pivot table for heatmap
        pivot_sharpe = performance_results.pivot(index='entry_z', columns='exit_z', values='sharpe_ratio')
        pivot_returns = performance_results.pivot(index='entry_z', columns='exit_z', values='total_return')
        pivot_trades = performance_results.pivot(index='entry_z', columns='exit_z', values='total_trades')
        pivot_winrate = performance_results.pivot(index='entry_z', columns='exit_z', values='win_rate')

        # Create subplots for different metrics
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=[
                'Sharpe Ratio Heatmap',
                'Total Return Heatmap',
                'Number of Trades Heatmap',
                'Win Rate Heatmap'
            ],
            vertical_spacing=0.15,
            horizontal_spacing=0.1
        )

        # Sharpe Ratio Heatmap
        fig.add_trace(
            go.Heatmap(
                z=pivot_sharpe.values,
                x=pivot_sharpe.columns,
                y=pivot_sharpe.index,
                colorscale='RdYlBu_r',
                name='Sharpe Ratio',
                text=np.round(pivot_sharpe.values, 2),
                texttemplate="%{text}",
                textfont={"size": 10},
                showscale=True,
                colorbar=dict(title="Sharpe Ratio", x=0.45)
            ),
            row=1, col=1
        )

        # Total Return Heatmap
        fig.add_trace(
            go.Heatmap(
                z=pivot_returns.values * 100,  # Convert to percentage
                x=pivot_returns.columns,
                y=pivot_returns.index,
                colorscale='RdYlGn',
                name='Total Return %',
                text=np.round(pivot_returns.values * 100, 1),
                texttemplate="%{text}%",
                textfont={"size": 10},
                showscale=True,
                colorbar=dict(title="Total Return %", x=1.02)
            ),
            row=1, col=2
        )

        # Number of Trades Heatmap
        fig.add_trace(
            go.Heatmap(
                z=pivot_trades.values,
                x=pivot_trades.columns,
                y=pivot_trades.index,
                colorscale='Viridis',
                name='# Trades',
                text=pivot_trades.values.astype(int),
                texttemplate="%{text}",
                textfont={"size": 10},
                showscale=True,
                colorbar=dict(title="# Trades", x=0.45, y=0.35)
            ),
            row=2, col=1
        )

        # Win Rate Heatmap
        fig.add_trace(
            go.Heatmap(
                z=pivot_winrate.values * 100,
                x=pivot_winrate.columns,
                y=pivot_winrate.index,
                colorscale='Blues',
                name='Win Rate %',
                text=np.round(pivot_winrate.values * 100, 1),
                texttemplate="%{text}%",
                textfont={"size": 10},
                showscale=True,
                colorbar=dict(title="Win Rate %", x=1.02, y=0.35)
            ),
            row=2, col=2
        )

        # Update layout
        fig.update_layout(
            height=800,
            title_text=f"{pair_name} - Z-Score Entry/Exit Optimization Analysis",
            title_x=0.5,
            showlegend=False
        )

        # Update axes labels
        fig.update_xaxes(title_text="Exit Z-Score", row=1, col=1)
        fig.update_xaxes(title_text="Exit Z-Score", row=1, col=2)
        fig.update_xaxes(title_text="Exit Z-Score", row=2, col=1)
        fig.update_xaxes(title_text="Exit Z-Score", row=2, col=2)

        fig.update_yaxes(title_text="Entry Z-Score", row=1, col=1)
        fig.update_yaxes(title_text="Entry Z-Score", row=1, col=2)
        fig.update_yaxes(title_text="Entry Z-Score", row=2, col=1)
        fig.update_yaxes(title_text="Entry Z-Score", row=2, col=2)

        return fig, performance_results

    def plot_trading_signals_overlay(self, asset1_symbol: str, asset2_symbol: str,
                                     pair_name: str, entry_z: float = 2.0,
                                     exit_z: float = 0.5, lookback_window: int = 20):
        """
        Plot trading signals overlaid on spread and z-score
        """
        # Get data and calculate metrics
        df = self.get_pair_data(asset1_symbol, asset2_symbol, pair_name)
        if df is None:
            return None

        df = self.calculate_spread_metrics(df, lookback_window)
        signals_df = self.generate_trading_signals(df, entry_z, exit_z)

        # Create subplots
        fig = make_subplots(
            rows=3, cols=1,
            subplot_titles=[
                'Price Spread with Trading Signals',
                'Z-Score with Entry/Exit Points',
                'Position & P&L'
            ],
            vertical_spacing=0.1,
            row_heights=[0.4, 0.4, 0.2]
        )

        # 1. Spread with trading signals
        fig.add_trace(
            go.Scatter(x=signals_df.index, y=signals_df['spread'],
                       name='Spread', line=dict(color='blue', width=2)),
            row=1, col=1
        )

        # Entry signals
        entry_long = signals_df[signals_df['entry_signal'] == 1]
        entry_short = signals_df[signals_df['entry_signal'] == -1]

        if len(entry_long) > 0:
            fig.add_trace(
                go.Scatter(x=entry_long.index, y=entry_long['spread'],
                           mode='markers', name='Long Entry',
                           marker=dict(color='green', size=10, symbol='triangle-up')),
                row=1, col=1
            )

        if len(entry_short) > 0:
            fig.add_trace(
                go.Scatter(x=entry_short.index, y=entry_short['spread'],
                           mode='markers', name='Short Entry',
                           marker=dict(color='red', size=10, symbol='triangle-down')),
                row=1, col=1
            )

        # Exit signals
        exits = signals_df[signals_df['exit_signal'] != 0]

        if len(exits) > 0:
            fig.add_trace(
                go.Scatter(x=exits.index, y=exits['spread'],
                           mode='markers', name='Exit',
                           marker=dict(color='orange', size=8, symbol='x')),
                row=1, col=1
            )

        # 2. Z-Score with signals
        fig.add_trace(
            go.Scatter(x=signals_df.index, y=signals_df['z_score'],
                       name='Z-Score', line=dict(color='purple', width=2)),
            row=2, col=1
        )

        # Entry/Exit levels
        fig.add_hline(y=entry_z, line_dash="dash", line_color="red",
                      annotation_text=f"Long Entry: -{entry_z}", row=2, col=1)
        fig.add_hline(y=-entry_z, line_dash="dash", line_color="red",
                      annotation_text=f"Short Entry: +{entry_z}", row=2, col=1)
        fig.add_hline(y=exit_z, line_dash="dot", line_color="green",
                      annotation_text=f"Exit: +{exit_z}", row=2, col=1)
        fig.add_hline(y=-exit_z, line_dash="dot", line_color="green",
                      annotation_text=f"Exit: -{exit_z}", row=2, col=1)
        fig.add_hline(y=0, line_dash="solid", line_color="gray", row=2, col=1)

        # Highlight signal points on z-score
        if len(entry_long) > 0:
            fig.add_trace(
                go.Scatter(x=entry_long.index, y=entry_long['z_score'],
                           mode='markers', name='Long Entry Z',
                           marker=dict(color='green', size=10, symbol='triangle-up'),
                           showlegend=False),
                row=2, col=1
            )

        if len(entry_short) > 0:
            fig.add_trace(
                go.Scatter(x=entry_short.index, y=entry_short['z_score'],
                           mode='markers', name='Short Entry Z',
                           marker=dict(color='red', size=10, symbol='triangle-down'),
                           showlegend=False),
                row=2, col=1
            )

        if len(exits) > 0:
            fig.add_trace(
                go.Scatter(x=exits.index, y=exits['z_score'],
                           mode='markers', name='Exit Z',
                           marker=dict(color='orange', size=8, symbol='x'),
                           showlegend=False),
                row=2, col=1
            )

        # 3. Position and P&L
        fig.add_trace(
            go.Scatter(x=signals_df.index, y=signals_df['position'],
                       name='Position', line=dict(color='brown', width=2),
                       fill='tonexty'),
            row=3, col=1
        )

        # Calculate simple P&L for visualization
        signals_df['pnl'] = 0
        for i in range(1, len(signals_df)):
            if signals_df['position'].iloc[i - 1] != 0:
                spread_change = (signals_df['spread'].iloc[i] - signals_df['spread'].iloc[i - 1]) / \
                                signals_df['spread'].iloc[i - 1]
                signals_df.iloc[i, signals_df.columns.get_loc('pnl')] = signals_df['position'].iloc[
                                                                            i - 1] * spread_change

        signals_df['cumulative_pnl'] = signals_df['pnl'].cumsum()

        # Create secondary y-axis for P&L
        fig.add_trace(
            go.Scatter(x=signals_df.index, y=signals_df['cumulative_pnl'] * 100,
                       name='Cumulative P&L %', line=dict(color='darkgreen', width=2),
                       yaxis='y7'),
            row=3, col=1
        )

        # Update layout
        fig.update_layout(
            height=900,
            title_text=f"{pair_name} - Trading Signals Analysis (Entry: ±{entry_z}, Exit: ±{exit_z})",
            title_x=0.5,
            showlegend=True,
            hovermode='x unified'
        )

        # Update y-axes
        fig.update_yaxes(title_text="Spread Ratio", row=1, col=1)
        fig.update_yaxes(title_text="Z-Score", row=2, col=1)
        fig.update_yaxes(title_text="Position", row=3, col=1)
        fig.update_yaxes(title_text="Cumulative P&L %", secondary_y=True, row=3, col=1)

        # Update x-axes
        fig.update_xaxes(title_text="Date", row=3, col=1)

        return fig, signals_df

    def create_summary_dashboard(self, asset1_symbol: str, asset2_symbol: str,
                                 pair_name: str, lookback_window: int = 20):
        """
        Create a comprehensive dashboard with all analysis
        """
        print(f"Creating comprehensive dashboard for {pair_name}...")

        # Get data
        df = self.get_pair_data(asset1_symbol, asset2_symbol, pair_name)
        if df is None:
            return None

        # Calculate metrics
        df = self.calculate_spread_metrics(df, lookback_window)

        # Analyze optimal parameters
        performance_results = self.analyze_z_score_performance(df)

        # Get best parameters
        if not performance_results.empty:
            best_params = performance_results.iloc[0]
            best_entry_z = best_params['entry_z']
            best_exit_z = best_params['exit_z']
            print(f"Best parameters found: Entry Z = {best_entry_z}, Exit Z = {best_exit_z}")
            print(f"Best Sharpe Ratio: {best_params['sharpe_ratio']:.3f}")
        else:
            best_entry_z, best_exit_z = 2.0, 0.5
            print("Using default parameters: Entry Z = 2.0, Exit Z = 0.5")

        # Create individual plots
        spread_fig, _ = self.plot_comprehensive_spread_analysis(
            asset1_symbol, asset2_symbol, pair_name, lookback_window
        )

        optimization_fig, _ = self.plot_z_score_optimization_heatmap(
            asset1_symbol, asset2_symbol, pair_name, lookback_window
        )

        signals_fig, signals_df = self.plot_trading_signals_overlay(
            asset1_symbol, asset2_symbol, pair_name, best_entry_z, best_exit_z, lookback_window
        )

        # Display all figures
        if spread_fig:
            spread_fig.show()

        if optimization_fig:
            optimization_fig.show()

        if signals_fig:
            signals_fig.show()

        # Print summary statistics
        self.print_analysis_summary(df, performance_results, best_params if not performance_results.empty else None)

        return {
            'data': df,
            'performance_results': performance_results,
            'best_params': best_params if not performance_results.empty else None,
            'signals': signals_df if 'signals_df' in locals() else None
        }

    def print_analysis_summary(self, df: pd.DataFrame, performance_results: pd.DataFrame, best_params: dict = None):
        """
        Print comprehensive analysis summary
        """
        print("\n" + "=" * 80)
        print("SPREAD ANALYSIS SUMMARY")
        print("=" * 80)

        # Basic statistics
        print(f"Data Period: {df.index[0].date()} to {df.index[-1].date()}")
        print(f"Total Data Points: {len(df):,}")
        print(f"Timeframe: {self.timeframe_names.get(self.timeframe, 'Unknown')}")

        print(f"\nSPREAD STATISTICS:")
        print(f"  Mean Spread: {df['spread'].mean():.4f}")
        print(f"  Std Spread: {df['spread'].std():.4f}")
        print(f"  Min Spread: {df['spread'].min():.4f}")
        print(f"  Max Spread: {df['spread'].max():.4f}")
        print(f"  Current Spread: {df['spread'].iloc[-1]:.4f}")

        # Z-score statistics
        print(f"\nZ-SCORE STATISTICS:")
        print(f"  Mean Z-Score: {df['z_score'].mean():.3f}")
        print(f"  Std Z-Score: {df['z_score'].std():.3f}")
        print(f"  Min Z-Score: {df['z_score'].min():.3f}")
        print(f"  Max Z-Score: {df['z_score'].max():.3f}")
        print(f"  Current Z-Score: {df['z_score'].iloc[-1]:.3f}")

        # Extreme z-score frequency
        extreme_high = len(df[df['z_score'] > 2])
        extreme_low = len(df[df['z_score'] < -2])
        total_points = len(df.dropna())

        print(f"\nEXTREME Z-SCORE FREQUENCY:")
        print(f"  Z > +2.0: {extreme_high} times ({extreme_high / total_points * 100:.1f}%)")
        print(f"  Z < -2.0: {extreme_low} times ({extreme_low / total_points * 100:.1f}%)")
        print(
            f"  Total Extreme Events: {extreme_high + extreme_low} ({(extreme_high + extreme_low) / total_points * 100:.1f}%)")

        # Correlation analysis
        avg_correlation = df['correlation'].mean()
        print(f"\nCORRELATION ANALYSIS:")
        print(f"  Average Correlation: {avg_correlation:.3f}")
        print(f"  Min Correlation: {df['correlation'].min():.3f}")
        print(f"  Max Correlation: {df['correlation'].max():.3f}")

        # Best parameters
        if best_params is not None:
            print(f"\nOPTIMAL TRADING PARAMETERS:")
            print(f"  Best Entry Z-Score: ±{best_params['entry_z']:.1f}")
            print(f"  Best Exit Z-Score: ±{best_params['exit_z']:.1f}")
            print(f"  Expected Sharpe Ratio: {best_params['sharpe_ratio']:.3f}")
            print(f"  Expected Total Return: {best_params['total_return']:.2%}")
            print(f"  Expected Win Rate: {best_params['win_rate']:.1%}")
            print(f"  Expected # Trades: {int(best_params['total_trades'])}")
            print(f"  Avg Holding Period: {best_params['avg_holding_period']:.1f} hours")

        # Top 5 parameter combinations
        if not performance_results.empty:
            print(f"\nTOP 5 PARAMETER COMBINATIONS (by Sharpe Ratio):")
            print("-" * 80)
            print(f"{'Entry Z':<8} {'Exit Z':<7} {'Sharpe':<7} {'Return':<8} {'Win Rate':<9} {'Trades':<7}")
            print("-" * 80)

            for i, (_, row) in enumerate(performance_results.head(5).iterrows()):
                print(f"{row['entry_z']:<8.1f} {row['exit_z']:<7.1f} {row['sharpe_ratio']:<7.3f} "
                      f"{row['total_return']:<8.1%} {row['win_rate']:<9.1%} {int(row['total_trades']):<7}")

        print("=" * 80)

    def export_analysis_results(self, results: dict, filename: str = None):
        """
        Export analysis results to Excel
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"spread_analysis_{timestamp}.xlsx"

        try:
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                # Main data
                if 'data' in results and results['data'] is not None:
                    results['data'].to_excel(writer, sheet_name='Spread_Data')

                # Performance results
                if 'performance_results' in results and results['performance_results'] is not None:
                    results['performance_results'].to_excel(writer, sheet_name='Optimization_Results', index=False)

                # Trading signals
                if 'signals' in results and results['signals'] is not None:
                    results['signals'].to_excel(writer, sheet_name='Trading_Signals')

                # Summary statistics
                if 'data' in results and results['data'] is not None:
                    df = results['data']
                    summary_stats = {
                        'Metric': [
                            'Mean Spread', 'Std Spread', 'Min Spread', 'Max Spread',
                            'Mean Z-Score', 'Std Z-Score', 'Min Z-Score', 'Max Z-Score',
                            'Extreme High (>2)', 'Extreme Low (<-2)', 'Avg Correlation'
                        ],
                        'Value': [
                            df['spread'].mean(), df['spread'].std(), df['spread'].min(), df['spread'].max(),
                            df['z_score'].mean(), df['z_score'].std(), df['z_score'].min(), df['z_score'].max(),
                            len(df[df['z_score'] > 2]), len(df[df['z_score'] < -2]), df['correlation'].mean()
                        ]
                    }

                    pd.DataFrame(summary_stats).to_excel(writer, sheet_name='Summary_Statistics', index=False)

            print(f"Analysis results exported to: {filename}")

        except Exception as e:
            print(f"Error exporting results: {e}")

    def __del__(self):
        """Destructor to ensure MT5 is properly shut down"""
        try:
            if hasattr(self, 'mt5_initialized') and self.mt5_initialized:
                self.shutdown_mt5()
        except:
            pass


# Demo functions
def demo_forex_pair_analysis():
    """Demo analysis for a forex pair"""
    analyzer = SpreadAnalyzer(
        start_date="2023-01-01",
        end_date="2024-01-01",
        timeframe=mt5.TIMEFRAME_H4
    )

    try:
        results = analyzer.create_summary_dashboard(
            asset1_symbol='EURUSDz',
            asset2_symbol='GBPUSDz',
            pair_name='EUR/USD vs GBP/USD',
            lookback_window=50
        )

        if results:
            analyzer.export_analysis_results(results)

    finally:
        analyzer.shutdown_mt5()

    return analyzer, results


def demo_commodity_pair_analysis():
    """Demo analysis for a commodity pair"""
    analyzer = SpreadAnalyzer(
        start_date="2023-01-01",
        end_date="2024-01-01",
        timeframe=mt5.TIMEFRAME_D1
    )

    try:
        results = analyzer.create_summary_dashboard(
            asset1_symbol='XAUUSDz',
            asset2_symbol='XAGUSDz',
            pair_name='Gold vs Silver',
            lookback_window=20
        )

        if results:
            analyzer.export_analysis_results(results)

    finally:
        analyzer.shutdown_mt5()

    return analyzer, results


def demo_index_pair_analysis():
    """Demo analysis for an index pair"""
    analyzer = SpreadAnalyzer(
        start_date="2023-01-01",
        end_date="2024-01-01",
        timeframe=mt5.TIMEFRAME_H1
    )

    try:
        results = analyzer.create_summary_dashboard(
            asset1_symbol='USTECz',
            asset2_symbol='US500z',
            pair_name='NASDAQ vs S&P500',
            lookback_window=100
        )

        if results:
            analyzer.export_analysis_results(results)

    finally:
        analyzer.shutdown_mt5()

    return analyzer, results


def custom_pair_analysis():
    """Interactive custom pair analysis"""
    print("Custom Pair Analysis")
    print("===================")

    # Get user input
    asset1 = input("Enter first asset symbol (e.g., EURUSDz): ").strip()
    asset2 = input("Enter second asset symbol (e.g., GBPUSDz): ").strip()
    pair_name = input("Enter pair name (e.g., EUR/USD vs GBP/USD): ").strip()

    # Timeframe selection
    print("\nSelect timeframe:")
    print("1. 1 Hour (H1)")
    print("2. 4 Hours (H4)")
    print("3. Daily (D1)")

    timeframe_choice = input("Enter choice (1-3): ").strip()
    timeframe_map = {
        '1': mt5.TIMEFRAME_H1,
        '2': mt5.TIMEFRAME_H4,
        '3': mt5.TIMEFRAME_D1
    }

    timeframe = timeframe_map.get(timeframe_choice, mt5.TIMEFRAME_H1)

    # Date range
    start_date = input("Enter start date (YYYY-MM-DD) or press Enter for default: ").strip()
    if not start_date:
        start_date = "2023-01-01"

    end_date = input("Enter end date (YYYY-MM-DD) or press Enter for default: ").strip()
    if not end_date:
        end_date = "2024-01-01"

    # Lookback window
    lookback = input("Enter lookback window (default 20): ").strip()
    try:
        lookback_window = int(lookback) if lookback else 20
    except:
        lookback_window = 20

    # Create analyzer
    analyzer = SpreadAnalyzer(
        start_date=start_date,
        end_date=end_date,
        timeframe=timeframe
    )

    try:
        print(f"\nAnalyzing {pair_name}...")
        results = analyzer.create_summary_dashboard(
            asset1_symbol=asset1,
            asset2_symbol=asset2,
            pair_name=pair_name,
            lookback_window=lookback_window
        )

        if results:
            export_choice = input("\nExport results to Excel? (y/n): ").strip().lower()
            if export_choice == 'y':
                analyzer.export_analysis_results(results)

    finally:
        analyzer.shutdown_mt5()

    return analyzer, results


if __name__ == "__main__":
    print("Interactive Spread Analysis with Plotly")
    print("======================================")
    print("Choose analysis type:")
    print("1. Forex Pair Demo (EUR/USD vs GBP/USD)")
    print("2. Commodity Pair Demo (Gold vs Silver)")
    print("3. Index Pair Demo (NASDAQ vs S&P500)")
    print("4. Custom Pair Analysis")

    choice = input("Enter choice (1-4): ").strip()

    if choice == '1':
        analyzer, results = demo_forex_pair_analysis()
    elif choice == '2':
        analyzer, results = demo_commodity_pair_analysis()
    elif choice == '3':
        analyzer, results = demo_index_pair_analysis()
    elif choice == '4':
        analyzer, results = custom_pair_analysis()
    else:
        print("Invalid choice")

    print("\nAnalysis complete! Check the generated plots and exported files.")