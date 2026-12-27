"""
One-command downloader for the local quantized open-source LLM (< 4B parameters).
Downloads Qwen2.5-1.5B-Instruct (Q4_K_M GGUF, ~1.12 GB, Apache 2.0) into ./models/.
No API key or login required.
"""

from huggingface_hub import hf_hub_download
import config


def main() -> None:
    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    if config.MODEL_PATH.exists() and config.MODEL_PATH.stat().st_size > 500_000_000:
        size_mb = config.MODEL_PATH.stat().st_size / (1024 * 1024)
        print(f"[OK] Model already downloaded: {config.MODEL_PATH} ({size_mb:.1f} MB)")
        return

    print(f"Downloading {config.MODEL_FILENAME} from {config.MODEL_REPO_ID} (~1.12 GB)...")
    local_path = hf_hub_download(
        repo_id=config.MODEL_REPO_ID,
        filename=config.MODEL_FILENAME,
        local_dir=str(config.MODELS_DIR),
    )
    size_mb = config.MODEL_PATH.stat().st_size / (1024 * 1024)
    print(f"[OK] Downloaded to {local_path} ({size_mb:.1f} MB)")
    print("You can now run completely offline: python app.py")


if __name__ == "__main__":
    main()
