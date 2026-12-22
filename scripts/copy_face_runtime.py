import shutil
from pathlib import Path

SRC_AU = Path(r"D:\Projects\TS\truesight-ai-system\RealTime-Facial-Expression-Recognition\AU")
SRC_ROOT_MODELS = Path(r"D:\Projects\TS\truesight-ai-system\RealTime-Facial-Expression-Recognition\models")
TARGET_FACE = Path(r"D:\Projects\TRUESIGHT\backend\app\legacy\face")

PACKAGES = [
    "au_detection",
    "capture",
    "config",
    "detection",
    "gaze",
    "head_pose",
    "landmarks",
    "ml_models",
    "outputs",
    "pipeline",
    "temporal_spotting",
    "tracking",
    "visualization",
]

MODELS = [
    "deception_mlp.pth",
    "enet_b0_8_best_vgaf.pt",
    "expression_cnn.pth",
    "macro_transformer.pth",
    "micro_lstm.pth",
]


def main():
    TARGET_FACE.mkdir(parents=True, exist_ok=True)

    facial_cues_src = SRC_AU / "facial_cues"
    facial_cues_target = TARGET_FACE / "facial_cues"
    facial_cues_target.mkdir(parents=True, exist_ok=True)

    init_file = facial_cues_src / "__init__.py"
    if init_file.exists():
        shutil.copy2(init_file, facial_cues_target / "__init__.py")

    for pkg in PACKAGES:
        src_pkg = facial_cues_src / pkg
        target_pkg = facial_cues_target / pkg
        if src_pkg.exists():
            if target_pkg.exists():
                shutil.rmtree(target_pkg)
            shutil.copytree(
                src_pkg,
                target_pkg,
                ignore=shutil.ignore_patterns("training", "tests", "output", "__pycache__")
            )
            print(f"Copied package {pkg}")

    config_src = facial_cues_src / "config" / "default.yaml"
    config_target = facial_cues_target / "config"
    config_target.mkdir(parents=True, exist_ok=True)
    if config_src.exists():
        shutil.copy2(config_src, config_target / "default.yaml")
        print("Copied facial_cues/config/default.yaml")

    models_target = TARGET_FACE / "models"
    models_target.mkdir(parents=True, exist_ok=True)

    for m in MODELS:
        src1 = SRC_AU / "models" / m
        src2 = SRC_ROOT_MODELS / m
        target_m = models_target / m
        if src1.exists():
            shutil.copy2(src1, target_m)
            print(f"Copied model {m} from AU/models")
        elif src2.exists():
            shutil.copy2(src2, target_m)
            print(f"Copied model {m} from root models")
        else:
            print(f"Warning: Model {m} not found in legacy sources")

    print(f"Face runtime copied successfully to {TARGET_FACE}")


if __name__ == "__main__":
    main()
