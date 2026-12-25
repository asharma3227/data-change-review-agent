import subprocess
import sys


def test_version_command_is_available():
    result = subprocess.run([sys.executable, "-m", "data_review.cli", "--version"], capture_output=True, text=True, check=False)
    assert result.returncode == 0
    assert "data-review 0.1.0" in result.stdout
