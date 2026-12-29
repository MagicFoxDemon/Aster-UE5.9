from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import face_shadow,terrace
face_shadow.configure()
terrace.build()
