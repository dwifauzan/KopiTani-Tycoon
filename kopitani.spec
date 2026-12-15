# PyInstaller build untuk itch.io: pyinstaller kopitani.spec
# Hasil: dist/KopiTani/ (Windows/Linux) atau dist/KopiTani.app (macOS).
import sys

a = Analysis(
    ["app.py"],
    datas=[("data/processed", "data/processed"),
           ("data/dummy", "data/dummy"),
           ("assets/png", "assets/png")],
    excludes=["pytest", "tkinter"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="KopiTani",
          console=False)
coll = COLLECT(exe, a.binaries, a.datas, name="KopiTani")
if sys.platform == "darwin":
    app = BUNDLE(coll, name="KopiTani.app",
                 bundle_identifier="io.itch.kopitani")
