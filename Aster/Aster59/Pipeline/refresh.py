from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials, terrace
materials.build()
import face_shadow
face_shadow.configure()
terrace.build()
