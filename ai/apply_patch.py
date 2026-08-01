#!/usr/bin/env python3
"""
Manual patch application script for ai_engine.py

This script reads the current ai/ai_engine.py file and applies the necessary
changes to add rolling trend and exponential smoothing trend functions.
"""

import re
from pathlib import Path

def apply_patch():
    source_path = Path("ai/ai_engine.py")
    
    if not source_path.exists():
        print(f"Error: {source_path} not found")
        return
    
    content = source_path.read_text(encoding="utf-8")
    
    # Define the new functions to insert after _linear_trend
    new_functions = '''

def _rolling_trend(values:list[float], window: int = 6) -> float:
    """Calculate linear trend over the last `window` points (better for short-term trends)."""
    if len(values) < window:
        return 0.0
    recent = values[-window:]
    xs = list(range(len(recent)))
    mean_x = sum(xs) / len(xs)
    mean_y = sum(recent) / len(recent)
    num = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, recent))
    den = sum((x - mean_x) ** 2 for x in xs)
    return num / den if den != 0 else 0.0

def _exponential_smoothing(values: list[float], alpha: float = 0.3) -> float:
    """Calculate exponential smoothing trend coefficient."""
    if not values:
        return 0.0
    smoothed = [values[0]]
    for v in values[1:]:
        smoothed.append(alpha * v + (1 - alpha) * smoothed[-1])
    return _linear_trend(smoothed)
'''
    
    # Insert new functions after _linear_trend
    pattern = r'(def _linear_trend\(values: list\[float\]\) -> float:.*?return num / den)'
    replacement = r'\1' + new_functions
    
    content = re.sub(pattern, replacement, content, flags=re.DOTALL)
    
    # Update analyze_program to use rolling trend for direction
    old_direction_code = '''    # Direcao da tendencia (soh considera relevante se passar de 1% do valor).
    if slope > 0.01:
        direction = "subindo"
    elif slope < -0.01:
        direction = "caindo"
    else:
        direction = "estavel"'''
    
    new_direction_code = '''
    # Multiple trend indicators for richer analysis.
    slope_rolling = _rolling_trend(cpms, window=6)
    slope_ema = _exponential_smoothing(cpms)

    # Primary direction based on rolling trend (more responsive to recent changes).
    if slope_rolling > 0.01:
        direction = "subindo"
    elif slope_rolling < -0.01:
        direction = "caindo"
    else:
        direction = "estavel"'''
    
    content = content.replace(old_direction_code, new_direction_code)
    
    # Add new trend fields to return statement
    old_return = '''        "trend_slope": round(slope, 4),
        "trend_direction": direction,
        "series": series,'''
    
    new_return = '''        "trend_slope": round(slope, 4),
        "trend_direction": direction,
        "trend_slope_rolling": round(slope_rolling, 4),
        "trend_slope_ema": round(slope_ema, 4),
        "series": series,'''
    
    content = content.replace(old_return, new_return)
    
    # Write the updated content
    source_path.write_text(content, encoding="utf-8")
    print(f"✅ Patch applied successfully to {source_path}")

if __name__ == "__main__":
    apply_patch()