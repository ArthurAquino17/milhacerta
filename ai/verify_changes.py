#!/usr/bin/env python3
"""Verification script for ai_engine.py enhancements."""
from ai.ai_engine import (
    _linear_trend,
    _rolling_trend,
    _exponential_smoothing,
    analyze_program,
    compare_programs,
    ai_analyze,
)

print("=" * 60)
print("Verifying ai_engine.py enhancements")
print("=" * 60)

# Test _linear_trend
print("\n1. Testing _linear_trend...")
assert _linear_trend([]) == 0.0, "Empty list should return 0.0"
assert _linear_trend([5.0]) == 0.0, "Single value should return 0.0"
assert _linear_trend([1.0, 2.0, 3.0, 4.0, 5.0]) > 0.9, "Positive trend"
print("   ✅ _linear_trend works correctly")

# Test _rolling_trend
print("\n2. Testing _rolling_trend...")
assert _rolling_trend([]) == 0.0, "Empty list should return 0.0"
assert _rolling_trend([1.0, 2.0], window=6) == 0.0, "Short list returns 0.0"
assert _rolling_trend([1.0, 2.0, 3.0, 4.0, 5.0, 6.0], window=6) > 0, "Positive trend"
print("   ✅ _rolling_trend works correctly")

# Test _exponential_smoothing
print("\n3. Testing _exponential_smoothing...")
assert _exponential_smoothing([]) == 0.0, "Empty list should return 0.0"
assert _exponential_smoothing([5.0, 5.0, 5.0]) == 0.0, "Constant values return 0.0"
assert _exponential_smoothing([10.0, 20.0, 30.0]) > 0, "Positive trend"
print("   ✅ _exponential_smoothing works correctly")

# Test that analyze_program includes new trend fields
print("\n4. Testing analyze_program output structure...")
# Make sure seed data exists by calling seed_from_catalog
from ai.ai_engine import seed_from_catalog
seed_from_catalog(force=False)
result = analyze_program("SMI")  # Smiles program
if result.get("available"):
    assert "trend_slope_rolling" in result, "Must have trend_slope_rolling"
    assert "trend_slope_ema" in result, "Must have trend_slope_ema"
    print(f"   ✅ analyze_program has new fields: rolling={result['trend_slope_rolling']}, ema={result['trend_slope_ema']}")
else:
    print("   ⚠️  No data available for SMI program")

# Test compare_programs
print("\n5. Testing compare_programs...")
comparison = compare_programs()
if comparison.get("ranking"):
    print(f"   ✅ Compared {len(comparison['ranking'])} programs")
else:
    print("   ⚠️  No ranking data available")

# Test ai_analyze
print("\n6. Testing ai_analyze...")
analysis = ai_analyze()
if analysis.get("available"):
    print(f"   ✅ AI Analysis has {len(analysis.get('insights', []))} insights")
    print(f"   ✅ Recommendation: {analysis.get('recommendation', {}).get('best_program_name', 'N/A')}")
else:
    print("   ⚠️  AI not available")

print("\n" + "=" * 60)
print("Verification complete!")
print("=" * 60)