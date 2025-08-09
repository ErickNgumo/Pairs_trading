import sys
import os
import warnings
from datetime import datetime

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Suppress warnings for cleaner output
warnings.filterwarnings('ignore')

# Import our modules
try:
    from multi_pair_system.multi_pair_backtest import MultiPairBacktest, MultiPairBacktestMT5
    from multi_pair_system import config as cfg
    from multi_pair_system.spread_analyzer import SpreadAnalyzer
    import MetaTrader5 as mt5
except ImportError as e:
    print(f"Error importing modules: {e}")
    print("Make sure all required files are in the same directory:")
    print("- multi_pair_backtest.py")
    print("- spread_analyzer.py")
    sys.exit(1)


class EnhancedStrategyRunner:
    """
    Enhanced main class that integrates backtesting with spread analysis
    """

    def __init__(self):
        self.backtest_system = None
        self.spread_analyzer = None
        self.results = None

        # Default configuration
        self.config = {
            'start_date': "2023-01-01",
            'end_date': "2024-01-01",
            'initial_capital': 10000,
            'timeframe': mt5.TIMEFRAME_H1,
            'lookback_window': 20
        }

        # Available pairs with MT5 symbols
        self.available_pairs = {
            # Forex pairs
            'EUR/USD vs GBP/USD': ('EURUSDz', 'GBPUSDz'),
            'USD/JPY vs AUD/USD': ('USDJPYz', 'AUDUSDz'),
            'EUR/GBP vs EUR/JPY': ('EURGBPz', 'EURJPYz'),
            'GBP/USD vs GBP/JPY': ('GBPUSDz', 'GBPJPYz'),
            'AUD/USD vs NZD/USD': ('AUDUSDz', 'NZDUSDz'),
            'USD/CAD vs USD/CHF': ('USDCADz', 'USDCHFz'),

            # Commodities
            'Gold vs Silver': ('XAUUSDz', 'XAGUSDz'),
            'WTI vs Brent': ('USOILz', 'UKOILz'),
            'Natural Gas vs Copper': ('XNGUSDz', 'XCUUSDz'),
            'Gold vs Oil': ('XAUUSDz', 'USOILz'),

            # Indices
            'NASDAQ vs S&P500': ('USTECz', 'US500z'),
            'Dow vs DAX': ('US30z', 'DE30z'),
            'S&P500 vs FTSE': ('US500z', 'UK100z'),
            'NASDAQ vs Nikkei': ('USTECz', 'JP225z'),

            # Crypto
            'BTC vs ETH': ('BTCUSDz', 'ETHUSDz'),
            'ADA vs SOL': ('ADAUSDz', 'SOLUSDz'),
            'BTC vs ADA': ('BTCUSDz', 'ADAUSDz'),

            # Cross-asset
            'Gold vs S&P500': ('XAUUSDz', 'US500z'),
            'EUR/USD vs Gold': ('EURUSDz', 'XAUUSDz'),
            'Oil vs USD/CAD': ('USOILz', 'USDCADz'),
        }

    def display_main_menu(self):
        """Display the enhanced main menu"""
        print("\n" + "=" * 70)
        print("   ENHANCED MULTI-PAIR TRADING STRATEGY SYSTEM")
        print("   With Interactive Spread Analysis & Z-Score Optimization")
        print("=" * 70)
        print("1. Quick Test with Spread Analysis (3-5 popular pairs)")
        print("2. Single Pair Deep Analysis (Choose one pair for detailed analysis)")
        print("3. Custom Pairs Test with Analysis")
        print("4. Comprehensive Test (Multiple pairs)")
        print("5. Z-Score Parameter Optimization")
        print("6. Interactive Spread Analysis Only")
        print("7. Configuration Settings")
        print("8. Check MT5 Symbol Availability")
        print("9. Exit")
        print("=" * 70)

    def get_user_choice(self, prompt, valid_range):
        """Get and validate user input"""
        while True:
            try:
                choice = int(input(prompt))
                if choice in valid_range:
                    return choice
                else:
                    print(f"Please enter a number between {min(valid_range)} and {max(valid_range)}")
            except ValueError:
                print("Please enter a valid number")

    def initialize_systems(self):
        """Initialize both backtest and spread analysis systems"""
        print("Initializing enhanced systems...")

        # Initialize backtest system
        self.backtest_system = MultiPairBacktestMT5(
            start_date=self.config['start_date'],
            end_date=self.config['end_date'],
            initial_capital=self.config['initial_capital'],
            timeframe=self.config['timeframe']
        )

        # Initialize spread analyzer
        self.spread_analyzer = SpreadAnalyzer(
            start_date=self.config['start_date'],
            end_date=self.config['end_date'],
            timeframe=self.config['timeframe']
        )

        # Check MT5 connection
        if self.backtest_system.initialize_mt5():
            print(f"✓ MT5 Connected Successfully")
            print(f"✓ Backtest System Initialized")
            print(f"✓ Spread Analyzer Initialized")
            print(f"  Period: {self.config['start_date']} to {self.config['end_date']}")
            print(f"  Capital per pair: ${self.config['initial_capital']:,}")
            print(f"  Timeframe: {self.get_timeframe_name()}")
            return True
        else:
            print("✗ Failed to initialize MT5 connection")
            return False

    def get_timeframe_name(self):
        """Get human-readable timeframe name"""
        timeframe_names = {
            mt5.TIMEFRAME_M1: "1 Minute",
            mt5.TIMEFRAME_M5: "5 Minutes",
            mt5.TIMEFRAME_M15: "15 Minutes",
            mt5.TIMEFRAME_M30: "30 Minutes",
            mt5.TIMEFRAME_H1: "1 Hour",
            mt5.TIMEFRAME_H4: "4 Hours",
            mt5.TIMEFRAME_D1: "Daily",
            mt5.TIMEFRAME_W1: "Weekly"
        }
        return timeframe_names.get(self.config['timeframe'], 'Unknown')

    def check_symbol_availability(self):
        """Check and display MT5 symbol availability"""
        print("\n" + "=" * 60)
        print("MT5 SYMBOL AVAILABILITY CHECK")
        print("=" * 60)

        if not self.initialize_systems():
            return

        availability = self.backtest_system.check_symbol_availability()

        # Show available pairs
        print("\nAVAILABLE PAIRS:")
        print("-" * 40)
        available_pairs = []

        for pair_name, (symbol1, symbol2) in self.available_pairs.items():
            if availability.get(symbol1, False) and availability.get(symbol2, False):
                available_pairs.append(pair_name)
                print(f"✓ {pair_name}")
            else:
                missing = []
                if not availability.get(symbol1, False):
                    missing.append(symbol1)
                if not availability.get(symbol2, False):
                    missing.append(symbol2)
                print(f"✗ {pair_name} (Missing: {', '.join(missing)})")

        print(f"\nSummary: {len(available_pairs)}/{len(self.available_pairs)} pairs available")
        return available_pairs

    def quick_test_with_analysis(self):
        """Run quick test with integrated spread analysis"""
        print("\n" + "=" * 60)
        print("QUICK TEST WITH SPREAD ANALYSIS")
        print("=" * 60)

        if not self.initialize_systems():
            return

        # Get available pairs
        availability = self.backtest_system.check_symbol_availability()
        available_pairs = []

        # Priority order for quick test
        priority_pairs = ['Gold vs Silver', 'EUR/USD vs GBP/USD', 'NASDAQ vs S&P500', 'BTC vs ETH']

        for pair_name in priority_pairs:
            if pair_name in self.available_pairs:
                symbol1, symbol2 = self.available_pairs[pair_name]
                if availability.get(symbol1, False) and availability.get(symbol2, False):
                    available_pairs.append(pair_name)
                    if len(available_pairs) >= 3:  # Limit for quick test
                        break

        if not available_pairs:
            print("No available pairs found for quick test!")
            return

        print(f"Testing pairs: {', '.join(available_pairs)}")

        # Run backtest
        self.results = self.backtest_system.run_multiple_pairs_backtest(
            pairs=available_pairs,
            entry_z=2.0,
            exit_z=0.5,
            stop_loss_z=3.0,
            risk_per_trade=0.01,
            lookback_window=self.config['lookback_window']
        )

        if self.results:
            self.display_enhanced_results(show_spread_analysis=True)

    def single_pair_deep_analysis(self):
        """Perform deep analysis on a single pair"""
        print("\n" + "=" * 60)
        print("SINGLE PAIR DEEP ANALYSIS")
        print("=" * 60)

        if not self.initialize_systems():
            return

        # Show available pairs
        availability = self.backtest_system.check_symbol_availability()
        available_pairs = []

        print("Available pairs for analysis:")
        for i, (pair_name, (symbol1, symbol2)) in enumerate(self.available_pairs.items(), 1):
            if availability.get(symbol1, False) and availability.get(symbol2, False):
                available_pairs.append((pair_name, symbol1, symbol2))
                print(f"  {i}. {pair_name}")

        if not available_pairs:
            print("No available pairs found!")
            return

        # Get user selection
        try:
            choice = int(input(f"\nSelect pair (1-{len(available_pairs)}): ")) - 1
            if 0 <= choice < len(available_pairs):
                pair_name, symbol1, symbol2 = available_pairs[choice]
            else:
                print("Invalid selection")
                return
        except ValueError:
            print("Invalid input")
            return

        print(f"\nPerforming deep analysis on: {pair_name}")
        print("=" * 50)

        # 1. Run spread analysis first
        print("1. Running comprehensive spread analysis...")
        try:
            spread_results = self.spread_analyzer.create_summary_dashboard(
                asset1_symbol=symbol1,
                asset2_symbol=symbol2,
                pair_name=pair_name,
                lookback_window=self.config['lookback_window']
            )

            # 2. Get optimal parameters from spread analysis
            if spread_results and spread_results.get('best_params'):
                best_params = spread_results['best_params']
                optimal_entry_z = best_params['entry_z']
                optimal_exit_z = best_params['exit_z']
                print(f"✓ Optimal parameters found: Entry={optimal_entry_z}, Exit={optimal_exit_z}")
            else:
                optimal_entry_z, optimal_exit_z = 2.0, 0.5
                print("Using default parameters: Entry=2.0, Exit=0.5")

        except Exception as e:
            print(f"Spread analysis failed: {e}")
            optimal_entry_z, optimal_exit_z = 2.0, 0.5

        # 3. Run backtest with optimal parameters
        print("2. Running backtest with optimal parameters...")

        custom_pairs = {pair_name: (symbol1, symbol2)}
        backtest_results = self.backtest_system.run_multiple_pairs_backtest(
            custom_pairs=custom_pairs,
            entry_z=optimal_entry_z,
            exit_z=optimal_exit_z,
            stop_loss_z=optimal_entry_z + 1.0,  # Stop loss 1 point beyond entry
            risk_per_trade=0.01,
            lookback_window=self.config['lookback_window']
        )

        # 4. Display comprehensive results
        if backtest_results:
            print("3. Displaying comprehensive results...")
            self.backtest_system.print_summary_table()

            # Show detailed individual pair analysis
            self.backtest_system.plot_individual_pair(pair_name)

            # Export option
            export_choice = input("\nExport detailed analysis to Excel? (y/n): ").strip().lower()
            if export_choice == 'y':
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"deep_analysis_{pair_name.replace('/', '_').replace(' ', '_')}_{timestamp}.xlsx"
                self.backtest_system.export_results(filename)

                # Also export spread analysis if available
                if spread_results:
                    spread_filename = f"spread_analysis_{pair_name.replace('/', '_').replace(' ', '_')}_{timestamp}.xlsx"
                    self.spread_analyzer.export_analysis_results(spread_results, spread_filename)
                    print(f"✓ Spread analysis exported to: {spread_filename}")

    def custom_pairs_test_with_analysis(self):
        """Run custom pairs test with integrated analysis"""
        print("\n" + "=" * 60)
        print("CUSTOM PAIRS TEST WITH ANALYSIS")
        print("=" * 60)

        if not self.initialize_systems():
            return

        print("Enter your custom pairs (format: NAME:SYMBOL1,SYMBOL2)")
        print("Example: Apple/Microsoft:AAPL,MSFT")
        print("Note: Use MT5 symbols (e.g., EURUSDz, XAUUSDz)")
        print("Enter 'done' when finished")

        custom_pairs = {}

        while True:
            pair_input = input("Enter pair (or 'done'): ").strip()

            if pair_input.lower() == 'done':
                break

            try:
                name, symbols = pair_input.split(':')
                symbol1, symbol2 = symbols.split(',')
                custom_pairs[name.strip()] = (symbol1.strip(), symbol2.strip())
                print(f"✓ Added: {name.strip()} ({symbol1.strip()}/{symbol2.strip()})")
            except ValueError:
                print("Invalid format. Use: NAME:SYMBOL1,SYMBOL2")

        if not custom_pairs:
            print("No pairs entered, returning to main menu")
            return

        print(f"\nTesting {len(custom_pairs)} custom pairs...")

        # Option to run spread analysis first
        analyze_spreads = input("Run spread analysis for optimization? (y/n): ").strip().lower()

        if analyze_spreads == 'y':
            print("Running spread analysis for parameter optimization...")
            for pair_name, (symbol1, symbol2) in custom_pairs.items():
                try:
                    print(f"Analyzing {pair_name}...")
                    spread_results = self.spread_analyzer.create_summary_dashboard(
                        asset1_symbol=symbol1,
                        asset2_symbol=symbol2,
                        pair_name=pair_name,
                        lookback_window=self.config['lookback_window']
                    )
                except Exception as e:
                    print(f"Analysis failed for {pair_name}: {e}")

        # Run backtest
        self.results = self.backtest_system.run_multiple_pairs_backtest(
            custom_pairs=custom_pairs,
            entry_z=2.0,
            exit_z=0.5,
            stop_loss_z=3.0,
            risk_per_trade=0.01,
            lookback_window=self.config['lookback_window']
        )

        if self.results:
            self.display_enhanced_results()

    def z_score_optimization(self):
        """Run z-score parameter optimization across multiple pairs"""
        print("\n" + "=" * 60)
        print("Z-SCORE PARAMETER OPTIMIZATION")
        print("=" * 60)

        if not self.initialize_systems():
            return

        # Select pairs for optimization
        availability = self.backtest_system.check_symbol_availability()
        available_pairs = []

        for pair_name, (symbol1, symbol2) in self.available_pairs.items():
            if availability.get(symbol1, False) and availability.get(symbol2, False):
                available_pairs.append((pair_name, symbol1, symbol2))

        if not available_pairs:
            print("No available pairs for optimization!")
            return

        # Show first few available pairs for selection
        print("Available pairs for optimization:")
        for i, (pair_name, _, _) in enumerate(available_pairs[:10], 1):
            print(f"  {i}. {pair_name}")

        # Get user selection
        try:
            choice = int(input(f"\nSelect pair for optimization (1-{min(10, len(available_pairs))}): ")) - 1
            if 0 <= choice < len(available_pairs):
                pair_name, symbol1, symbol2 = available_pairs[choice]
            else:
                print("Invalid selection")
                return
        except ValueError:
            print("Invalid input")
            return

        print(f"\nRunning z-score optimization for: {pair_name}")

        # Run comprehensive spread analysis for optimization
        try:
            spread_results = self.spread_analyzer.create_summary_dashboard(
                asset1_symbol=symbol1,
                asset2_symbol=symbol2,
                pair_name=pair_name,
                lookback_window=self.config['lookback_window']
            )

            if spread_results and 'performance_results' in spread_results:
                performance_df = spread_results['performance_results']

                print("\nTop 10 Parameter Combinations:")
                print("=" * 60)
                print(f"{'Entry Z':<8} {'Exit Z':<7} {'Sharpe':<8} {'Return':<10} {'Win Rate':<10} {'Trades':<8}")
                print("=" * 60)

                for i, (_, row) in enumerate(performance_df.head(10).iterrows()):
                    print(f"{row['entry_z']:<8.1f} {row['exit_z']:<7.1f} {row['sharpe_ratio']:<8.3f} "
                          f"{row['total_return']:<10.2%} {row['win_rate']:<10.1%} {int(row['total_trades']):<8}")

                # Ask if user wants to test the best parameters
                test_best = input("\nTest best parameters with full backtest? (y/n): ").strip().lower()
                if test_best == 'y':
                    best_params = performance_df.iloc[0]

                    custom_pairs = {pair_name: (symbol1, symbol2)}
                    results = self.backtest_system.run_multiple_pairs_backtest(
                        custom_pairs=custom_pairs,
                        entry_z=best_params['entry_z'],
                        exit_z=best_params['exit_z'],
                        stop_loss_z=best_params['entry_z'] + 1.0,
                        risk_per_trade=0.01,
                        lookback_window=self.config['lookback_window']
                    )

                    if results:
                        self.backtest_system.print_summary_table()
                        self.backtest_system.plot_individual_pair(pair_name)

        except Exception as e:
            print(f"Optimization failed: {e}")

    def interactive_spread_analysis(self):
        """Run interactive spread analysis only"""
        print("\n" + "=" * 60)
        print("INTERACTIVE SPREAD ANALYSIS")
        print("=" * 60)

        if not self.spread_analyzer:
            self.spread_analyzer = SpreadAnalyzer(
                start_date=self.config['start_date'],
                end_date=self.config['end_date'],
                timeframe=self.config['timeframe']
            )

        if not self.spread_analyzer.initialize_mt5():
            print("Failed to initialize MT5 for spread analysis")
            return

        # Get user input for custom analysis
        print("Enter pair details for analysis:")
        asset1 = input("First asset symbol (e.g., EURUSDz): ").strip()
        asset2 = input("Second asset symbol (e.g., GBPUSDz): ").strip()
        pair_name = input("Pair name (e.g., EUR/USD vs GBP/USD): ").strip()

        # Optional parameters
        lookback_str = input(f"Lookback window (default {self.config['lookback_window']}): ").strip()
        lookback = int(lookback_str) if lookback_str else self.config['lookback_window']

        try:
            print(f"\nRunning comprehensive spread analysis for {pair_name}...")
            results = self.spread_analyzer.create_summary_dashboard(
                asset1_symbol=asset1,
                asset2_symbol=asset2,
                pair_name=pair_name,
                lookback_window=lookback
            )

            if results:
                export_choice = input("\nExport analysis to Excel? (y/n): ").strip().lower()
                if export_choice == 'y':
                    self.spread_analyzer.export_analysis_results(results)

        except Exception as e:
            print(f"Analysis failed: {e}")

    def configuration_settings(self):
        """Display and modify configuration settings"""
        print("\n" + "=" * 60)
        print("CONFIGURATION SETTINGS")
        print("=" * 60)
        print(f"Start Date: {self.config['start_date']}")
        print(f"End Date: {self.config['end_date']}")
        print(f"Initial Capital: ${self.config['initial_capital']:,}")
        print(f"Timeframe: {self.get_timeframe_name()}")
        print(f"Lookback Window: {self.config['lookback_window']}")

        modify = input("\nModify settings? (y/n): ").strip().lower()
        if modify == 'y':
            # Start Date
            new_start = input(f"New start date ({self.config['start_date']}): ").strip()
            if new_start:
                self.config['start_date'] = new_start

            # End Date
            new_end = input(f"New end date ({self.config['end_date']}): ").strip()
            if new_end:
                self.config['end_date'] = new_end

            # Capital
            new_capital = input(f"New initial capital ({self.config['initial_capital']}): ").strip()
            if new_capital:
                try:
                    self.config['initial_capital'] = float(new_capital)
                except ValueError:
                    print("Invalid capital amount, keeping current value")

            # Timeframe
            print("\nTimeframe options:")
            print("1. 1 Hour")
            print("2. 4 Hours")
            print("3. Daily")
            timeframe_choice = input("Select timeframe (1-3): ").strip()

            timeframe_map = {
                '1': mt5.TIMEFRAME_H1,
                '2': mt5.TIMEFRAME_H4,
                '3': mt5.TIMEFRAME_D1
            }

            if timeframe_choice in timeframe_map:
                self.config['timeframe'] = timeframe_map[timeframe_choice]

            # Lookback window
            new_lookback = input(f"New lookback window ({self.config['lookback_window']}): ").strip()
            if new_lookback:
                try:
                    self.config['lookback_window'] = int(new_lookback)
                except ValueError:
                    print("Invalid lookback window, keeping current value")

            print("\n✓ Configuration updated!")

    def display_enhanced_results(self, show_spread_analysis=False):
        """Display comprehensive results with optional spread analysis"""
        if not self.results:
            print("No results to display")
            return

        print("\n" + "=" * 80)
        print("ENHANCED RESULTS ANALYSIS")
        print("=" * 80)

        # Print summary table
        self.backtest_system.print_summary_table()

        # Show basic plots
        show_plots = input("\nShow summary charts? (y/n): ").strip().lower()
        if show_plots == 'y':
            self.backtest_system.plot_summary_charts()

        # Show correlation analysis
        if len(self.results) > 1:
            show_corr = input("Show correlation analysis? (y/n): ").strip().lower()
            if show_corr == 'y':
                self.backtest_system.plot_correlation_heatmap()

        # Show individual pair details
        show_individual = input("Show detailed analysis for specific pairs? (y/n): ").strip().lower()
        if show_individual == 'y':
            self.show_individual_analysis()

        # Spread analysis option
        if show_spread_analysis:
            show_spread = input("Run detailed spread analysis for best pair? (y/n): ").strip().lower()
            if show_spread == 'y':
                self.run_spread_analysis_for_best_pair()

        # Export options
        self.export_options()

    def show_individual_analysis(self):
        """Show detailed analysis for individual pairs"""
        if not self.results:
            return

        available_pairs = [(pair, result) for pair, result in self.results.items()
                           if result['status'] == 'success']

        if not available_pairs:
            print("No successful pairs for individual analysis")
            return

        print("\nAvailable pairs for detailed analysis:")
        for i, (pair, result) in enumerate(available_pairs, 1):
            try:
                sharpe = self.backtest_system.summary_stats[
                    self.backtest_system.summary_stats['Pair'] == pair
                    ]['Sharpe Ratio'].iloc[0]
                print(f"  {i}. {pair} (Sharpe: {sharpe:.2f})")
            except:
                print(f"  {i}. {pair}")

        try:
            choice = int(input(f"\nEnter pair number (1-{len(available_pairs)}): ")) - 1
            if 0 <= choice < len(available_pairs):
                selected_pair = available_pairs[choice][0]
                print(f"\nDetailed analysis for {selected_pair}:")

                # Show backtest details
                self.backtest_system.plot_individual_pair(selected_pair)

                # Option for spread analysis
                spread_analysis = input("Run spread analysis for this pair? (y/n): ").strip().lower()
                if spread_analysis == 'y':
                    self.run_spread_analysis_for_pair(selected_pair)

            else:
                print("Invalid selection")
        except ValueError:
            print("Invalid input")

    def run_spread_analysis_for_pair(self, pair_name):
        """Run spread analysis for a specific pair"""
        if pair_name not in self.available_pairs:
            print(f"Pair {pair_name} not found in available pairs")
            return

        symbol1, symbol2 = self.available_pairs[pair_name]

        try:
            print(f"Running spread analysis for {pair_name}...")
            results = self.spread_analyzer.create_summary_dashboard(
                asset1_symbol=symbol1,
                asset2_symbol=symbol2,
                pair_name=pair_name,
                lookback_window=self.config['lookback_window']
            )

            if results:
                export_choice = input("Export spread analysis? (y/n): ").strip().lower()
                if export_choice == 'y':
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"spread_analysis_{pair_name.replace('/', '_').replace(' ', '_')}_{timestamp}.xlsx"
                    self.spread_analyzer.export_analysis_results(results, filename)

        except Exception as e:
            print(f"Spread analysis failed: {e}")

    def run_spread_analysis_for_best_pair(self):
        """Run spread analysis for the best performing pair"""
        if not self.backtest_system.summary_stats or self.backtest_system.summary_stats.empty:
            print("No summary statistics available")
            return

        best_pair = self.backtest_system.summary_stats.iloc[0]['Pair']
        print(f"Running spread analysis for best pair: {best_pair}")
        self.run_spread_analysis_for_pair(best_pair)

    def export_options(self):
        """Handle export options"""
        export = input("\nExport backtest results? (y/n): ").strip().lower()
        if export == 'y':
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"enhanced_backtest_results_{timestamp}.xlsx"
            self.backtest_system.export_results(filename)
            print(f"✓ Results exported: {filename}")

    def cleanup(self):
        """Clean up resources"""
        try:
            if self.backtest_system:
                self.backtest_system.shutdown_mt5()
            if self.spread_analyzer:
                self.spread_analyzer.shutdown_mt5()
        except:
            pass

    def run(self):
        """Main execution loop"""
        print("=" * 70)
        print("Welcome to the Enhanced Multi-Pair Trading Strategy System!")
        print("Now with Interactive Spread Analysis & Z-Score Optimization")
        print("=" * 70)

        try:
            while True:
                self.display_main_menu()
                choice = self.get_user_choice("Enter your choice: ", range(1, 10))

                if choice == 1:
                    self.quick_test_with_analysis()
                elif choice == 2:
                    self.single_pair_deep_analysis()
                elif choice == 3:
                    self.custom_pairs_test_with_analysis()
                elif choice == 4:
                    self.comprehensive_test()
                elif choice == 5:
                    self.z_score_optimization()
                elif choice == 6:
                    self.interactive_spread_analysis()
                elif choice == 7:
                    self.configuration_settings()
                elif choice == 8:
                    self.check_symbol_availability()
                elif choice == 9:
                    print("Thank you for using the Enhanced Multi-Pair Trading Strategy System!")
                    break

                # Ask if user wants to continue
                if choice != 9:
                    continue_choice = input("\nReturn to main menu? (y/n): ").strip().lower()
                    if continue_choice != 'y':
                        print("Thank you for using the Enhanced Multi-Pair Trading Strategy System!")
                        break

        except KeyboardInterrupt:
            print("\n\nProgram interrupted by user.")
        except Exception as e:
            print(f"\nAn error occurred: {e}")
            print("Please check your configuration and try again.")
        finally:
            self.cleanup()

    def comprehensive_test(self):
        """Run comprehensive test on multiple pairs with analysis option"""
        print("\n" + "=" * 60)
        print("COMPREHENSIVE TEST")
        print("=" * 60)

        if not self.initialize_systems():
            return

        print("This will test multiple pairs across different categories.")
        print("This may take several minutes to complete.")

        confirm = input("Continue? (y/n): ").strip().lower()
        if confirm != 'y':
            return

        # Get available pairs
        availability = self.backtest_system.check_symbol_availability()
        available_pairs = []

        # Select diverse pairs across categories
        category_pairs = {
            'forex': ['EUR/USD vs GBP/USD', 'USD/JPY vs AUD/USD'],
            'commodities': ['Gold vs Silver', 'WTI vs Brent'],
            'indices': ['NASDAQ vs S&P500', 'S&P500 vs FTSE'],
            'crypto': ['BTC vs ETH', 'BTC vs ADA'],
            'cross_asset': ['Gold vs S&P500', 'EUR/USD vs Gold']
        }

        comprehensive_pairs = {}

        for category, pairs in category_pairs.items():
            for pair_name in pairs:
                if pair_name in self.available_pairs:
                    symbol1, symbol2 = self.available_pairs[pair_name]
                    if availability.get(symbol1, False) and availability.get(symbol2, False):
                        comprehensive_pairs[pair_name] = (symbol1, symbol2)
                        available_pairs.append(pair_name)
                        break  # Take first available from each category

        if not comprehensive_pairs:
            print("No available pairs found for comprehensive test!")
            return

        print(f"Testing {len(comprehensive_pairs)} pairs across multiple categories...")
        for pair in available_pairs:
            print(f"  - {pair}")

        # Option to run spread analysis
        analyze_spreads = input("\nRun spread analysis for parameter optimization? (y/n): ").strip().lower()

        optimal_params = {}
        if analyze_spreads == 'y':
            print("Running spread analysis for each pair...")
            for pair_name, (symbol1, symbol2) in comprehensive_pairs.items():
                try:
                    print(f"Analyzing {pair_name}...")
                    spread_results = self.spread_analyzer.create_summary_dashboard(
                        asset1_symbol=symbol1,
                        asset2_symbol=symbol2,
                        pair_name=pair_name,
                        lookback_window=self.config['lookback_window']
                    )

                    if spread_results and spread_results.get('best_params'):
                        best = spread_results['best_params']
                        optimal_params[pair_name] = {
                            'entry_z': best['entry_z'],
                            'exit_z': best['exit_z']
                        }

                except Exception as e:
                    print(f"Analysis failed for {pair_name}: {e}")

        # Run backtest with optimal or default parameters
        if optimal_params:
            print("Using optimized parameters for each pair...")
            # For simplicity, use average optimal parameters
            avg_entry = sum(p['entry_z'] for p in optimal_params.values()) / len(optimal_params)
            avg_exit = sum(p['exit_z'] for p in optimal_params.values()) / len(optimal_params)
        else:
            avg_entry, avg_exit = 2.0, 0.5

        self.results = self.backtest_system.run_multiple_pairs_backtest(
            custom_pairs=comprehensive_pairs,
            entry_z=avg_entry,
            exit_z=avg_exit,
            stop_loss_z=avg_entry + 1.0,
            risk_per_trade=0.01,
            lookback_window=self.config['lookback_window']
        )

        if self.results:
            self.display_enhanced_results(show_spread_analysis=True)


def main():
    """Main entry point"""
    try:
        runner = EnhancedStrategyRunner()
        runner.run()
    except KeyboardInterrupt:
        print("\n\nProgram interrupted by user.")
    except Exception as e:
        print(f"\nAn error occurred: {e}")
        print("Please check your configuration and try again.")


if __name__ == "__main__":
    main()