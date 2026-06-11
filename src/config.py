import json
import os
import sys

# config.py (Scores and thresholds section)

# 1. Weights: Balancing the value of physical and mental tasks
SCORE_WEIGHTS = {
    "Work": 10.0,        # 8 hours of work = 80 points
    "Study": 10.0,       # Focused studying (10 points per hour)
    "Learning": 8.0,     # Passive learning/watching tutorials (8 points per hour)
    "Project": 12.0,     # Personal project (highest value due to requiring self-motivation)
    "Exercise": 0.4,     # 60 minutes of exercise = 24 points
    "Reading": 0.5       # 20 pages of reading = 10 points
}

# 2. Activity limits: Based on 13 to 14 hours of productive daily time
ACTIVITY_LIMITS = {
    "Work": 14.0,        # Maximum 14 hours (absolute exhaustion limit)
    "Study": 10.0,       # Maximum 10 hours of studying
    "Learning": 10.0,    # Maximum 10 hours of learning
    "Project": 12.0,     # Maximum 12 hours working on a personal project
    "Exercise": 120.0,   # Maximum 120 minutes (2 hours) of exercise per day
    "Reading": 150.0     # Maximum 150 pages (about 3 to 4 hours of continuous reading)
}

# 3. Thresholds: Stricter robot criteria to escape being roasted
SCORE_THRESHOLDS = {
    "LOW_MAX": 40.0,      # Under 50 points: Absolute slacker (less than 5 hours of productive work per day)
    "MEDIUM_MAX": 99.0,   # Between 50 and 99: Average worker / routine (needs a nudge)
    # Above 99 points (e.g., 100 and up): Highly productive day and entering the HIGH tier
}

# 3. Pathing and reading messages
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_PATH = os.path.join(BASE_DIR, "roasts.json")

# 4. Error prevention system when reading the file
try:
    with open(JSON_PATH, "r", encoding="utf-8") as file:
        ROASTS = json.load(file)
except FileNotFoundError:
    print("Critical error: File roasts.json not found! Please make sure this file is located right next to config.py.")
    sys.exit(1) # Stop the program until the issue is resolved
except json.JSONDecodeError:
    print("Critical error: The roasts.json file has a structural problem (e.g. a missing comma). Please check the file.")
    sys.exit(1)
    
    
    

# Read admin IDs from an environment variable as a comma-separated string
# e.g., "123456789,987654321"
ADMIN_IDS_STR = os.environ.get("ADMIN_IDS", "") 
ADMINS = [int(id.strip()) for id in ADMIN_IDS_STR.split(",") if id.strip()]