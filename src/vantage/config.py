import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

ROOT=Path(__file__).resolve().parents[2]
RAW=ROOT/"data"/"raw"; INTERIM=ROOT/"data"/"interim"; PROCESSED=ROOT/"data"/"processed"; SYNTH=ROOT/"data"/"synthetic"
H3_RES=8            # ~0.74 km2 cells (city level)
T_MAX_MIN=10        # max travel time for adequacy catchment (minutes)
W_MAX_MIN=15        # queue wait target (minutes)
PHI={"2W3W":0.25,"4W":0.10,"FLEET":0.60}   # public-charging propensity priors (to be calibrated)
PI_PEAK=0.10        # peak-hour share prior
CF_INF=0.6          # grid coincidence factor limit (sensitivity 0.5-0.8)
SEED=7


def db_url() -> str:
    """Return PostGIS connection URL from .env / environment variables."""
    if url := os.getenv("VANTAGE_DB_URL"):
        return url
    user, pwd = os.getenv("POSTGRES_USER", "vantage"), os.getenv("POSTGRES_PASSWORD", "")
    host, port, db = os.getenv("POSTGRES_HOST", "localhost"), os.getenv("POSTGRES_PORT", "5432"), os.getenv("POSTGRES_DB", "vantage")
    return f"postgresql://{user}:{pwd}@{host}:{port}/{db}"
