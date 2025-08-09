"""
MT5 Integration Template - For Live Trading
Note: This requires MetaTrader 5 and the MetaTrader5 Python package
"""

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
from datetime import datetime
import time


class MT5PairsTrader:
    def __init__(self, account=None, password=None, server=None):
        self.account = account
        self.password = password
        self.server = server
        self.initialized = False
        self.current_position = 0
        self.hedge_ratio = None

    def initialize_mt5(self):
        """Initialize MT5 connection"""
        if not mt5.initialize():
            print("MT5 initialization failed")
            return False

        if self.account:
            if not mt5.login(self.account, self.password, self.server):
                print("MT5 login failed")
                return False

        self.initialized = True
        print("MT5 connection established")
        return True

    def get_current_prices(self):
        """Get current prices for GC and SI"""
        if not self.initialized:
            return None, None

        # Adjust symbol names based on your broker
        GC_tick = mt5.symbol_info_tick("GC")  # or "GC"
        SI_tick = mt5.symbol_info_tick("SI")  # or "SI"

        if GC_tick and SI_tick:
            return GC_tick.bid, SI_tick.bid
        return None, None

    def calculate_live_signal(self, GC_price, SI_price, lookback_data):
        """Calculate trading signal based on current prices"""
        # Add current prices to historical data
        current_data = lookback_data.copy()
        current_row = pd.DataFrame({
            'GC': [GC_price],
            'SI': [SI_price]
        }, index=[datetime.now()])

        updated_data = pd.concat([current_data, current_row])

        # Calculate spread and z-score
        if self.hedge_ratio is None:
            # Calculate hedge ratio from historical data
            from spread_analysis import calculate_spread
            _, self.hedge_ratio = calculate_spread(current_data)

        # Calculate current spread and z-score
        current_spread = GC_price - self.hedge_ratio * SI_price
        spread_mean = updated_data['Spread'].rolling(252).mean().iloc[-1]
        spread_std = updated_data['Spread'].rolling(252).std().iloc[-1]
        z_score = (current_spread - spread_mean) / spread_std

        return z_score

    def place_pairs_trade(self, signal, lot_size=0.1):
        """Place pairs trade based on signal"""
        if not self.initialized or signal == 0:
            return False

        # Close existing positions first
        self.close_all_positions()

        if signal == 1:  # Long spread
            # Long GC, Short SI
            self.place_order("US100", "buy", lot_size)
            self.place_order("US500", "sell", lot_size * self.hedge_ratio)

        elif signal == -1:  # Short spread
            # Short GC, Long SI
            self.place_order("US100", "sell", lot_size)
            self.place_order("US500", "buy", lot_size * self.hedge_ratio)

        self.current_position = signal
        return True

    def place_order(self, symbol, action, volume):
        """Place individual order"""
        order_type = mt5.ORDER_TYPE_BUY if action == "buy" else mt5.ORDER_TYPE_SELL

        price = mt5.symbol_info_tick(symbol).ask if action == "buy" else mt5.symbol_info_tick(symbol).bid

        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": volume,
            "type": order_type,
            "price": price,
            "magic": 234000,
            "comment": "Pairs Trading",
        }

        result = mt5.order_send(request)
        return result

    def close_all_positions(self):
        """Close all open positions"""
        positions = mt5.positions_get()
        if positions:
            for position in positions:
                close_request = {
                    "action": mt5.TRADE_ACTION_DEAL,
                    "symbol": position.symbol,
                    "volume": position.volume,
                    "type": mt5.ORDER_TYPE_SELL if position.type == mt5.ORDER_TYPE_BUY else mt5.ORDER_TYPE_BUY,
                    "position": position.ticket,
                    "price": mt5.symbol_info_tick(
                        position.symbol).bid if position.type == mt5.ORDER_TYPE_BUY else mt5.symbol_info_tick(
                        position.symbol).ask,
                    "magic": 234000,
                    "comment": "Close pairs position",
                }
                mt5.order_send(close_request)

    def run_live_strategy(self, entry_z=2.0, exit_z=0.5, check_interval=60):
        """Run live trading strategy"""
        if not self.initialize_mt5():
            return False

        print("Starting live pairs trading...")

        # Load historical data for calculations
        from data_loader import load_from_csv
        historical_data = load_from_csv()

        while True:
            try:
                # Get current prices
                GC_price, SI_price = self.get_current_prices()

                if GC_price and SI_price:
                    # Calculate signal
                    z_score = self.calculate_live_signal(GC_price, SI_price, historical_data)

                    print(f"Current Z-Score: {z_score:.3f}, Position: {self.current_position}")

                    # Generate trading signal
                    new_signal = 0

                    if self.current_position == 0:  # No position
                        if z_score > entry_z:
                            new_signal = -1  # Short spread
                        elif z_score < -entry_z:
                            new_signal = 1  # Long spread

                    elif self.current_position == 1:  # Long spread
                        if abs(z_score) < exit_z:
                            new_signal = 0  # Close position

                    elif self.current_position == -1:  # Short spread
                        if abs(z_score) < exit_z:
                            new_signal = 0  # Close position

                    # Execute trade if signal changed
                    if new_signal != self.current_position:
                        print(f"Signal changed from {self.current_position} to {new_signal}")
                        self.place_pairs_trade(new_signal)

                # Wait before next check
                time.sleep(check_interval)

            except KeyboardInterrupt:
                print("Stopping live trading...")
                self.close_all_positions()
                break

            except Exception as e:
                print(f"Error in live trading: {e}")
                time.sleep(check_interval)

        mt5.shutdown()