import pytest
from app.security_ssrf import validate_target

def test_localhost_blocked():
    with pytest.raises(ValueError): validate_target("http://127.0.0.1:8000")

def test_scheme_validation():
    with pytest.raises(ValueError): validate_target("file:///etc/passwd")
