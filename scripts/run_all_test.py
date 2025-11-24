"""
Run all examples to verify everything works correctly.
This script runs each example in sequence and reports success/failure.
"""

import subprocess
import sys
import os
from pathlib import Path

# List of examples to run 
TESTS = [
    "test_pickuptips.py",
    "test_aspirate_dispense_mix.py",
    "test_transfer.py",
    "test_transfer_mixture.py",
    "test_complex_transfer.py",
    "test_fill_plate.py",
    "test_serial_dilution.py",
    "test_formulate_from_csv.py",
    "test_multi_dilutions.py",
]


def run_test(test_name):
    """Run a single example and return success status."""
    test_path = Path("scripts") / test_name
    
    if not test_path.exists():
        return False, f"File not found: {test_path}"
    
    try:
        result = subprocess.run(
            [sys.executable, str(test_path)],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            return True, "Success"
        else:
            return False, f"Exit code {result.returncode}: {result.stderr[:200]}"
    
    except Exception as e:
        return False, f"Exception: {str(e)[:200]}"


def main():
    print("=" * 80)
    print("Running All Tests")
    print("=" * 80)
    
    results = {}
    passed = 0
    failed = 0
    
    for i, test in enumerate(TESTS, 1):
        print(f"[{i}/{len(TESTS)}] Running {test}...", end=" ")
        success, message = run_test(test)
        results[test] = (success, message)
        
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
    print(f"Total: {len(TESTS)} tests")
    print(f"Passed: {passed} ✓")
    print(f"Failed: {failed} ✗")
    
    if failed > 0:
        print("\nFailed tests:")
        for test, (success, message) in results.items():
            if not success:
                print(f"  - {test}: {message}")
    
    print("=" * 80)
    
    # Exit with appropriate code
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
