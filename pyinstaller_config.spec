# PyInstaller configuration file for standalone .exe distribution
# This spec file bundles the stress-testing engine into a single executable

block_cipher = None

a = Analysis(
    ['stress_test_cli.py'],  # Main entry point
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=['scipy.special', 'scipy.linalg', 'scipy.stats'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludedimports=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='InsuranceStressTest',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,  # Show console window (set to False for GUI-only)
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
