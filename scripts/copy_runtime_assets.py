import os
import shutil
from pathlib import Path

def copy_voice_assets():
    src_base = Path(r"D:\Projects\TS\UI\truesight-ai-system\truesight-voice-analysis\voice_service\app")
    dest_base = Path(r"D:\Projects\TRUESIGHT\backend\app\legacy\voice\app")

    if not src_base.exists():
        print(f"Source voice directory not found: {src_base}")
        return

    dest_base.mkdir(parents=True, exist_ok=True)

    allowlist_files = [
        "__init__.py",
        "deep_feature_extractor.py",
        "explanation.py",
        "feature_extractor.py",
        "live_analyzer.py",
        "live_audio.py",
        "live_manager.py",
        "model.py",
        "model_loader.py",
        "predictor.py",
        "utils.py"
    ]

    for filename in allowlist_files:
        src_file = src_base / filename
        if src_file.exists():
            dest_file = dest_base / filename
            dest_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_file, dest_file)
            print(f"Copied voice file: {filename}")
        else:
            print(f"Warning: voice source file not found: {src_file}")

    # Copy models
    models_src = src_base / "models"
    models_dest = dest_base / "models"
    models_dest.mkdir(parents=True, exist_ok=True)

    model_files = ["deception_model.pkl", "model_metadata.json"]
    for mfile in model_files:
        src_m = models_src / mfile
        if src_m.exists():
            shutil.copy2(src_m, models_dest / mfile)
            print(f"Copied model asset: {mfile}")
        else:
            print(f"Warning: model asset not found: {src_m}")

if __name__ == "__main__":
    copy_voice_assets()
