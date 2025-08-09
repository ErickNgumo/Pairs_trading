#!/usr/bin/env python3
"""
Automated Setup Script for Multi-Pair Trading Strategy System
===========================================================

This script automatically creates the proper file structure and
sets up the multi-pair trading system.

Usage: python setup.py
"""

import os
import sys
import subprocess
from pathlib import Path


def create_directory_structure():
    """Create the required directory structure"""
    directories = [
        "data",
        "results",
        "core",
        "multi_pair_system",
        "examples"
    ]

    print("Creating directory structure...")
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"✓ Created: {directory}/")

    # Create __init__.py files
    init_files = [
        "core/__init__.py",
        "multi_pair_system/__init__.py"
    ]

    for init_file in init_files:
        Path(init_file).touch()
        print(f"✓ Created: {init_file}")


def create_requirements_file():
    """Create requirements.txt file"""
    requirements = """pandas>=1.5.0
numpy>=1.21.0
matplotlib>=3.5.0
seaborn>=0.11.0
yfinance>=0.2.0
statsmodels>=0.13.0
openpyxl>=3.0.0
scipy>=1.9.0
"""

    with open("requirements.txt", "w") as f:
        f.write(requirements)
    print("✓ Created: requirements.txt")


def create_gitignore():
    """Create .gitignore file"""
    gitignore_content = """# Data files
data/*.csv
data/*.xlsx
results/*.xlsx
results/*.csv

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
env/
venv/
trading_env/

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# Jupyter
.ipynb_checkpoints/

# Logs
*.log
"""

    with open(".gitignore", "w") as f:
        f.write(gitignore_content)
    print("✓ Created: .gitignore")


def create_sample_main():
    """Create a sample main.py file with basic structure"""
    main_content = '''#!/usr/bin/env python3
"""
Multi-Pair Trading Strategy - Main Entry Point

To complete setup:
1. Copy your original files to core/ folder
2. Copy multi_pair_backtest.py to multi_pair_system/ folder  
3. Copy config.py to multi_pair_system/ folder
4. Update import statements as described in the setup guide
"""

import sys
import os
import warnings

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

warnings.filterwarnings('ignore')

def main():
    """Main entry point"""
    print("Multi-Pair Trading Strategy System")
    print("=" * 40)

    try:
        # Try to import the system
        from multi_pair_system.multi_pair_backtest import MultiPairBacktest
        from multi_pair_system import config as cfg

        print("✓ System imports successful!")
        print("✓ Ready to run multi-pair backtests")

        # Initialize system
        system = MultiPairBacktest()
        print("✓ System initialized successfully")

        # Quick demo
        print("\\nRunning quick demo...")
        results = system.run_multiple_pairs_backtest(
            pairs=['Gold/Silver'],  # Start with just one pair
            max_workers=1
        )

        if results:
            system.print_summary_table()
            print("\\n🎉 Setup completed successfully!")
        else:
            print("⚠️  Demo completed but no results returned")

    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("\\nPlease complete the setup by:")
        print("1. Copying your original files to core/ folder")
        print("2. Copying new multi-pair files to multi_pair_system/ folder")
        print("3. Following the setup guide instructions")

    except Exception as e:
        print(f"❌ Error: {e}")
        print("\\nPlease check the setup guide for troubleshooting")

if __name__ == "__main__":
    main()
'''

    with open("main.py", "w") as f:
        f.write(main_content)
    print("✓ Created: main.py (template)")


def install_dependencies():
    """Install Python dependencies"""
    print("\\nInstalling Python dependencies...")
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", "requirements.txt"
        ])
        print("✓ Dependencies installed successfully!")
        return True
    except subprocess.CalledProcessError:
        print("❌ Failed to install dependencies")
        print("Please run manually: pip install -r requirements.txt")
        return False


def create_readme():
    """Create README.md file"""
    readme_content = """# Multi-Pair Trading Strategy System

## Setup Status
- [x] Directory structure created
- [x] Requirements file created
- [ ] Original files copied to core/ folder
- [ ] Multi-pair files copied to multi_pair_system/ folder
- [ ] Import statements updated

## Next Steps
1. Copy your original trading files to the `core/` folder
2. Copy the new multi-pair system files to `multi_pair_system/` folder
3. Update import statements in original files
4. Run `python main.py` to test the system

## Quick Start
```bash
# Install dependencies
pip install -r requirements.txt

# Run the system
python main.py
```

## File Structure
```
pairs_trading_system/
├── core/                 # Your original files go here
├── multi_pair_system/    # New multi-pair files go here
├── data/                 # Data storage
├── results/              # Results export
└── main.py              # Main entry point
```

See the setup guide for detailed instructions.
"""

    with open("README.md", "w") as f:
        f.write(readme_content)
    print("✓ Created: README.md")


def create_example_files():
    """Create example usage files"""

    # Quick demo example
    quick_demo = '''"""
Quick Demo - Multi-Pair Trading Strategy
"""

from multi_pair_system.multi_pair_backtest import MultiPairBacktest
from multi_pair_system import config as cfg

def run_quick_demo():
    # Initialize system
    system = MultiPairBacktest(
        start_date="2023-01-01",
        end_date="2024-12-31",
        initial_capital=10000
    )

    # Test a few popular pairs
    pairs = ['Gold/Silver', 'SPY/QQQ']

    print(f"Testing {len(pairs)} pairs...")
    results = system.run_multiple_pairs_backtest(
        pairs=pairs,
        entry_z=2.0,
        exit_z=0.5,
        max_workers=2
    )

    if results:
        system.print_summary_table()
        system.plot_summary_charts()

    return system

if __name__ == "__main__":
    demo_system = run_quick_demo()
'''

    with open("examples/quick_demo.py", "w") as f:
        f.write(quick_demo)
    print("✓ Created: examples/quick_demo.py")


def main():
    """Main setup function"""
    print("Multi-Pair Trading Strategy - Automated Setup")
    print("=" * 50)

    # Check if we're in the right place
    if os.path.exists("core") or os.path.exists("multi_pair_system"):
        print("⚠️  Setup directories already exist.")
        proceed = input("Continue anyway? (y/n): ").strip().lower()
        if proceed != 'y':
            print("Setup cancelled.")
            return

    # Create directory structure
    create_directory_structure()

    # Create configuration files
    create_requirements_file()
    create_gitignore()
    create_readme()
    create_sample_main()
    create_example_files()

    print("\\n" + "=" * 50)
    print("SETUP COMPLETED!")
    print("=" * 50)

    # Ask about dependency installation
    install_deps = input("\\nInstall Python dependencies now? (y/n): ").strip().lower()
    if install_deps == 'y':
        success = install_dependencies()
        if not success:
            print("\\nYou can install dependencies later with:")
            print("pip install -r requirements.txt")

    # Final instructions
    print("\\n" + "=" * 50)
    print("NEXT STEPS:")
    print("=" * 50)
    print("1. Copy your original files to the core/ folder:")
    print("   - data_loader.py")
    print("   - spread_analysis.py")
    print("   - signal_generator.py")
    print("   - trade_executor.py")
    print("   - pairs_backtest.py")
    print("   - performance_analytics.py")
    print("")
    print("2. Copy the new multi-pair files to multi_pair_system/:")
    print("   - multi_pair_backtest.py")
    print("   - config.py")
    print("")
    print("3. Update import statements in your original files")
    print("   (Change absolute imports to relative imports)")
    print("")
    print("4. Test the system:")
    print("   python main.py")
    print("")
    print("See README.md for detailed instructions!")


if __name__ == "__main__":
    main()