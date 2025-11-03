"""
Run all examples to verify everything works correctly.
This script runs each example in sequence and reports success/failure.
"""

import subprocess
import sys
import os
from pathlib import Path

# List of examples to run 
EXAMPLES = [
    "example1_pickuptips.py",
    "example2_aspirate_dispense_mix.py",
    "example3_transfer.py",
    "example4_transfer_mixture.py",
    "example5_complex_transfer.py",
    "example6_fill_plate.py",
    "example7_serial_dilution.py",
    "example8_formulate_from_csv.py",
    "example9_multi_dilutions.py",
]


def run_example(example_name):
    """Run a single example and return success status."""
    example_path = Path("examples") / example_name
    
    if not example_path.exists():
        return False, f"File not found: {example_path}"
    
    try:
        result = subprocess.run(
            [sys.executable, str(example_path)],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            return True, "Success"
        else:
            return False, f"Exit code {result.returncode}: {result.stderr[:200]}"
    
    except subprocess.TimeoutExpired:
        return False, "Timeout (>30s)"
    except Exception as e:
        return False, f"Exception: {str(e)[:200]}"


def main():
    print("=" * 80)
    print("Running All Examples")
    print("=" * 80)
    print("      These require special error CSV files to demonstrate validation.\n")
    
    results = {}
    passed = 0
    failed = 0
    
    for i, example in enumerate(EXAMPLES, 1):
        print(f"[{i}/{len(EXAMPLES)}] Running {example}...", end=" ")
        success, message = run_example(example)
        results[example] = (success, message)
        
        if success:
            print("✓ PASSED")
            passed += 1
        else:
            print(f"✗ FAILED")
            print(f"    Error: {message}")
            failed += 1
    
    # Summary
    print("\n" + "=" * 80)
    print("Summary")
    print("=" * 80)
    print(f"Total: {len(EXAMPLES)} examples")
    print(f"Passed: {passed} ✓")
    print(f"Failed: {failed} ✗")
    
    if failed > 0:
        print("\nFailed examples:")
        for example, (success, message) in results.items():
            if not success:
                print(f"  - {example}: {message}")
    
    print("=" * 80)
    
    # Exit with appropriate code
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
