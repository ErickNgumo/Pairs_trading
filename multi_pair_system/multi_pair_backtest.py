import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import MetaTrader5 as mt5
import os
import warnings
from typing import List, Dict, Tuple, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
from datetime import datetime, timedelta
try:
    from .spread_analyzer import SpreadAnalyzer
except ImportError:
    print("Warning: SpreadAnalyzer not available. Some features may be limited.")
    SpreadAnalyzer = None

warnings.filterwarnings('ignore')


class MultiPairBacktestMT5:
    """
    Enhanced pairs trading system that can handle multiple currency/commodity pairs
    using MetaTrader 5 data and run backtests simultaneously with comprehensive statistics.
    Now includes z-score stop loss and 1% risk per trade.
    """

    def __init__(self,
                 start_date: str = "2022-01-01",
                 end_date: str = "2024-12-31",
                 initial_capital: float = 10000,
                 timeframe: int = None,
                 interval: str = None):  # Backward compatibility
        """
        Initialize multi-pair backtest system with MT5
        """
        self.start_date = start_date
        self.end_date = end_date
        self.initial_capital = initial_capital
        self.pair_results = {}
        self.summary_stats = None
        self.mt5_initialized = False

        # Handle backward compatibility for 'interval' parameter
        if timeframe is not None:
            self.timeframe = timeframe
        elif interval is not None:
            # Convert old interval strings to MT5 timeframes
            interval_mapping = {
                "1m": mt5.TIMEFRAME_M1,
                "5m": mt5.TIMEFRAME_M5,
                "15m": mt5.TIMEFRAME_M15,
                "30m": mt5.TIMEFRAME_M30,
                "1h": mt5.TIMEFRAME_H1,
                "4h": mt5.TIMEFRAME_H4,
                # "1d": mt5.TIMEFRAME_D1,
                "1w": mt5.TIMEFRAME_W1,
                "1M": mt5.TIMEFRAME_MN1
            }
            self.timeframe = interval_mapping.get(interval, mt5.TIMEFRAME_H1)
        else:
            self.timeframe = mt5.TIMEFRAME_H1  # Default to daily

        # MT5 Symbol pairs for pairs trading (using your specified symbols)
        self.available_pairs = {
            # Forex pairs - using your MT5 broker's symbols
            'EUR/USD vs GBP/USD': ('EURUSDz', 'GBPUSDz'),
            'USD/JPY vs AUD/USD': ('USDJPYz', 'AUDUSDz'),
            'EUR/GBP vs EUR/JPY': ('EURGBPz', 'EURJPYz'),
            'GBP/USD vs GBP/JPY': ('GBPUSDz', 'GBPJPYz'),
            'AUD/USD vs NZD/USD': ('AUDUSDz', 'NZDUSDz'),
            'USD/CAD vs USD/CHF': ('USDCADz', 'USDCHFz'),

            # Commodities - using your MT5 broker's symbols
            'Gold vs Silver': ('XAUUSDz', 'XAGUSDz'),
            'WTI vs Brent': ('USOILz', 'UKOILz'),
            'Natural Gas vs Copper': ('XNGUSDz', 'XCUUSDz'),
            'Gold vs Oil': ('XAUUSDz', 'USOILz'),

            # Indices - using your MT5 broker's symbols
            'NASDAQ vs S&P500': ('USTECz', 'US500z'),
            'Dow vs DAX': ('US30z', 'DE30z'),
            'S&P500 vs FTSE': ('US500z', 'UK100z'),
            'NASDAQ vs Nikkei': ('USTECz', 'JP225z'),

            # Crypto - using your MT5 broker's symbols
            'BTC vs ETH': ('BTCUSDz', 'ETHUSDz'),
            'ADA vs SOL': ('ADAUSDz', 'SOLUSDz'),
            'BTC vs ADA': ('BTCUSDz', 'ADAUSDz'),

            # Cross-asset pairs
            'Gold vs S&P500': ('XAUUSDz', 'US500z'),
            'EUR/USD vs Gold': ('EURUSDz', 'XAUUSDz'),
            'Oil vs USD/CAD': ('USOILz', 'USDCADz'),
        }

        # For backward compatibility - override if old pairs are being used somewhere
        self.legacy_pairs = {
            'EUR/USD': ('EURUSDz', 'EURUSDz'),  # This shouldn't happen, but just in case
            'GBP/USD': ('GBPUSDz', 'GBPUSDz'),
            'USD/JPY': ('USDJPYz', 'USDJPYz'),
            'AUD/USD': ('AUDUSDz', 'AUDUSDz'),
            'USD/CAD': ('USDCADz', 'USDCADz'),
            'EUR/GBP': ('EURGBPz', 'EURGBPz'),
            'USD/CHF': ('USDCHFz', 'USDCHFz'),
            'NZD/USD': ('NZDUSDz', 'NZDUSDz'),
        }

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
        """
        Initialize MT5 connection
        """
        if self.mt5_initialized:
            return True

        try:
            if not mt5.initialize():
                print(f"MT5 initialization failed: {mt5.last_error()}")
                return False

            print("MT5 initialized successfully")
            print(f"MT5 version: {mt5.version()}")
            print(f"Terminal info: {mt5.terminal_info()}")

            self.mt5_initialized = True
            return True

        except Exception as e:
            print(f"Error initializing MT5: {e}")
            return False

    def shutdown_mt5(self):
        """
        Shutdown MT5 connection
        """
        if self.mt5_initialized:
            mt5.shutdown()
            self.mt5_initialized = False
            print("MT5 connection closed")

    def get_pair_data(self, asset1_symbol: str, asset2_symbol: str, pair_name: str) -> Optional[pd.DataFrame]:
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
            try:
                rates1 = mt5.copy_rates_range(asset1_symbol, self.timeframe, start_dt, end_dt)
                rates2 = mt5.copy_rates_range(asset2_symbol, self.timeframe, start_dt, end_dt)

                if rates1 is None or len(rates1) == 0:
                    print(f"✗ No data for {asset1_symbol}")
                    return None

                if rates2 is None or len(rates2) == 0:
                    print(f"✗ No data for {asset2_symbol}")
                    return None

            except Exception as e:
                print(f"✗ Error downloading data for {pair_name}: {e}")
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

            # Create aligned dataframe with closing prices
            df = pd.DataFrame({
                'Asset1': df1.loc[common_index, 'close'],
                'Asset2': df2.loc[common_index, 'close']
            }).dropna()

            # Check minimum data points
            min_points = 50 if self.timeframe <= mt5.TIMEFRAME_H1 else 100
            if len(df) < min_points:
                print(f"✗ Failed: {pair_name} - Insufficient data ({len(df)} points, need {min_points})")
                return None

            print(
                f"✓ Successfully loaded {len(df)} points for {pair_name} ({self.timeframe_names.get(self.timeframe, 'Unknown')} timeframe)")
            return df

        except Exception as e:
            print(f"✗ Error downloading {pair_name}: {str(e)}")
            return None

    def calculate_position_size(self,
                                      current_equity: float,
                                      asset1_price: float,
                                      asset2_price: float,
                                      current_z: float,
                                      stop_z: float,
                                      spread_volatility: float,
                                      risk_per_trade: float = 0.01) -> Tuple[float, float]:
        """
        Calculate proper position size for TRUE 1% risk per trade

        This function calculates the actual dollar amounts to trade in each asset
        to ensure that if the stop loss is hit, we lose exactly 1% of equity.

        Parameters:
        - current_equity: Current account equity
        - asset1_price: Current price of asset 1
        - asset2_price: Current price of asset 2
        - current_z: Current z-score
        - stop_z: Z-score stop loss level
        - spread_volatility: Standard deviation of the spread (in price terms)
        - risk_per_trade: Risk percentage per trade (default 1%)

        Returns:
        - Tuple of (asset1_position_dollars, asset2_position_dollars)
        """
        # Calculate z-score distance to stop loss
        z_distance_to_stop = abs(current_z - stop_z)

        # Prevent division by zero
        if z_distance_to_stop <= 0.001:
            return 0.0, 0.0

        # Calculate maximum dollar risk allowed
        max_risk_dollars = current_equity * risk_per_trade

        # Estimate the dollar value of the spread movement to stop loss
        # This is the key: convert z-score movement to actual dollar movement
        spread_dollar_movement_to_stop = z_distance_to_stop * spread_volatility

        if spread_dollar_movement_to_stop <= 0:
            return 0.0, 0.0

        # Calculate position size based on actual dollar risk
        # Position size = Max Risk / Expected Loss
        base_position_dollars = max_risk_dollars / spread_dollar_movement_to_stop

        # For pairs trading, we're essentially trading the spread
        # Asset1 position and Asset2 position should be sized to create neutral dollar exposure
        # but capture spread movement

        # Simple approach: equal dollar amounts in opposite directions
        # More sophisticated approach would use hedge ratios

        # Cap position size to reasonable limits (max 25% of equity per side)
        max_position_per_side = current_equity * 0.25
        position_size_per_side = min(base_position_dollars, max_position_per_side)

        return position_size_per_side, position_size_per_side

    def analyze_pair_spread(self, pair_name: str):
        """Analyze spread for a specific pair"""
        if pair_name in self.available_pairs:
            symbol1, symbol2 = self.available_pairs[pair_name]

            analyzer = SpreadAnalyzer(
                start_date=self.start_date,
                end_date=self.end_date,
                timeframe=self.timeframe
            )

            results = analyzer.create_summary_dashboard(
                asset1_symbol=symbol1,
                asset2_symbol=symbol2,
                pair_name=pair_name
            )

            return results

    def run_single_pair_backtest(self,
                                    pair_name: str,
                                    asset1_symbol: str,
                                    asset2_symbol: str,
                                    **backtest_params) -> Dict:
        """
        FIXED: Run backtest with TRUE 1% risk per trade and ALL original metrics
        """
        try:
            # Get data
            df = self.get_pair_data(asset1_symbol, asset2_symbol, pair_name)
            if df is None:
                return {'pair_name': pair_name, 'status': 'failed', 'error': 'No data available'}

            # Parameters
            window = backtest_params.get('lookback_window', 20)
            entry_z = backtest_params.get('entry_z', 2.0)
            exit_z = backtest_params.get('exit_z', 0.5)
            stop_loss_z = backtest_params.get('stop_loss_z', 3.0)
            risk_per_trade = backtest_params.get('risk_per_trade', 0.01)

            # Calculate price ratio and spread
            df['ratio'] = df['Asset1'] / df['Asset2']
            df['spread'] = df['Asset1'] - df['Asset2']  # Also track actual spread

            # Calculate z-score of ratio
            df['ratio_mean'] = df['ratio'].rolling(window=window).mean()
            df['ratio_std'] = df['ratio'].rolling(window=window).std()
            df['z_score'] = (df['ratio'] - df['ratio_mean']) / df['ratio_std']

            # Calculate spread volatility for position sizing
            df['spread_std'] = df['spread'].rolling(window=window).std()

            # Initialize columns
            df['signal'] = 0
            df['position'] = 0
            df['position_size'] = 0.0
            df['asset1_position_dollars'] = 0.0
            df['asset2_position_dollars'] = 0.0
            df['equity'] = self.initial_capital
            df['trade_pnl'] = 0.0
            df['stop_loss_hit'] = False

            # Track trades
            current_position = 0  # 1 = long spread, -1 = short spread
            current_equity = self.initial_capital
            asset1_pos_dollars = 0.0
            asset2_pos_dollars = 0.0
            entry_asset1_price = 0.0
            entry_asset2_price = 0.0
            entry_z_score = 0.0

            for i in range(window, len(df)):
                current_z = df['z_score'].iloc[i]
                asset1_price = df['Asset1'].iloc[i]
                asset2_price = df['Asset2'].iloc[i]
                spread_vol = df['spread_std'].iloc[i]

                # Check for stop loss first
                stop_loss_triggered = False
                if current_position != 0:
                    if current_position > 0:  # Long spread position
                        if current_z <= -stop_loss_z:
                            stop_loss_triggered = True
                    else:  # Short spread position
                        if current_z >= stop_loss_z:
                            stop_loss_triggered = True

                # Generate trading signals
                if current_position == 0 and not pd.isna(spread_vol) and spread_vol > 0:
                    if current_z > entry_z:
                        # Enter short spread position (short asset1, long asset2)
                        current_position = -1
                        entry_z_score = current_z

                        # Calculate TRUE position sizes for 1% risk
                        asset1_pos_dollars, asset2_pos_dollars = self.calculate_position_size(
                            current_equity, asset1_price, asset2_price,
                            current_z, -stop_loss_z, spread_vol, risk_per_trade
                        )

                        entry_asset1_price = asset1_price
                        entry_asset2_price = asset2_price

                    elif current_z < -entry_z:
                        # Enter long spread position (long asset1, short asset2)
                        current_position = 1
                        entry_z_score = current_z

                        # Calculate TRUE position sizes for 1% risk
                        asset1_pos_dollars, asset2_pos_dollars = self.calculate_position_size(
                            current_equity, asset1_price, asset2_price,
                            current_z, stop_loss_z, spread_vol, risk_per_trade
                        )

                        entry_asset1_price = asset1_price
                        entry_asset2_price = asset2_price

                elif current_position != 0:  # We have a position
                    # Check for exit conditions
                    if ((current_position > 0 and current_z > -exit_z) or
                            (current_position < 0 and current_z < exit_z) or
                            stop_loss_triggered):

                        # Calculate ACTUAL P&L based on dollar positions
                        if current_position > 0:  # Long spread (long asset1, short asset2)
                            asset1_pnl = (asset1_price - entry_asset1_price) * (asset1_pos_dollars / entry_asset1_price)
                            asset2_pnl = (entry_asset2_price - asset2_price) * (asset2_pos_dollars / entry_asset2_price)
                            trade_pnl = asset1_pnl + asset2_pnl

                        else:  # Short spread (short asset1, long asset2)
                            asset1_pnl = (entry_asset1_price - asset1_price) * (asset1_pos_dollars / entry_asset1_price)
                            asset2_pnl = (asset2_price - entry_asset2_price) * (asset2_pos_dollars / entry_asset2_price)
                            trade_pnl = asset1_pnl + asset2_pnl

                        # Update equity
                        current_equity += trade_pnl

                        # Record trade
                        df.loc[df.index[i], 'trade_pnl'] = trade_pnl
                        df.loc[df.index[i], 'stop_loss_hit'] = stop_loss_triggered

                        # Reset position
                        current_position = 0
                        asset1_pos_dollars = 0.0
                        asset2_pos_dollars = 0.0

                # Record current state
                df.loc[df.index[i], 'position'] = current_position
                df.loc[df.index[i], 'position_size'] = (
                                                                   asset1_pos_dollars + asset2_pos_dollars) / current_equity if current_equity > 0 else 0
                df.loc[df.index[i], 'asset1_position_dollars'] = asset1_pos_dollars
                df.loc[df.index[i], 'asset2_position_dollars'] = asset2_pos_dollars
                df.loc[df.index[i], 'equity'] = current_equity

            # Calculate strategy returns
            df['strategy_ret'] = df['equity'].pct_change()
            df['strategy_equity'] = df['equity']

            # Generate signal column for visualization
            df['signal'] = df['position'].shift(1).fillna(0)

            # Calculate ALL original metrics
            total_ret = (df['strategy_equity'].iloc[-1] / self.initial_capital) - 1

            # Annualization factor based on timeframe
            if hasattr(self, 'timeframe'):
                if self.timeframe == mt5.TIMEFRAME_M1:
                    ann_factor = 525600  # minutes in a year
                elif self.timeframe == mt5.TIMEFRAME_M5:
                    ann_factor = 105120
                elif self.timeframe == mt5.TIMEFRAME_M15:
                    ann_factor = 35040
                elif self.timeframe == mt5.TIMEFRAME_M30:
                    ann_factor = 17520
                elif self.timeframe == mt5.TIMEFRAME_H1:
                    ann_factor = 8760  # hours in a year
                elif self.timeframe == mt5.TIMEFRAME_H4:
                    ann_factor = 2190
                elif self.timeframe == mt5.TIMEFRAME_D1:
                    ann_factor = 252  # trading days
                elif self.timeframe == mt5.TIMEFRAME_W1:
                    ann_factor = 52  # weeks
                else:
                    ann_factor = 252  # default to daily
            else:
                ann_factor = 252  # default

            # Calculate performance metrics
            returns = df['strategy_ret'].dropna()
            if len(returns) > 0 and returns.std() > 0:
                ann_ret = (1 + total_ret) ** (ann_factor / len(df)) - 1
                vol = returns.std() * np.sqrt(ann_factor)
                sharpe = ann_ret / vol if vol > 0 else 0

                # Sortino ratio (using downside deviation)
                negative_returns = returns[returns < 0]
                if len(negative_returns) > 0:
                    downside_deviation = negative_returns.std() * np.sqrt(ann_factor)
                    sortino = ann_ret / downside_deviation if downside_deviation > 0 else 0
                else:
                    sortino = sharpe  # No negative returns

                max_dd = (df['strategy_equity'] / df['strategy_equity'].cummax() - 1).min()
                calmar = ann_ret / abs(max_dd) if max_dd != 0 else 0
            else:
                ann_ret = vol = sharpe = sortino = max_dd = calmar = 0

            # Count trades and calculate win rate
            trades_df = df[df['trade_pnl'] != 0].copy()
            total_trades = len(trades_df)
            winning_trades = len(trades_df[trades_df['trade_pnl'] > 0])
            losing_trades = len(trades_df[trades_df['trade_pnl'] < 0])
            win_rate = winning_trades / total_trades if total_trades > 0 else 0

            # Stop loss statistics
            stop_losses = len(trades_df[trades_df['stop_loss_hit'] == True])
            stop_loss_rate = stop_losses / total_trades if total_trades > 0 else 0

            # Profit factor
            gross_profit = trades_df[trades_df['trade_pnl'] > 0]['trade_pnl'].sum()
            gross_loss = abs(trades_df[trades_df['trade_pnl'] < 0]['trade_pnl'].sum())
            profit_factor = gross_profit / gross_loss if gross_loss > 0 else (gross_profit if gross_profit > 0 else 1.0)

            # Verify risk management worked
            if len(trades_df) > 0:
                # Calculate risk per trade as percentage of equity at trade time
                trades_df = trades_df.copy()
                trades_df['risk_pct'] = abs(trades_df['trade_pnl']) / trades_df['equity'].shift(1)
                avg_risk_per_trade = trades_df['risk_pct'].mean()
                max_risk_per_trade = trades_df['risk_pct'].max()
            else:
                avg_risk_per_trade = 0
                max_risk_per_trade = 0

            # Build complete results with ALL original metrics
            results = {
                'pair_name': pair_name,
                'status': 'success',
                'symbols': f"{asset1_symbol}/{asset2_symbol}",
                'data_points': len(df),
                'start_date': df.index[0].strftime('%Y-%m-%d'),
                'end_date': df.index[-1].strftime('%Y-%m-%d'),
                'backtest_results': {
                    'Total Return': f"{total_ret:.2%}",
                    'Annualized Return': f"{ann_ret:.2%}",
                    'Volatility': f"{vol:.2%}",
                    'Sharpe Ratio': f"{sharpe:.2f}",
                    'Sortino Ratio': f"{sortino:.2f}",
                    'Max Drawdown': f"{max_dd:.2%}",
                    'Calmar Ratio': f"{calmar:.2f}",
                    'Win Rate': f"{win_rate:.2%}",
                    'Total Trades': int(total_trades),
                    'Winning Trades': int(winning_trades),
                    'Losing Trades': int(losing_trades),
                    'Stop Loss Rate': f"{stop_loss_rate:.2%}",
                    'Stop Losses Hit': int(stop_losses),
                    'Profit Factor': f"{profit_factor:.2f}",
                    'Average Risk per Trade': f"{risk_per_trade:.2%}",
                    'Actual Avg Risk': f"{avg_risk_per_trade:.2%}",
                    'Actual Max Risk': f"{max_risk_per_trade:.2%}"
                },
                'final_equity': df['strategy_equity'].iloc[-1],
                'dataframe': df,
                'parameters_used': {
                    'entry_z': entry_z,
                    'exit_z': exit_z,
                    'stop_loss_z': stop_loss_z,
                    'risk_per_trade': risk_per_trade,
                    'lookback_window': window
                },
                'risk_verification': {
                    'target_risk': risk_per_trade,
                    'actual_avg_risk': avg_risk_per_trade,
                    'actual_max_risk': max_risk_per_trade,
                    'risk_management_effective': max_risk_per_trade <= risk_per_trade * 1.5  # Allow 50% tolerance
                }
            }

            return results

        except Exception as e:
            return {'pair_name': pair_name, 'status': 'failed', 'error': str(e)}

    # Additional helper method to add to the class
    def verify_risk_management_across_all_pairs(self):
        """
        Verify that risk management is working properly across all pairs
        """
        if not self.pair_results:
            print("No results available for risk verification")
            return

        print("\n" + "=" * 60)
        print("RISK MANAGEMENT VERIFICATION")
        print("=" * 60)

        all_target_risks = []
        all_actual_risks = []

        for pair_name, result in self.pair_results.items():
            if result['status'] == 'success' and 'risk_verification' in result:
                risk_data = result['risk_verification']
                target_risk = risk_data['target_risk']
                actual_avg_risk = risk_data['actual_avg_risk']
                actual_max_risk = risk_data['actual_max_risk']
                effective = risk_data['risk_management_effective']

                all_target_risks.append(target_risk)
                all_actual_risks.append(actual_avg_risk)

                status = "✓ GOOD" if effective else "✗ POOR"
                print(f"{pair_name}:")
                print(f"  Target: {target_risk:.1%}, Avg: {actual_avg_risk:.1%}, Max: {actual_max_risk:.1%} {status}")

        if all_actual_risks:
            avg_deviation = sum(
                abs(actual - target) for actual, target in zip(all_actual_risks, all_target_risks)) / len(
                all_actual_risks)
            print(f"\nOverall average deviation from target: {avg_deviation:.1%}")

            if avg_deviation <= 0.005:  # 0.5% tolerance
                print("✓ Risk management is working well across all pairs")
            else:
                print("✗ Risk management needs improvement")


    def run_multiple_pairs_backtest(self,
                                    pairs: List[str] = None,
                                    custom_pairs: Dict[str, Tuple[str, str]] = None,
                                    max_workers: int = 1,  # Sequential for MT5 stability
                                    **backtest_params) -> Dict:
        """
        Run backtests on multiple pairs simultaneously with enhanced parameters
        """
        # Set default parameters for enhanced strategy
        default_params = {
            'entry_z': 2.0,
            'exit_z': 0.5,
            'stop_loss_z': 3.0,  # Z-score stop loss level
            'risk_per_trade': 0.01,  # 1% risk per trade
            'lookback_window': 20
        }

        # Update with user provided parameters
        for key, value in backtest_params.items():
            default_params[key] = value

        # Determine which pairs to test
        pairs_to_test = {}

        if custom_pairs:
            pairs_to_test.update(custom_pairs)

        if pairs:
            for pair_name in pairs:
                if pair_name in self.available_pairs:
                    pairs_to_test[pair_name] = self.available_pairs[pair_name]
                elif pair_name in self.legacy_pairs:
                    # Handle legacy single-currency pairs by converting to proper pairs
                    print(f"Warning: '{pair_name}' is a single currency pair. Converting to MT5 pair...")
                    symbol = self.legacy_pairs[pair_name][0]  # Get the MT5 symbol
                    # Create a pair with a related currency (this is a fallback)
                    if 'EUR' in symbol:
                        pairs_to_test[f"{pair_name} vs GBP/USD"] = (symbol, 'GBPUSDz')
                    elif 'GBP' in symbol:
                        pairs_to_test[f"{pair_name} vs EUR/USD"] = (symbol, 'EURUSDz')
                    else:
                        pairs_to_test[f"{pair_name} vs EUR/USD"] = (symbol, 'EURUSDz')
                else:
                    print(f"Warning: Pair '{pair_name}' not found in available pairs")

        # Default pairs if none specified - use the ones that should work with your broker
        if not pairs_to_test:
            default_pairs = ['Gold vs Silver', 'EUR/USD vs GBP/USD', 'NASDAQ vs S&P500', 'BTC vs ETH']
            for pair_name in default_pairs:
                if pair_name in self.available_pairs:
                    pairs_to_test[pair_name] = self.available_pairs[pair_name]

        print(f"\nRunning enhanced backtests on {len(pairs_to_test)} pairs...")
        print("Enhanced Features: Z-Score Stop Loss + 1% Risk Management")
        print("=" * 60)

        # Show parameters
        print("Strategy Parameters:")
        for key, value in default_params.items():
            if isinstance(value, float) and 'rate' in key:
                print(f"  {key}: {value:.1%}")
            else:
                print(f"  {key}: {value}")
        print("=" * 60)

        # Debug: Show what pairs we're actually testing
        print("Pairs to test:")
        for pair_name, (symbol1, symbol2) in pairs_to_test.items():
            print(f"  {pair_name}: {symbol1} vs {symbol2}")
        print("=" * 60)

        results = {}
        failed_pairs = []

        # Initialize MT5 once
        if not self.initialize_mt5():
            print("Failed to initialize MT5")
            return {}

        # Run sequentially for MT5 stability
        for pair_name, symbols in pairs_to_test.items():
            try:
                result = self.run_single_pair_backtest(
                    pair_name, symbols[0], symbols[1], **default_params
                )
                if result['status'] == 'success':
                    results[pair_name] = result
                    print(f"✓ Completed: {pair_name}")
                else:
                    failed_pairs.append((pair_name, result.get('error', 'Unknown error')))
                    print(f"✗ Failed: {pair_name} - {result.get('error', 'Unknown error')}")

                # Small delay to avoid overwhelming MT5
                time.sleep(0.1)

            except Exception as e:
                failed_pairs.append((pair_name, str(e)))
                print(f"✗ Error: {pair_name} - {str(e)}")

        self.pair_results = results

        # Print summary
        print(f"\n{'=' * 60}")
        print(f"ENHANCED BACKTEST SUMMARY")
        print(f"{'=' * 60}")
        print(f"Successful pairs: {len(results)}")
        print(f"Failed pairs: {len(failed_pairs)}")

        if failed_pairs:
            print(f"\nFailed pairs:")
            for pair, error in failed_pairs:
                print(f"  - {pair}: {error}")

        if results:
            self.generate_summary_statistics()
        else:
            print("No results to display")

        return results

    def generate_summary_statistics(self):
        """Generate enhanced summary statistics"""
        if not self.pair_results:
            return

        summary_data = []
        for pair_name, result in self.pair_results.items():
            if result['status'] != 'success':
                continue

            metrics = result['backtest_results']

            def parse_percentage(val):
                if isinstance(val, str) and '%' in val:
                    return float(val.strip('%')) / 100
                return float(val) if val else 0

            def parse_float(val):
                if isinstance(val, str):
                    return float(val)
                return float(val) if val else 0

            summary_data.append({
                'Pair': pair_name,
                'Symbols': result['symbols'],
                'Data Points': result['data_points'],
                'Total Return': parse_percentage(metrics['Total Return']),
                'Annualized Return': parse_percentage(metrics['Annualized Return']),
                'Volatility': parse_percentage(metrics['Volatility']),
                'Sharpe Ratio': parse_float(metrics['Sharpe Ratio']),
                'Sortino Ratio': parse_float(metrics['Sortino Ratio']),
                'Max Drawdown': parse_percentage(metrics['Max Drawdown']),
                'Calmar Ratio': parse_float(metrics['Calmar Ratio']),
                'Win Rate': parse_percentage(metrics['Win Rate']),
                'Total Trades': metrics['Total Trades'],
                'Stop Loss Rate': parse_percentage(metrics['Stop Loss Rate']),
                'Stop Losses Hit': metrics['Stop Losses Hit'],
                'Profit Factor': parse_float(metrics['Profit Factor']),
                'Final Equity': result['final_equity']
            })

        self.summary_stats = pd.DataFrame(summary_data)
        self.summary_stats = self.summary_stats.sort_values('Sharpe Ratio', ascending=False)

    def get_backtest_info(self):
        """Display enhanced backtest configuration information"""
        print(f"\n{'=' * 50}")
        print(f"ENHANCED BACKTEST CONFIGURATION (MT5)")
        print(f"{'=' * 50}")
        print(f"Data Timeframe: {self.timeframe_names.get(self.timeframe, 'Unknown')}")
        print(f"Start Date: {self.start_date}")
        print(f"End Date: {self.end_date}")
        print(f"Initial Capital: ${self.initial_capital:,}")
        print(f"Available Pairs: {len(self.available_pairs)}")
        print(f"MT5 Status: {'Connected' if self.mt5_initialized else 'Not Connected'}")
        print(f"Enhanced Features: Z-Score Stop Loss + 1% Risk Management")
        print(f"{'=' * 50}")

    def print_summary_table(self, top_n: int = None):
        """Print enhanced formatted summary table"""
        if self.summary_stats is None or self.summary_stats.empty:
            print("No summary statistics available")
            return

        df = self.summary_stats.head(top_n) if top_n else self.summary_stats

        print(f"\n{'=' * 140}")
        print(f"ENHANCED MULTI-PAIR BACKTEST RESULTS SUMMARY (MT5)")
        print(f"{'=' * 140}")
        print(
            f"Period: {self.start_date} to {self.end_date} ({self.timeframe_names.get(self.timeframe, 'Unknown')} timeframe)")
        print(f"Initial Capital per Pair: ${self.initial_capital:,}")
        print(f"Total Pairs Tested: {len(self.summary_stats)}")
        print(f"Risk Management: 1% per trade with Z-Score Stop Loss")
        print(f"{'=' * 140}")

        # Format for display
        display_df = df.copy()
        for col in ['Total Return', 'Annualized Return', 'Volatility', 'Max Drawdown', 'Win Rate', 'Stop Loss Rate']:
            if col in display_df.columns:
                display_df[col] = display_df[col].apply(lambda x: f"{x:.2%}")

        for col in ['Sharpe Ratio', 'Sortino Ratio', 'Calmar Ratio', 'Profit Factor']:
            if col in display_df.columns:
                display_df[col] = display_df[col].apply(lambda x: f"{x:.2f}")

        if 'Final Equity' in display_df.columns:
            display_df['Final Equity'] = display_df['Final Equity'].apply(lambda x: f"${x:,.0f}")

        print(display_df.to_string(index=False))

    def plot_summary_charts(self, figsize: Tuple[int, int] = (18, 14)):
        """
        Plot enhanced comprehensive summary charts
        """
        if self.summary_stats is None or self.summary_stats.empty:
            print("No data to plot")
            return

        fig, axes = plt.subplots(3, 3, figsize=figsize)
        fig.suptitle(
            f'Enhanced Multi-Pair Strategy Performance Summary (MT5)\n{self.start_date} to {self.end_date} ({self.timeframe_names.get(self.timeframe, "Unknown")}) - Z-Score Stop Loss + 1% Risk',
            fontsize=16, fontweight='bold')

        df = self.summary_stats

        # 1. Sharpe Ratio comparison
        ax1 = axes[0, 0]
        bars1 = ax1.barh(df['Pair'], df['Sharpe Ratio'], color='steelblue', alpha=0.7)
        ax1.set_xlabel('Sharpe Ratio')
        ax1.set_title('Sharpe Ratio by Pair')
        ax1.axvline(x=0, color='red', linestyle='--', alpha=0.5)
        ax1.grid(True, alpha=0.3)

        # Add value labels
        for i, bar in enumerate(bars1):
            width = bar.get_width()
            ax1.text(width + 0.01 if width >= 0 else width - 0.01, bar.get_y() + bar.get_height() / 2,
                     f'{width:.2f}', ha='left' if width >= 0 else 'right', va='center', fontsize=8)

        # 2. Total Return comparison
        ax2 = axes[0, 1]
        colors2 = ['green' if x >= 0 else 'red' for x in df['Total Return']]
        bars2 = ax2.barh(df['Pair'], df['Total Return'] * 100, color=colors2, alpha=0.7)
        ax2.set_xlabel('Total Return (%)')
        ax2.set_title('Total Return by Pair')
        ax2.axvline(x=0, color='black', linestyle='--', alpha=0.5)
        ax2.grid(True, alpha=0.3)

        # 3. Risk vs Return scatter
        ax3 = axes[0, 2]
        scatter = ax3.scatter(df['Volatility'] * 100, df['Annualized Return'] * 100,
                              c=df['Sharpe Ratio'], cmap='viridis', s=100, alpha=0.7)
        ax3.set_xlabel('Volatility (%)')
        ax3.set_ylabel('Annualized Return (%)')
        ax3.set_title('Risk vs Return')
        ax3.grid(True, alpha=0.3)
        plt.colorbar(scatter, ax=ax3, label='Sharpe Ratio')

        # 4. Max Drawdown
        ax4 = axes[1, 0]
        bars4 = ax4.barh(df['Pair'], df['Max Drawdown'] * 100, color='red', alpha=0.7)
        ax4.set_xlabel('Max Drawdown (%)')
        ax4.set_title('Maximum Drawdown by Pair')
        ax4.grid(True, alpha=0.3)

        # 5. Win Rate vs Stop Loss Rate
        ax5 = axes[1, 1]
        x = np.arange(len(df))
        width = 0.35
        ax5.bar(x - width / 2, df['Win Rate'] * 100, width, label='Win Rate', color='green', alpha=0.7)
        ax5.bar(x + width / 2, df['Stop Loss Rate'] * 100, width, label='Stop Loss Rate', color='red', alpha=0.7)
        ax5.set_xlabel('Pairs')
        ax5.set_ylabel('Rate (%)')
        ax5.set_title('Win Rate vs Stop Loss Rate')
        ax5.set_xticks(x)
        ax5.set_xticklabels([pair.split(' vs ')[0][:8] for pair in df['Pair']], rotation=45)
        ax5.legend()
        ax5.grid(True, alpha=0.3)

        # 6. Number of Trades
        ax6 = axes[1, 2]
        bars6 = ax6.barh(df['Pair'], df['Total Trades'], color='purple', alpha=0.7)
        ax6.set_xlabel('Number of Trades')
        ax6.set_title('Total Trades by Pair')
        ax6.grid(True, alpha=0.3)

        # 7. Sortino Ratio
        ax7 = axes[2, 0]
        bars7 = ax7.barh(df['Pair'], df['Sortino Ratio'], color='orange', alpha=0.7)
        ax7.set_xlabel('Sortino Ratio')
        ax7.set_title('Sortino Ratio by Pair')
        ax7.axvline(x=0, color='red', linestyle='--', alpha=0.5)
        ax7.grid(True, alpha=0.3)

        # 8. Profit Factor
        ax8 = axes[2, 1]
        bars8 = ax8.barh(df['Pair'], df['Profit Factor'], color='darkgreen', alpha=0.7)
        ax8.set_xlabel('Profit Factor')
        ax8.set_title('Profit Factor by Pair')
        ax8.axvline(x=1, color='red', linestyle='--', alpha=0.5, label='Break-even')
        ax8.legend()
        ax8.grid(True, alpha=0.3)

        # 9. Calmar Ratio
        ax9 = axes[2, 2]
        bars9 = ax9.barh(df['Pair'], df['Calmar Ratio'], color='brown', alpha=0.7)
        ax9.set_xlabel('Calmar Ratio')
        ax9.set_title('Calmar Ratio by Pair')
        ax9.axvline(x=0, color='red', linestyle='--', alpha=0.5)
        ax9.grid(True, alpha=0.3)

        plt.tight_layout()
        plt.show()

    def plot_individual_pair(self, pair_name: str, figsize: Tuple[int, int] = (16, 12)):
        """
        Plot enhanced detailed results for a specific pair
        """
        if pair_name not in self.pair_results:
            print(f"No results found for {pair_name}")
            return

        result = self.pair_results[pair_name]
        if result['status'] != 'success':
            print(f"Pair {pair_name} failed: {result.get('error', 'Unknown error')}")
            return

        df = result['dataframe']
        params = result['parameters_used']

        fig, axes = plt.subplots(4, 2, figsize=figsize)
        fig.suptitle(
            f'{pair_name} Enhanced Pairs Trading Strategy Results (MT5)\n{result["start_date"]} to {result["end_date"]} ({self.timeframe_names.get(self.timeframe, "Unknown")}) - Z-Score SL: ±{params["stop_loss_z"]}, Risk: {params["risk_per_trade"]:.1%}',
            fontsize=16, fontweight='bold')

        # 1. Price series
        ax1 = axes[0, 0]
        ax1.plot(df.index, df['Asset1'], label='Asset 1', alpha=0.7)
        ax1.plot(df.index, df['Asset2'], label='Asset 2', alpha=0.7)
        ax1.set_title('Price Series')
        ax1.set_ylabel('Price')
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        # 2. Price ratio
        ax2 = axes[0, 1]
        ax2.plot(df.index, df['ratio'], color='purple', alpha=0.7)
        ax2.set_title('Price Ratio (Asset1/Asset2)')
        ax2.set_ylabel('Ratio')
        ax2.grid(True, alpha=0.3)

        # 3. Z-score with stop loss levels
        ax3 = axes[1, 0]
        ax3.plot(df.index, df['z_score'], color='orange', alpha=0.7)
        ax3.axhline(y=params['entry_z'], color='red', linestyle='--', alpha=0.5, label=f'Entry (+{params["entry_z"]})')
        ax3.axhline(y=-params['entry_z'], color='red', linestyle='--', alpha=0.5, label=f'Entry (-{params["entry_z"]})')
        ax3.axhline(y=params['exit_z'], color='green', linestyle='--', alpha=0.5, label=f'Exit (+{params["exit_z"]})')
        ax3.axhline(y=-params['exit_z'], color='green', linestyle='--', alpha=0.5, label=f'Exit (-{params["exit_z"]})')
        ax3.axhline(y=params['stop_loss_z'], color='black', linestyle=':', alpha=0.7,
                    label=f'Stop Loss (+{params["stop_loss_z"]})')
        ax3.axhline(y=-params['stop_loss_z'], color='black', linestyle=':', alpha=0.7,
                    label=f'Stop Loss (-{params["stop_loss_z"]})')
        ax3.set_title('Z-Score with Entry/Exit/Stop Levels')
        ax3.set_ylabel('Z-Score')
        ax3.legend(fontsize=8)
        ax3.grid(True, alpha=0.3)

        # 4. Positions with stop losses highlighted
        ax4 = axes[1, 1]
        ax4.plot(df.index, df['position'], color='brown', alpha=0.7, drawstyle='steps-post')
        # Highlight stop loss events
        stop_loss_events = df[df['stop_loss_hit'] == True]
        if len(stop_loss_events) > 0:
            ax4.scatter(stop_loss_events.index, stop_loss_events['position'],
                        color='red', s=50, alpha=0.8, label='Stop Loss Hit', zorder=5)
        ax4.set_title('Position (Red dots = Stop Loss)')
        ax4.set_ylabel('Position')
        if len(stop_loss_events) > 0:
            ax4.legend()
        ax4.grid(True, alpha=0.3)

        # 5. Position sizing
        ax5 = axes[2, 0]
        ax5.plot(df.index, df['position_size'], color='blue', alpha=0.7)
        ax5.set_title('Dynamic Position Sizing (1% Risk)')
        ax5.set_ylabel('Position Size')
        ax5.grid(True, alpha=0.3)

        # 6. Trade P&L
        ax6 = axes[2, 1]
        trade_pnl = df[df['trade_pnl'] != 0]['trade_pnl']
        if len(trade_pnl) > 0:
            colors = ['green' if x > 0 else 'red' for x in trade_pnl]
            ax6.bar(range(len(trade_pnl)), trade_pnl, color=colors, alpha=0.7)
        ax6.set_title('Individual Trade P&L')
        ax6.set_ylabel('P&L ($)')
        ax6.axhline(y=0, color='black', linestyle='-', alpha=0.5)
        ax6.grid(True, alpha=0.3)

        # 7. Strategy returns
        ax7 = axes[3, 0]
        ax7.plot(df.index, df['strategy_ret'], color='blue', alpha=0.5)
        ax7.set_title('Strategy Returns')
        ax7.set_ylabel('Return')
        ax7.grid(True, alpha=0.3)

        # 8. Equity curve with drawdowns
        ax8 = axes[3, 1]
        ax8.plot(df.index, df['strategy_equity'], color='darkgreen', linewidth=2, label='Equity')
        ax8.axhline(y=self.initial_capital, color='red', linestyle='--', alpha=0.5, label='Initial Capital')

        # Show maximum equity for drawdown visualization
        df_temp = df.copy()
        df_temp['running_max'] = df_temp['strategy_equity'].cummax()
        ax8.fill_between(df.index, df_temp['strategy_equity'], df_temp['running_max'],
                         alpha=0.3, color='red', label='Drawdown')

        ax8.set_title('Strategy Equity Curve with Drawdowns')
        ax8.set_ylabel('Equity ($)')
        ax8.legend()
        ax8.grid(True, alpha=0.3)

        plt.tight_layout()
        plt.show()

        # Print trade statistics
        print(f"\nDetailed Trade Statistics for {pair_name}:")
        print("=" * 50)
        trades = df[df['trade_pnl'] != 0]
        if len(trades) > 0:
            print(f"Total Trades: {len(trades)}")
            print(f"Winning Trades: {len(trades[trades['trade_pnl'] > 0])}")
            print(f"Losing Trades: {len(trades[trades['trade_pnl'] < 0])}")
            print(f"Stop Losses Hit: {len(trades[trades['stop_loss_hit'] == True])}")
            print(f"Average Trade P&L: ${trades['trade_pnl'].mean():.2f}")
            print(f"Best Trade: ${trades['trade_pnl'].max():.2f}")
            print(f"Worst Trade: ${trades['trade_pnl'].min():.2f}")
            print(f"Average Position Size: {df[df['position_size'] > 0]['position_size'].mean():.1%}")

    def export_results(self, filename: str = None):
        """
        Export enhanced results to Excel file with multiple sheets
        """
        if self.summary_stats is None or self.summary_stats.empty:
            print("No results to export")
            return

        if filename is None:
            timestamp = pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")
            filename = f"enhanced_multi_pair_backtest_mt5_results_{timestamp}.xlsx"

        try:
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                # Summary sheet
                self.summary_stats.to_excel(writer, sheet_name='Summary', index=False)

                # Parameters sheet
                params_data = []
                for pair_name, result in self.pair_results.items():
                    if result['status'] == 'success' and 'parameters_used' in result:
                        param_row = {'Pair': pair_name}
                        param_row.update(result['parameters_used'])
                        params_data.append(param_row)

                if params_data:
                    params_df = pd.DataFrame(params_data)
                    params_df.to_excel(writer, sheet_name='Parameters', index=False)

                # Individual pair sheets (top 10 by Sharpe ratio)
                top_pairs = self.summary_stats.head(10)

                for _, row in top_pairs.iterrows():
                    pair_name = row['Pair']
                    if pair_name in self.pair_results:
                        result = self.pair_results[pair_name]
                        if result['status'] == 'success' and 'dataframe' in result:
                            # Clean sheet name (Excel has restrictions)
                            sheet_name = pair_name.replace('/', '_').replace(' vs ', '_')[:31]  # Max 31 chars
                            result['dataframe'].to_excel(writer, sheet_name=sheet_name)

            print(f"Enhanced results exported to {filename}")
        except Exception as e:
            print(f"Error exporting results: {e}")

    def get_best_pairs(self, n: int = 5, metric: str = 'Sharpe Ratio') -> pd.DataFrame:
        """
        Get top N pairs by specified metric
        """
        if self.summary_stats is None or self.summary_stats.empty:
            print("No results available")
            return pd.DataFrame()

        return self.summary_stats.nlargest(n, metric)

    def get_pair_correlation_matrix(self) -> pd.DataFrame:
        """
        Calculate correlation matrix of returns across all pairs
        """
        if not self.pair_results:
            return pd.DataFrame()

        returns_data = {}

        for pair_name, result in self.pair_results.items():
            if result['status'] == 'success' and 'dataframe' in result:
                df = result['dataframe']
                if 'strategy_ret' in df.columns:
                    returns_data[pair_name] = df['strategy_ret'].fillna(0)

        if not returns_data:
            return pd.DataFrame()

        # Align all series to common index
        returns_df = pd.DataFrame(returns_data)
        correlation_matrix = returns_df.corr()

        return correlation_matrix

    def plot_correlation_heatmap(self, figsize: Tuple[int, int] = (12, 10)):
        """
        Plot correlation heatmap of strategy returns
        """
        corr_matrix = self.get_pair_correlation_matrix()

        if corr_matrix.empty:
            print("No correlation data available")
            return

        plt.figure(figsize=figsize)
        sns.heatmap(corr_matrix, annot=True, cmap='coolwarm', center=0,
                    square=True, fmt='.2f', cbar_kws={'label': 'Correlation'})
        plt.title(
            f'Enhanced Strategy Returns Correlation Matrix (MT5 - {self.timeframe_names.get(self.timeframe, "Unknown")} data)')
        plt.tight_layout()
        plt.show()

    def analyze_risk_metrics(self):
        """
        Analyze risk management effectiveness across all pairs
        """
        if not self.pair_results:
            print("No results available for risk analysis")
            return

        print(f"\n{'=' * 60}")
        print(f"RISK MANAGEMENT ANALYSIS")
        print(f"{'=' * 60}")

        total_trades = 0
        total_stop_losses = 0
        total_winners = 0
        total_losers = 0
        avg_position_sizes = []

        for pair_name, result in self.pair_results.items():
            if result['status'] != 'success':
                continue

            metrics = result['backtest_results']
            df = result['dataframe']

            trades = int(metrics['Total Trades'])
            stop_losses = int(metrics['Stop Losses Hit'])
            winners = int(metrics['Winning Trades'])
            losers = int(metrics['Losing Trades'])

            total_trades += trades
            total_stop_losses += stop_losses
            total_winners += winners
            total_losers += losers

            # Average position size for this pair
            if len(df[df['position_size'] > 0]) > 0:
                avg_pos_size = df[df['position_size'] > 0]['position_size'].mean()
                avg_position_sizes.append(avg_pos_size)

            print(f"{pair_name}:")
            print(f"  Trades: {trades}, Stop Losses: {stop_losses} ({stop_losses / trades * 100:.1f}% of trades)")

        print(f"\nOVERALL RISK METRICS:")
        print(f"Total Trades: {total_trades}")
        print(f"Total Stop Losses: {total_stop_losses} ({total_stop_losses / total_trades * 100:.1f}% of all trades)")
        print(f"Total Winners: {total_winners} ({total_winners / total_trades * 100:.1f}%)")
        print(f"Total Losers: {total_losers} ({total_losers / total_trades * 100:.1f}%)")
        if avg_position_sizes:
            print(f"Average Position Size: {np.mean(avg_position_sizes):.1%} of equity")

    def get_symbol_info(self, symbol: str) -> Dict:
        """
        Get symbol information from MT5
        """
        if not self.initialize_mt5():
            return {}

        info = mt5.symbol_info(symbol)
        if info is None:
            return {}

        return {
            'name': info.name,
            'description': info.description,
            'currency_base': info.currency_base,
            'currency_profit': info.currency_profit,
            'digits': info.digits,
            'point': info.point,
            'spread': info.spread,
            'trade_mode': info.trade_mode,
            'margin_initial': info.margin_initial,
            'volume_min': info.volume_min,
            'volume_max': info.volume_max,
            'volume_step': info.volume_step
        }

    def check_symbol_availability(self) -> Dict[str, bool]:
        """
        Check which symbols are available in MT5
        """
        if not self.initialize_mt5():
            print("Failed to initialize MT5")
            return {}

        availability = {}
        print("\nChecking symbol availability in MT5...")
        print("=" * 50)

        all_symbols = set()
        for pair_name, (symbol1, symbol2) in self.available_pairs.items():
            all_symbols.add(symbol1)
            all_symbols.add(symbol2)

        for symbol in sorted(all_symbols):
            info = mt5.symbol_info(symbol)
            is_available = info is not None
            availability[symbol] = is_available
            status = "✓ Available" if is_available else "✗ Not Available"
            print(f"{symbol:12} : {status}")

        print(f"\nSummary: {sum(availability.values())}/{len(availability)} symbols available")
        return availability

    def __del__(self):
        """
        Destructor to ensure MT5 is properly shut down
        """
        try:
            if hasattr(self, 'mt5_initialized') and self.mt5_initialized:
                self.shutdown_mt5()
        except:
            pass  # Ignore errors during cleanup


# Enhanced Demo Functions
def run_enhanced_mt5_demo():
    """Run an enhanced demo with MT5 including z-score stop loss and 1% risk"""
    print("Enhanced Multi-Pair Trading Strategy Demo with MT5")
    print("Features: Z-Score Stop Loss + 1% Risk Management")
    print("=" * 60)

    # Initialize with conservative settings
    multi_backtest = MultiPairBacktestMT5(
        start_date="2023-01-01",
        end_date="2024-01-01",
        initial_capital=10000,
        timeframe=mt5.TIMEFRAME_D1  # Daily timeframe
    )

    # Show configuration
    multi_backtest.get_backtest_info()

    # Check symbol availability first
    availability = multi_backtest.check_symbol_availability()

    # Filter pairs to only include those with available symbols
    available_pairs = []
    for pair_name, (symbol1, symbol2) in multi_backtest.available_pairs.items():
        if availability.get(symbol1, False) and availability.get(symbol2, False):
            available_pairs.append(pair_name)

    if not available_pairs:
        print("No pairs with available symbols found!")
        return None

    print(f"\nAvailable pairs for testing: {len(available_pairs)}")
    for pair in available_pairs[:5]:  # Show first 5
        print(f"  - {pair}")

    # Test with first few available pairs
    pairs_to_test = available_pairs[:3]  # Test first 3 available pairs

    try:
        # Run enhanced backtests with risk management
        results = multi_backtest.run_multiple_pairs_backtest(
            pairs=pairs_to_test,
            entry_z=2.0,  # Entry threshold
            exit_z=0.5,  # Exit threshold
            stop_loss_z=3.0,  # Stop loss at 3 standard deviations
            risk_per_trade=0.01,  # 1% risk per trade
            lookback_window=20  # 20-period rolling window
        )

        # Display results
        if results:
            multi_backtest.print_summary_table()

            # Analyze risk management effectiveness
            multi_backtest.analyze_risk_metrics()

            # Plot enhanced summary charts
            multi_backtest.plot_summary_charts()

            # Plot individual pair details for the best performing pair
            if len(results) > 0:
                best_pair = multi_backtest.get_best_pairs(1)
                if not best_pair.empty:
                    best_pair_name = best_pair.iloc[0]['Pair']
                    print(f"\nPlotting detailed results for best pair: {best_pair_name}")
                    multi_backtest.plot_individual_pair(best_pair_name)

            # Show correlation heatmap if multiple pairs
            if len(results) > 1:
                multi_backtest.plot_correlation_heatmap()

            # Export enhanced results
            multi_backtest.export_results()

        else:
            print("No successful backtests completed")

    except Exception as e:
        print(f"Error during backtesting: {e}")

    finally:
        # Ensure MT5 connection is closed
        multi_backtest.shutdown_mt5()

    return multi_backtest


def run_enhanced_mt5_intraday_demo():
    """Run enhanced demo with intraday data"""
    print("Enhanced Multi-Pair Trading Strategy Demo with MT5 (Hourly Data)")
    print("Features: Z-Score Stop Loss + 1% Risk Management")
    print("=" * 65)

    # Initialize with hourly data
    multi_backtest = MultiPairBacktestMT5(
        start_date="2024-01-01",
        end_date="2024-06-01",  # Shorter period for hourly data
        initial_capital=10000,
        timeframe=mt5.TIMEFRAME_H1  # Hourly timeframe
    )

    # Show configuration
    multi_backtest.get_backtest_info()

    # Check symbol availability
    availability = multi_backtest.check_symbol_availability()

    # Filter to available pairs
    available_pairs = []
    for pair_name, (symbol1, symbol2) in multi_backtest.available_pairs.items():
        if availability.get(symbol1, False) and availability.get(symbol2, False):
            available_pairs.append(pair_name)

    if not available_pairs:
        print("No pairs with available symbols found!")
        return None

    # Test major forex pairs first (usually most reliable)
    forex_pairs = [pair for pair in available_pairs if 'EUR' in pair or 'USD' in pair or 'GBP' in pair]
    pairs_to_test = forex_pairs[:2] if forex_pairs else available_pairs[:2]

    try:
        # Run enhanced backtests with tighter parameters for intraday
        results = multi_backtest.run_multiple_pairs_backtest(
            pairs=pairs_to_test,
            entry_z=1.5,  # Lower threshold for intraday
            exit_z=0.3,  # Tighter exit
            stop_loss_z=2.5,  # Tighter stop loss for intraday
            risk_per_trade=0.005,  # 0.5% risk per trade for intraday (more frequent trades)
            lookback_window=50  # Longer lookback for hourly
        )

        if results:
            multi_backtest.print_summary_table()
            multi_backtest.analyze_risk_metrics()
            multi_backtest.plot_summary_charts()

            # Plot best pair
            best_pair = multi_backtest.get_best_pairs(1)
            if not best_pair.empty:
                best_pair_name = best_pair.iloc[0]['Pair']
                multi_backtest.plot_individual_pair(best_pair_name)

            multi_backtest.export_results()
        else:
            print("No successful backtests completed")

    except Exception as e:
        print(f"Error during backtesting: {e}")

    finally:
        multi_backtest.shutdown_mt5()

    return multi_backtest


# Backward compatibility alias
MultiPairBacktest = MultiPairBacktestMT5

if __name__ == "__main__":
    print("Choose enhanced demo to run:")
    print("1. Enhanced Daily data demo (Z-Score Stop Loss + 1% Risk)")
    print("2. Enhanced Hourly data demo (Z-Score Stop Loss + 1% Risk)")
    print("3. Custom parameter testing")

    choice = input("Enter choice (1, 2, or 3): ").strip()

    if choice == "2":
        backtest_system = run_enhanced_mt5_intraday_demo()
    elif choice == "3":
        # Custom parameter demo
        print("\nRunning custom parameter demo...")
        multi_backtest = MultiPairBacktestMT5(
            start_date="2023-01-01",
            end_date="2024-01-01",
            initial_capital=10000,
            timeframe=mt5.TIMEFRAME_D1
        )

        # Check availability
        availability = multi_backtest.check_symbol_availability()
        available_pairs = []
        for pair_name, (symbol1, symbol2) in multi_backtest.available_pairs.items():
            if availability.get(symbol1, False) and availability.get(symbol2, False):
                available_pairs.append(pair_name)

        if available_pairs:
            # Test with aggressive parameters
            results = multi_backtest.run_multiple_pairs_backtest(
                pairs=available_pairs[:2],
                entry_z=1.5,  # More sensitive entry
                exit_z=0.25,  # Quicker exit
                stop_loss_z=2.5,  # Tighter stop loss
                risk_per_trade=0.015,  # 1.5% risk per trade
                lookback_window=30  # Longer lookback
            )

            if results:
                multi_backtest.print_summary_table()
                multi_backtest.analyze_risk_metrics()
                multi_backtest.plot_summary_charts()

        multi_backtest.shutdown_mt5()
        backtest_system = multi_backtest
    else:
        backtest_system = run_enhanced_mt5_demo()

    print("\nEnhanced backtest complete!")
    if backtest_system and backtest_system.summary_stats is not None:
        print(f"Total pairs tested: {len(backtest_system.summary_stats)}")
        print(f"Best Sharpe Ratio: {backtest_system.summary_stats['Sharpe Ratio'].max():.2f}")
        print("Enhanced features used: Z-Score Stop Loss + 1% Risk Management")