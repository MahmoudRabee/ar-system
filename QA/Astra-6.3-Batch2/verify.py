"""Check the expanded public review. For the ZIP run the contained verifier."""
from pathlib import Path
import subprocess
import sys
import zipfile
base=Path(__file__).resolve().parent
with zipfile.ZipFile(base/'Muse-Batch2.zip') as archive:
    for name in archive.namelist():
        if archive.read(name)!=(base/'review'/name).read_bytes():
            raise SystemExit('Archive mismatch '+name)
        if not name.startswith('source/') and name!='verify.py' and archive.read(name)!=(base/name).read_bytes():
            raise SystemExit('Copy mismatch '+name)
sys.exit(subprocess.call([sys.executable,'-B',str(base/'review'/'verify.py'),*sys.argv[1:]]))
