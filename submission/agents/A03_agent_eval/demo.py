import sys, runpy
from pathlib import Path
sys.argv = ["eval_harness.py"]
runpy.run_path(str(Path(__file__).resolve().parent / "eval_harness.py"), run_name="__main__")
