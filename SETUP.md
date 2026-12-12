# What to install (all free)
| Tool | Version | Why | Check |
|---|---|---|---|
| Git | latest | code sharing | `git --version` |
| Python | 3.11 or 3.12 (avoid brand-new 3.13/3.14 until wheels exist) | analysis + API | `python --version` |
| Node.js | 20 LTS | web app | `node -v` |
| Docker Desktop | latest (Windows needs WSL2; give it 4 GB RAM) | database | `docker --version` |
| VS Code | latest | editor (extensions: Python, Jupyter) | |
| QGIS (optional) | 3.34 LTS | look at maps while debugging | |

Windows tips: use PowerShell; activate venv with `.venv\Scripts\activate`. If `pip install` of geopandas or h3 fails, tell the team the exact error; do not install random fixes.
Free accounts: GitHub, OpenChargeMap API key (openchargemap.org), optional MapTiler free key.
