from pathlib import Path
import runpy


app_path = Path(__file__).with_name("streamlit_app.py")
runpy.run_path(str(app_path), run_name="__main__")
