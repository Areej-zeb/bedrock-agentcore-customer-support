"""
Test script for Pakistani PII redaction in guardrails
Tests CNIC, mobile numbers, passport, and landline redaction
"""

import re

# Regex patterns for Pakistani PII (matching CDK configuration)
PATTERNS = {
    "CNIC": {
        "pattern": r"\b\d{5}-\d{7}-\d{1}\b|\b\d{13}\b",
        "test_cases": [
            ("Valid CNIC with dashes", "12345-1234567-1", True),
            ("Valid CNIC without dashes", "1234512345671", True),
            ("Invalid CNIC (wrong format)", "12345-12345-1", False),
            ("Not a CNIC", "Hello world", False),
        ]
    },
    "Mobile": {
        "pattern": r"\b(?:\+92|0)?3\d{2}[-\s]?\d{7}\b",
        "test_cases": [
            ("Mobile with +92", "+92-300-1234567", True),
            ("Mobile with 0", "0300-1234567", True),
            ("Mobile without prefix", "300-1234567", True),
            ("Mobile no dashes", "03001234567", True),
            ("Mobile with spaces", "0300 1234567", True),
            ("Invalid mobile", "0400-1234567", False),
            ("Not a mobile", "Hello", False),
        ]
    },
    "Passport": {
        "pattern": r"\b[A-Z]{2}\d{7}\b",
        "test_cases": [
            ("Valid passport", "AB1234567", True),
            ("Valid passport lowercase", "ab1234567", False),  # Pattern is uppercase only
            ("Invalid passport (3 letters)", "ABC1234567", False),
            ("Invalid passport (6 digits)", "AB123456", False),
            ("Not a passport", "Hello123", False),
        ]
    },
    "Landline": {
        "pattern": r"\b0\d{2,3}[-\s]?\d{7,8}\b",
        "test_cases": [
            ("Karachi landline", "021-12345678", True),
            ("Lahore landline", "042-1234567", True),
            ("No dashes", "02112345678", True),
            ("With spaces", "021 12345678", True),
            ("Invalid (no 0)", "21-12345678", False),
            ("Not a landline", "Hello", False),
        ]
    }
}


def test_pattern(pattern_name, regex, test_cases):
    """Test a regex pattern against test cases"""
    print(f"\n{'='*60}")
    print(f"Testing: {pattern_name}")
    print(f"{'='*60}")
    
    pattern = re.compile(regex)
    passed = 0
    failed = 0
    
    for description, test_string, should_match in test_cases:
        match = pattern.search(test_string)
        matched = match is not None
        
        if matched == should_match:
            status = "✅ PASS"
            passed += 1
        else:
            status = "❌ FAIL"
            failed += 1
        
        print(f"{status} | {description}")
        print(f"   Input: '{test_string}'")
        print(f"   Expected: {'Match' if should_match else 'No Match'}, Got: {'Match' if matched else 'No Match'}")
        if match:
            print(f"   Matched: '{match.group()}'")
        print()
    
    return passed, failed


def main():
    """Run all PII pattern tests"""
    print("\n" + "="*60)
    print("PAKISTANI PII REGEX PATTERN TESTING")
    print("="*60)
    print("\nThese patterns are used in Bedrock Guardrails to protect")
    print("Pakistani personal information (CNIC, mobile, passport, landline)")
    print("="*60)
    
    total_passed = 0
    total_failed = 0
    
    for pii_type, config in PATTERNS.items():
        passed, failed = test_pattern(pii_type, config["pattern"], config["test_cases"])
        total_passed += passed
        total_failed += failed
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    print(f"Total Passed: {total_passed}")
    print(f"Total Failed: {total_failed}")
    print(f"Success Rate: {total_passed}/{total_passed + total_failed} ({100*total_passed/(total_passed+total_failed):.1f}%)")
    print("="*60 + "\n")
    
    # Example usage in agent
    print("="*60)
    print("EXAMPLE: How these patterns work in the agent")
    print("="*60)
    print("\nUser: My CNIC is 12345-1234567-1 and phone is 0300-1234567")
    print("Agent receives: My CNIC is [BLOCKED] and phone is [PHONE_1]")
    print("\nUser: Contact me at AB1234567")
    print("Agent receives: Contact me at [BLOCKED]")
    print("\nThis protects customer privacy automatically!")
    print("="*60 + "\n")
    
    return total_failed == 0


if __name__ == "__main__":
    import sys
    success = main()
    sys.exit(0 if success else 1)
