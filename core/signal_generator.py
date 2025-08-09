import pandas as pd
import numpy as np


def generate_signals(df, entry_z=2.0, exit_z=0.5, stop_loss_z=3.0):
    """
    Generate trading signals based on z-score thresholds

    Parameters:
    - entry_z: Z-score threshold for entry
    - exit_z: Z-score threshold for exit
    - stop_loss_z: Z-score threshold for stop loss
    """
    df = df.copy()
    df['Signal'] = 0
    df['Position'] = 0

    # Track current position
    current_position = 0

    for i in range(1, len(df)):
        z_score = df['Zscore'].iloc[i]
        prev_position = current_position

        # Entry conditions
        if current_position == 0:  # No position
            if z_score > entry_z:
                current_position = -1  # Short spread (Short GC, Long SI)
            elif z_score < -entry_z:
                current_position = 1  # Long spread (Long GC, Short SI)

        # Exit conditions
        elif current_position == 1:  # Long spread position
            if z_score > -exit_z or z_score < -stop_loss_z:
                current_position = 0

        elif current_position == -1:  # Short spread position
            if z_score < exit_z or z_score > stop_loss_z:
                current_position = 0

        df.iloc[i, df.columns.get_loc('Position')] = current_position

        # Signal for new positions
        if current_position != prev_position:
            df.iloc[i, df.columns.get_loc('Signal')] = current_position

    return df


def calculate_position_metrics(df):
    """Calculate position-level metrics"""
    df = df.copy()

    # Identify position changes
    df['Position_Change'] = df['Position'].diff()

    # Entry and exit points
    df['Entry'] = (df['Position_Change'] != 0) & (df['Position'] != 0)
    df['Exit'] = (df['Position_Change'] != 0) & (df['Position'] == 0)

    # Calculate trade duration
    df['Trade_Duration'] = 0
    current_entry = None

    for i in range(len(df)):
        if df['Entry'].iloc[i]:
            current_entry = i
        elif df['Exit'].iloc[i] and current_entry is not None:
            duration = i - current_entry
            df.iloc[current_entry:i + 1, df.columns.get_loc('Trade_Duration')] = duration
            current_entry = None

    return df