from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).with_name("analysis_base.py")), run_name="__main__")
runpy.run_path(str(Path(__file__).with_name("acm_extensions.py")), run_name="__main__")

