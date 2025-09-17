#!/usr/bin/env python3
"""
Test Runner for Meta Prompt Engine

This script runs all tests for the Prompt Compiler system and provides
comprehensive test reporting.
"""

import unittest
import sys
import os
from io import StringIO
import time

# Add src to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import test modules
import test_compiler
import test_security
import test_ir


class ColoredTextTestResult(unittest.TextTestResult):
    """Enhanced test result with colored output"""
    
    def __init__(self, stream, descriptions, verbosity):
        super().__init__(stream, descriptions, verbosity)
        self.start_time = None
        self.test_times = {}
    
    def startTest(self, test):
        super().startTest(test)
        self.start_time = time.time()
    
    def stopTest(self, test):
        super().stopTest(test)
        if self.start_time:
            duration = time.time() - self.start_time
            self.test_times[str(test)] = duration
    
    def addSuccess(self, test):
        super().addSuccess(test)
        if self.verbosity > 1:
            self.stream.writeln(f"✅ {test} ... OK")
    
    def addError(self, test, err):
        super().addError(test, err)
        if self.verbosity > 1:
            self.stream.writeln(f"🚨 {test} ... ERROR")
    
    def addFailure(self, test, err):
        super().addFailure(test, err)
        if self.verbosity > 1:
            self.stream.writeln(f"❌ {test} ... FAIL")
    
    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        if self.verbosity > 1:
            self.stream.writeln(f"⏭️  {test} ... SKIPPED ({reason})")


def run_test_suite(test_module, suite_name):
    """Run a specific test suite"""
    print(f"\n{'='*60}")
    print(f"Running {suite_name} Tests")
    print(f"{'='*60}")
    
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromModule(test_module)
    
    runner = unittest.TextTestRunner(
        verbosity=2,
        resultclass=ColoredTextTestResult,
        stream=sys.stdout
    )
    
    start_time = time.time()
    result = runner.run(suite)
    end_time = time.time()
    
    # Print summary
    print(f"\n{'-'*40}")
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Skipped: {len(result.skipped)}")
    print(f"Time: {end_time - start_time:.2f}s")
    
    if result.failures:
        print(f"\nFailures:")
        for test, traceback in result.failures:
            print(f"  - {test}")
    
    if result.errors:
        print(f"\nErrors:")
        for test, traceback in result.errors:
            print(f"  - {test}")
    
    return result


def run_all_tests():
    """Run all test suites"""
    print("Meta Prompt Engine - Test Suite")
    print("Running comprehensive tests for all components")
    
    overall_start = time.time()
    
    # Test suites to run
    test_suites = [
        (test_ir, "IR (Intermediate Representation)"),
        (test_compiler, "Prompt Compiler"),
        (test_security, "Security System")
    ]
    
    total_tests = 0
    total_failures = 0
    total_errors = 0
    total_skipped = 0
    
    all_results = []
    
    # Run each test suite
    for test_module, suite_name in test_suites:
        try:
            result = run_test_suite(test_module, suite_name)
            all_results.append((suite_name, result))
            
            total_tests += result.testsRun
            total_failures += len(result.failures)
            total_errors += len(result.errors)
            total_skipped += len(result.skipped)
            
        except Exception as e:
            print(f"❌ Failed to run {suite_name} tests: {e}")
            total_errors += 1
    
    overall_end = time.time()
    
    # Overall summary
    print(f"\n{'='*80}")
    print(f"OVERALL TEST SUMMARY")
    print(f"{'='*80}")
    print(f"Total Tests: {total_tests}")
    print(f"Passed: {total_tests - total_failures - total_errors}")
    print(f"Failed: {total_failures}")
    print(f"Errors: {total_errors}")
    print(f"Skipped: {total_skipped}")
    print(f"Success Rate: {((total_tests - total_failures - total_errors) / max(1, total_tests) * 100):.1f}%")
    print(f"Total Time: {overall_end - overall_start:.2f}s")
    
    # Detailed results by suite
    if len(all_results) > 1:
        print(f"\nResults by Test Suite:")
        print(f"{'-'*50}")
        for suite_name, result in all_results:
            success_rate = ((result.testsRun - len(result.failures) - len(result.errors)) / max(1, result.testsRun) * 100)
            status = "✅ PASS" if len(result.failures) == 0 and len(result.errors) == 0 else "❌ FAIL"
            print(f"{suite_name:30} | {result.testsRun:3d} tests | {success_rate:5.1f}% | {status}")
    
    # Return overall success
    return total_failures == 0 and total_errors == 0


def run_specific_tests(pattern):
    """Run tests matching a specific pattern"""
    print(f"Running tests matching pattern: {pattern}")
    
    loader = unittest.TestLoader()
    
    # Load all tests
    all_tests = unittest.TestSuite()
    
    for module in [test_ir, test_compiler, test_security]:
        suite = loader.loadTestsFromModule(module)
        all_tests.addTest(suite)
    
    # Filter tests by pattern
    filtered_tests = unittest.TestSuite()
    
    def add_matching_tests(suite):
        for test in suite:
            if hasattr(test, '_tests'):  # Test suite
                add_matching_tests(test)
            else:  # Individual test
                if pattern.lower() in str(test).lower():
                    filtered_tests.addTest(test)
    
    add_matching_tests(all_tests)
    
    if filtered_tests.countTestCases() == 0:
        print(f"No tests found matching pattern: {pattern}")
        return False
    
    print(f"Found {filtered_tests.countTestCases()} matching tests")
    
    runner = unittest.TextTestRunner(verbosity=2, resultclass=ColoredTextTestResult)
    result = runner.run(filtered_tests)
    
    return len(result.failures) == 0 and len(result.errors) == 0


def check_dependencies():
    """Check if all required dependencies are available"""
    print("Checking dependencies...")
    
    required_modules = [
        'pydantic',
        'click', 
        'yaml',
        'jsonschema'
    ]
    
    missing = []
    
    for module in required_modules:
        try:
            __import__(module)
            print(f"✅ {module}")
        except ImportError:
            print(f"❌ {module} - MISSING")
            missing.append(module)
    
    if missing:
        print(f"\nMissing dependencies: {', '.join(missing)}")
        print("Install with: pip install -r requirements.txt")
        return False
    
    print("✅ All dependencies available")
    return True


def main():
    """Main test runner function"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Meta Prompt Engine Test Runner")
    parser.add_argument('--pattern', '-p', help='Run tests matching pattern')
    parser.add_argument('--check-deps', action='store_true', help='Check dependencies only')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    parser.add_argument('--suite', choices=['ir', 'compiler', 'security'], help='Run specific test suite')
    
    args = parser.parse_args()
    
    if args.check_deps:
        return 0 if check_dependencies() else 1
    
    # Check dependencies first
    if not check_dependencies():
        return 1
    
    success = True
    
    if args.pattern:
        success = run_specific_tests(args.pattern)
    elif args.suite:
        suite_map = {
            'ir': (test_ir, "IR (Intermediate Representation)"),
            'compiler': (test_compiler, "Prompt Compiler"), 
            'security': (test_security, "Security System")
        }
        
        test_module, suite_name = suite_map[args.suite]
        result = run_test_suite(test_module, suite_name)
        success = len(result.failures) == 0 and len(result.errors) == 0
    else:
        success = run_all_tests()
    
    if success:
        print("\n🎉 All tests passed!")
        return 0
    else:
        print("\n💥 Some tests failed!")
        return 1


if __name__ == '__main__':
    sys.exit(main())