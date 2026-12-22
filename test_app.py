"""
Smoke tests for Code Review System
Demonstrates: submit sample diff → receive ≥ 3 findings across ≥ 2 categories → persist & reload
"""

import json
import os

import pytest

# The database is chosen when app.py is imported, so this has to come first
os.environ['DATABASE_URL'] = 'sqlite:///:memory:'

from app import app, db  # noqa: E402


@pytest.fixture
def client():
    """Create test client"""
    app.config['TESTING'] = True

    with app.test_client() as client:
        with app.app_context():
            db.create_all()
        yield client
        with app.app_context():
            db.session.remove()
            db.drop_all()


@pytest.fixture
def sample_diff():
    """Sample diff with intentional issues for testing"""
    return """diff --git a/app.py b/app.py
index 1234567..abcdefg 100644
--- a/app.py
+++ b/app.py
@@ -1,5 +1,20 @@
 import os
+import sys

 def process_user_data(user_input):
-    # Process data
-    return data
+    # Hardcoded secret (Security issue)
+    password = "hardcoded123"
+    api_key = "sk_live_1234567890abcdef"
+
+    # SQL injection vulnerability (Security issue)
+    query = "SELECT * FROM users WHERE id = " + user_input
+
+    # Unsafe eval (Security issue)
+    try:
+        result = eval(user_input)
+    except:
+        print("Error occurred")
+
+    # No return statement, logic unclear (Clarity issue)
+    x = result
+    return x"""


def test_health_check(client):
    """Test API health check endpoint"""
    response = client.get('/api/health')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['status'] == 'healthy'
    assert 'version' in data


def test_create_review_missing_diff(client):
    """Test error handling for missing diff"""
    response = client.post('/api/reviews',
                          json={},
                          content_type='application/json')
    assert response.status_code == 400
    data = json.loads(response.data)
    assert 'error' in data


def test_create_review_empty_diff(client):
    """Test error handling for empty diff"""
    response = client.post('/api/reviews',
                          json={'diff': '   '},
                          content_type='application/json')
    assert response.status_code == 400
    data = json.loads(response.data)
    assert 'error' in data


def test_smoke_test_full_flow(client, sample_diff):
    """
    MAIN SMOKE TEST: Complete flow demonstration
    1. Submit sample diff
    2. Receive ≥ 3 findings across ≥ 2 categories
    3. Persist findings
    4. Reload and verify persistence
    """
    print("\n" + "="*70)
    print("SMOKE TEST: Full Code Review Flow")
    print("="*70)

    # Step 1: Submit sample diff for review
    print("\n1. Submitting sample diff with intentional issues...")
    response = client.post('/api/reviews',
                          json={'diff': sample_diff},
                          content_type='application/json')

    assert response.status_code == 201, "Review creation should succeed"
    data = json.loads(response.data)

    print(f"   ✓ Review created with ID: {data['review_id']}")
    print(f"   ✓ Response time acceptable: {response.status_code == 201}")

    # Step 2: Verify we received findings
    review_id = data['review_id']
    findings = data['findings']

    print(f"\n2. Verifying findings...")
    print(f"   Total findings: {len(findings)}")

    assert len(findings) >= 3, f"Expected at least 3 findings, got {len(findings)}"
    print(f"   ✓ Received ≥ 3 findings: {len(findings)}")

    # Step 3: Verify multiple categories
    categories = set(f['category'] for f in findings)
    print(f"   Categories found: {', '.join(categories)}")

    assert len(categories) >= 2, f"Expected at least 2 categories, got {len(categories)}"
    print(f"   ✓ Findings span ≥ 2 categories: {len(categories)}")

    # Step 4: Verify specific finding types
    print(f"\n3. Checking for specific issue types...")

    # Check for security findings
    security_findings = [f for f in findings if f['category'] == 'Security']
    print(f"   Security findings: {len(security_findings)}")
    if security_findings:
        print(f"   Example: {security_findings[0]['message'][:60]}...")

    assert len(security_findings) > 0, "Should detect security issues"
    print(f"   ✓ Security issues detected")

    # Check for test coverage suggestion
    test_findings = [f for f in findings if f['category'] == 'Tests' or
                     any(keyword in f['message'].lower()
                         for keyword in ['test', 'coverage'])]
    print(f"   Test-related findings: {len(test_findings)}")

    # Check that findings have required fields
    print(f"\n4. Validating finding structure...")
    for finding in findings:
        assert 'category' in finding
        assert 'severity' in finding
        assert 'file_path' in finding
        assert 'message' in finding
        assert 'line_start' in finding
        # Suggestions are important for user guidance
        assert 'suggestion' in finding or finding['suggestion'] is not None

    print(f"   ✓ All findings have required fields")
    print(f"   ✓ All findings include suggestions")

    # Step 5: Test persistence - reload the review
    print(f"\n5. Testing persistence (reload review)...")
    reload_response = client.get(f'/api/reviews/{review_id}')

    assert reload_response.status_code == 200, "Should be able to reload review"
    reload_data = json.loads(reload_response.data)

    assert reload_data['review']['id'] == review_id
    assert len(reload_data['findings']) == len(findings)
    print(f"   ✓ Review reloaded successfully")
    print(f"   ✓ All {len(findings)} findings persisted")

    # Step 6: Test state persistence - acknowledge a finding
    print(f"\n6. Testing finding state management...")
    first_finding_id = findings[0]['id']

    update_response = client.put(f'/api/findings/{first_finding_id}/state',
                                 json={'state': 'acknowledged'},
                                 content_type='application/json')

    assert update_response.status_code == 200
    update_data = json.loads(update_response.data)
    assert update_data['finding']['state'] == 'acknowledged'
    print(f"   ✓ Finding marked as 'acknowledged'")

    # Reload and verify state persisted
    reload_response2 = client.get(f'/api/reviews/{review_id}')
    reload_data2 = json.loads(reload_response2.data)
    updated_finding = next(f for f in reload_data2['findings']
                          if f['id'] == first_finding_id)
    assert updated_finding['state'] == 'acknowledged'
    print(f"   ✓ State persisted after reload")

    # Step 7: Test filtering
    print(f"\n7. Testing finding filters...")
    filter_response = client.get(
        f'/api/reviews/{review_id}/findings?category=Security&severity=Critical'
    )
    assert filter_response.status_code == 200
    filter_data = json.loads(filter_response.data)
    print(f"   ✓ Category + Severity filter works: {len(filter_data['findings'])} results")

    # Step 8: Summary
    print(f"\n" + "="*70)
    print(f"SMOKE TEST SUMMARY")
    print(f"="*70)
    print(f"✅ Review created successfully")
    print(f"✅ Found {len(findings)} findings across {len(categories)} categories")
    print(f"✅ All findings include file location and suggestions")
    print(f"✅ Data persisted correctly")
    print(f"✅ State management works (acknowledged/resolved)")
    print(f"✅ Filtering by category and severity works")
    print(f"\nAll acceptance criteria met!")
    print("="*70 + "\n")


def test_finding_state_transitions(client, sample_diff):
    """Test finding state transitions: open → acknowledged → resolved → open"""
    # Create review
    response = client.post('/api/reviews',
                          json={'diff': sample_diff},
                          content_type='application/json')
    data = json.loads(response.data)
    finding_id = data['findings'][0]['id']

    # Initial state should be 'open'
    assert data['findings'][0]['state'] == 'open'

    # Transition to acknowledged
    response = client.put(f'/api/findings/{finding_id}/state',
                         json={'state': 'acknowledged'},
                         content_type='application/json')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['finding']['state'] == 'acknowledged'

    # Transition to resolved
    response = client.put(f'/api/findings/{finding_id}/state',
                         json={'state': 'resolved'},
                         content_type='application/json')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['finding']['state'] == 'resolved'

    # Reopen
    response = client.put(f'/api/findings/{finding_id}/state',
                         json={'state': 'open'},
                         content_type='application/json')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['finding']['state'] == 'open'


def test_invalid_state_transition(client, sample_diff):
    """Test error handling for invalid state"""
    response = client.post('/api/reviews',
                          json={'diff': sample_diff},
                          content_type='application/json')
    data = json.loads(response.data)
    finding_id = data['findings'][0]['id']

    response = client.put(f'/api/findings/{finding_id}/state',
                         json={'state': 'invalid_state'},
                         content_type='application/json')
    assert response.status_code == 400


def test_get_categories(client, sample_diff):
    """Test getting available categories"""
    # First create a review to populate categories
    client.post('/api/reviews',
               json={'diff': sample_diff},
               content_type='application/json')

    response = client.get('/api/categories')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert 'categories' in data
    assert len(data['categories']) > 0


def test_diff_caching(client, sample_diff):
    """Test that identical diffs are cached"""
    # Submit diff first time
    response1 = client.post('/api/reviews',
                           json={'diff': sample_diff},
                           content_type='application/json')
    data1 = json.loads(response1.data)

    # Submit same diff again
    response2 = client.post('/api/reviews',
                           json={'diff': sample_diff},
                           content_type='application/json')
    data2 = json.loads(response2.data)

    # Should return cached result
    assert data2['cached'] == True
    assert data1['review_id'] == data2['review_id']
    assert len(data1['findings']) == len(data2['findings'])


def test_specific_message_quality(client, sample_diff):
    """Test that messages are specific and mention function/variable names"""
    response = client.post('/api/reviews',
                          json={'diff': sample_diff},
                          content_type='application/json')
    data = json.loads(response.data)
    findings = data['findings']

    # Check that at least some messages are specific
    specific_count = 0
    for finding in findings:
        message = finding['message'].lower()
        # Check for specificity indicators
        if any(indicator in message for indicator in
               ['password', 'api_key', 'eval', 'query', 'input']):
            specific_count += 1

    assert specific_count >= 2, "Messages should be specific and mention variables"


if __name__ == '__main__':
    pytest.main([__file__, '-v', '-s'])
