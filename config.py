"""
Central configuration for the Village Dairy Milk Collection & Payment Calculator.

There are NO secrets here (no passwords, no API keys), so no .env file is needed.
Change the rates below to match your own dairy centre.
"""
from pathlib import Path

# ---------------------------------------------------------------- paths
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
FARMERS_FILE = DATA_DIR / "farmers.csv"
COLLECTION_FILE = DATA_DIR / "milk_collection.csv"

# ---------------------------------------------------------------- centre
CENTRE_NAME = "Village Dairy Collection Centre"

# ---------------------------------------------------------------- pricing
# Rate per litre = (fat % x fat_rate) + (SNF % x snf_rate)
#   fat_rate / snf_rate : rupees paid for every 1 % point of fat / SNF
#   min_fat / min_snf   : below these values the milk is "LOW" quality
MILK_RULES = {
    "COW":     {"fat_rate": 5.5, "snf_rate": 1.5, "min_fat": 3.0, "min_snf": 8.0},
    "BUFFALO": {"fat_rate": 5.8, "snf_rate": 1.5, "min_fat": 5.0, "min_snf": 8.5},
}

# Low quality milk is paid this fraction less (0.05 = 5 % penalty on the rate)
LOW_QUALITY_PENALTY = 0.05

# ---------------------------------------------------------------- validation limits
SHIFTS = ["MORNING", "EVENING"]
MAX_LITRES_PER_ENTRY = 200.0
FAT_RANGE = (0.5, 12.0)
SNF_RANGE = (5.0, 12.0)
