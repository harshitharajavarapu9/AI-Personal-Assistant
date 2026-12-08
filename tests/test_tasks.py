from backend.priority import calculate_priority

def test_high_importance_is_high():
    assert calculate_priority("", "High") == "High"

def test_low_importance_without_deadline_is_low():
    assert calculate_priority("", "Low") == "Low"
