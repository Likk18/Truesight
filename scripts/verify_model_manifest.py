from pathlib import Path


def verify_manifest():
    print("Verifying model manifest and production assets...")
    root = Path(__file__).resolve().parent.parent / "backend" / "app" / "legacy"

    face_models = [
        root / "face" / "models" / "deception_mlp.pth",
        root / "face" / "models" / "enet_b0_8_best_vgaf.pt",
        root / "face" / "models" / "expression_cnn.pth",
        root / "face" / "models" / "macro_transformer.pth",
        root / "face" / "models" / "micro_lstm.pth",
    ]

    voice_models = [
        root / "voice" / "app" / "models" / "deception_model.pkl",
        root / "voice" / "app" / "models" / "model_metadata.json",
    ]

    for p in face_models + voice_models:
        if not p.is_file():
            raise FileNotFoundError(f"Missing required model asset: {p}")
        print(f"Verified model asset: {p.relative_to(root)}")

    print("Model manifest verification successful!")


if __name__ == "__main__":
    verify_manifest()
