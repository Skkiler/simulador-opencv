import subprocess
import sys


def test_cli_help_basico():
    proc = subprocess.run([sys.executable, "main.py", "--help"], capture_output=True, text=True)
    assert proc.returncode == 0
    assert "simular" in proc.stdout
    assert "ensaio" in proc.stdout
    assert "treinar-opencv" in proc.stdout
