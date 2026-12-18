"""Local launcher. Use streamlit_app.py as the Cloud entry point."""
import os, subprocess, sys
from pathlib import Path

root = Path(__file__).resolve().parent
os.chdir(root)
venv_python = root / ".signova-env" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")

def check():
    try:
        from importlib.metadata import version
        from packaging.requirements import Requirement
        for line in Path("requirements.txt").read_text().splitlines():
            if not line.strip(): continue
            req = Requirement(line)
            if version(req.name) not in req.specifier:
                print("Version mismatch:", req.name)
                return 1
        import glass_ui, qrcode, docx, matplotlib, research, openpyxl, streamlit, plotly.graph_objects, pandas, psycopg, psycopg_pool
        import storage, report, analysis_engine, visuals, diagnostics
        assert len(analysis_engine.PAGES)==64
        print("SIGNOVA startup check passed.")
        return 0
    except Exception as exc:
        print("Startup check:", type(exc).__name__, getattr(exc,"name",None) or str(exc)[:110])
        return 1

def main():
    if sys.argv[1:]==["--check"]:return check()
    if sys.version_info < (3,10):
        print("Use Python 3.12 in Anaconda Prompt.")
        return 1
    required = ["requirements.txt","streamlit_app.py","visuals.py","storage.py","analysis_engine.py","report.py",
                "glass_ui.py","research.py","insights.py","diagnostics.py","web/questionnaire.json","key.json"]
    missing=[f for f in required if not Path(f).is_file()]
    if missing:
        print("Extract the complete ZIP first. Missing:",", ".join(missing))
        return 1
    python=str(venv_python) if venv_python.exists() else sys.executable
    print("Checking the files and Python packages...",flush=True)
    if subprocess.call([python,__file__,"--check"]):
        print("Installing packages into a separate SIGNOVA environment. Keep this window open.",flush=True)
        if not venv_python.exists():
            subprocess.check_call([sys.executable,"-m","venv",".signova-env"])
        python=str(venv_python)
        subprocess.check_call([python,"-m","pip","install","-r","requirements.txt"])
        if subprocess.call([python,__file__,"--check"]):
            print("Startup check still failed. Report the startup check line only.")
            return 1
    if not Path(".streamlit/secrets.toml").exists() and not (Path.home()/".streamlit/secrets.toml").exists() and not os.environ.get("DATABASE_URL"):
        print("Missing private settings. Copy your existing .streamlit/secrets.toml into this project's .streamlit folder. Never upload it.")
        return 1
    print("Keep this window open. Local address http://localhost:8501",flush=True)
    return subprocess.call([python,"-m","streamlit","run","streamlit_app.py","--server.address=localhost","--server.port=8501","--server.headless=false"])

if __name__=="__main__":
    try:sys.exit(main())
    except subprocess.CalledProcessError:
        print("Package setup failed. Check the installation messages above and your internet connection.")
        sys.exit(1)
