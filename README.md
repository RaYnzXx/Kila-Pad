# Kila-Pad

## Menjalankan (Python 3.9+)
    python -m venv .venv
    .venv\Scripts\activate          # Windows
    source .venv/bin/activate       # Linux/macOS
    pip install -r requirements.txt
    python main.py

Kompiler/interpreter (node, gcc, dll.) harus ada di PATH.

## Build dan rilis (GitHub Actions)
- Push ke `main` atau pull request: build Windows, Linux, macOS. Hasil ada di tab Actions > Artifacts.
- Rilis: `git tag v0.1.0 && git push origin v0.1.0`
- Biner belum ditandatangani, jadi Windows SmartScreen atau macOS Gatekeeper bisa memperingatkan.
