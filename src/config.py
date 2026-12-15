"""Central configuration, constants, and canonical cricket domain mappings."""

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_RAW_DIR = ROOT_DIR / "data" / "raw"
DATA_PROCESSED_DIR = ROOT_DIR / "data" / "processed"
DATA_POWERBI_DIR = ROOT_DIR / "data" / "powerbi"
MODELS_DIR = ROOT_DIR / "models"
VISUALIZATIONS_DIR = ROOT_DIR / "visualizations"
REPORTS_DIR = ROOT_DIR / "reports"
SQL_DIR = ROOT_DIR / "sql"
DASHBOARDS_DIR = ROOT_DIR / "dashboards" / "powerbi"

RAW_ZIP_PATH = DATA_RAW_DIR / "ipl_csv2.zip"
RAW_PEOPLE_PATH = DATA_RAW_DIR / "cricsheet_people.csv"

# Cricket dismissal classifications under ICC / IPL official scoring rules
BOWLER_WICKET_TYPES: frozenset[str] = frozenset(
    {
        "caught",
        "bowled",
        "lbw",
        "caught and bowled",
        "stumped",
        "hit wicket",
    }
)

# Dismissals that count against a batter's batting average (excludes retired hurt)
BATTER_DISMISSAL_TYPES: frozenset[str] = frozenset(
    {
        "caught",
        "bowled",
        "lbw",
        "caught and bowled",
        "stumped",
        "hit wicket",
        "run out",
        "obstructing the field",
        "retired out",
    }
)

NON_DISMISSAL_WICKET_TYPES: frozenset[str] = frozenset({"retired hurt"})

# Season label -> integer IPL edition year
SEASON_YEAR_MAP: dict[str, int] = {
    "2007/08": 2008,
    "2009": 2009,
    "2009/10": 2010,
    "2011": 2011,
    "2012": 2012,
    "2013": 2013,
    "2014": 2014,
    "2015": 2015,
    "2016": 2016,
    "2017": 2017,
    "2018": 2018,
    "2019": 2019,
    "2020/21": 2020,
    "2021": 2021,
    "2022": 2022,
    "2023": 2023,
    "2024": 2024,
    "2025": 2025,
    "2026": 2026,
}

# Canonical franchise renames (preserves distinct Hyderabad franchises DC vs SRH)
TEAM_NAME_MAP: dict[str, str] = {
    "Chennai Super Kings": "Chennai Super Kings",
    "Deccan Chargers": "Deccan Chargers",
    "Delhi Capitals": "Delhi Capitals",
    "Delhi Daredevils": "Delhi Capitals",
    "Gujarat Lions": "Gujarat Lions",
    "Gujarat Titans": "Gujarat Titans",
    "Kings XI Punjab": "Punjab Kings",
    "Kochi Tuskers Kerala": "Kochi Tuskers Kerala",
    "Kolkata Knight Riders": "Kolkata Knight Riders",
    "Lucknow Super Giants": "Lucknow Super Giants",
    "Mumbai Indians": "Mumbai Indians",
    "Pune Warriors": "Pune Warriors",
    "Punjab Kings": "Punjab Kings",
    "Rajasthan Royals": "Rajasthan Royals",
    "Rising Pune Supergiant": "Rising Pune Supergiant",
    "Rising Pune Supergiants": "Rising Pune Supergiant",
    "Royal Challengers Bangalore": "Royal Challengers Bengaluru",
    "Royal Challengers Bengaluru": "Royal Challengers Bengaluru",
    "Sunrisers Hyderabad": "Sunrisers Hyderabad",
}

TEAM_SHORT_CODES: dict[str, str] = {
    "Chennai Super Kings": "CSK",
    "Deccan Chargers": "DCH",
    "Delhi Capitals": "DC",
    "Gujarat Lions": "GL",
    "Gujarat Titans": "GT",
    "Kochi Tuskers Kerala": "KTK",
    "Kolkata Knight Riders": "KKR",
    "Lucknow Super Giants": "LSG",
    "Mumbai Indians": "MI",
    "Pune Warriors": "PW",
    "Punjab Kings": "PBKS",
    "Rajasthan Royals": "RR",
    "Rising Pune Supergiant": "RPS",
    "Royal Challengers Bengaluru": "RCB",
    "Sunrisers Hyderabad": "SRH",
}

# Canonical stadium names consolidating historical punctuation/city/rename variants
VENUE_NAME_MAP: dict[str, str] = {
    "Arun Jaitley Stadium": "Arun Jaitley Stadium, Delhi",
    "Arun Jaitley Stadium, Delhi": "Arun Jaitley Stadium, Delhi",
    "Feroz Shah Kotla": "Arun Jaitley Stadium, Delhi",
    "Barabati Stadium": "Barabati Stadium, Cuttack",
    "Barsapara Cricket Stadium, Guwahati": "Barsapara Cricket Stadium, Guwahati",
    "Bharat Ratna Shri Atal Bihari Vajpayee Ekana Cricket Stadium, Lucknow": "Ekana Cricket Stadium, Lucknow",
    "Brabourne Stadium": "Brabourne Stadium, Mumbai",
    "Brabourne Stadium, Mumbai": "Brabourne Stadium, Mumbai",
    "Buffalo Park": "Buffalo Park, East London",
    "De Beers Diamond Oval": "De Beers Diamond Oval, Kimberley",
    "Dr DY Patil Sports Academy": "Dr DY Patil Sports Academy, Mumbai",
    "Dr DY Patil Sports Academy, Mumbai": "Dr DY Patil Sports Academy, Mumbai",
    "Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium": "ACA-VDCA Cricket Stadium, Visakhapatnam",
    "Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium, Visakhapatnam": "ACA-VDCA Cricket Stadium, Visakhapatnam",
    "Dubai International Cricket Stadium": "Dubai International Cricket Stadium",
    "Eden Gardens": "Eden Gardens, Kolkata",
    "Eden Gardens, Kolkata": "Eden Gardens, Kolkata",
    "Green Park": "Green Park, Kanpur",
    "Himachal Pradesh Cricket Association Stadium": "HPCA Stadium, Dharamsala",
    "Himachal Pradesh Cricket Association Stadium, Dharamsala": "HPCA Stadium, Dharamsala",
    "Holkar Cricket Stadium": "Holkar Cricket Stadium, Indore",
    "JSCA International Stadium Complex": "JSCA International Stadium Complex, Ranchi",
    "Kingsmead": "Kingsmead, Durban",
    "M Chinnaswamy Stadium": "M Chinnaswamy Stadium, Bengaluru",
    "M Chinnaswamy Stadium, Bengaluru": "M Chinnaswamy Stadium, Bengaluru",
    "M.Chinnaswamy Stadium": "M Chinnaswamy Stadium, Bengaluru",
    "MA Chidambaram Stadium": "MA Chidambaram Stadium, Chennai",
    "MA Chidambaram Stadium, Chepauk": "MA Chidambaram Stadium, Chennai",
    "MA Chidambaram Stadium, Chepauk, Chennai": "MA Chidambaram Stadium, Chennai",
    "Maharaja Yadavindra Singh International Cricket Stadium, Mullanpur": "Mullanpur International Cricket Stadium, New Chandigarh",
    "Maharaja Yadavindra Singh International Cricket Stadium, New Chandigarh": "Mullanpur International Cricket Stadium, New Chandigarh",
    "Maharashtra Cricket Association Stadium": "MCA Stadium, Pune",
    "Maharashtra Cricket Association Stadium, Pune": "MCA Stadium, Pune",
    "Subrata Roy Sahara Stadium": "MCA Stadium, Pune",
    "Narendra Modi Stadium, Ahmedabad": "Narendra Modi Stadium, Ahmedabad",
    "Sardar Patel Stadium, Motera": "Narendra Modi Stadium, Ahmedabad",
    "Nehru Stadium": "Nehru Stadium, Kochi",
    "New Wanderers Stadium": "New Wanderers Stadium, Johannesburg",
    "Newlands": "Newlands, Cape Town",
    "OUTsurance Oval": "OUTsurance Oval, Bloemfontein",
    "Punjab Cricket Association IS Bindra Stadium": "PCA IS Bindra Stadium, Mohali",
    "Punjab Cricket Association IS Bindra Stadium, Mohali": "PCA IS Bindra Stadium, Mohali",
    "Punjab Cricket Association IS Bindra Stadium, Mohali, Chandigarh": "PCA IS Bindra Stadium, Mohali",
    "Punjab Cricket Association Stadium, Mohali": "PCA IS Bindra Stadium, Mohali",
    "Rajiv Gandhi International Stadium": "Rajiv Gandhi International Stadium, Hyderabad",
    "Rajiv Gandhi International Stadium, Uppal": "Rajiv Gandhi International Stadium, Hyderabad",
    "Rajiv Gandhi International Stadium, Uppal, Hyderabad": "Rajiv Gandhi International Stadium, Hyderabad",
    "Saurashtra Cricket Association Stadium": "Saurashtra Cricket Association Stadium, Rajkot",
    "Sawai Mansingh Stadium": "Sawai Mansingh Stadium, Jaipur",
    "Sawai Mansingh Stadium, Jaipur": "Sawai Mansingh Stadium, Jaipur",
    "Shaheed Veer Narayan Singh International Stadium": "Shaheed Veer Narayan Singh Stadium, Raipur",
    "Sharjah Cricket Stadium": "Sharjah Cricket Stadium",
    "Sheikh Zayed Stadium": "Zayed Cricket Stadium, Abu Dhabi",
    "Zayed Cricket Stadium, Abu Dhabi": "Zayed Cricket Stadium, Abu Dhabi",
    "St George's Park": "St George's Park, Gqeberha",
    "SuperSport Park": "SuperSport Park, Centurion",
    "Vidarbha Cricket Association Stadium, Jamtha": "VCA Stadium, Nagpur",
    "Wankhede Stadium": "Wankhede Stadium, Mumbai",
    "Wankhede Stadium, Mumbai": "Wankhede Stadium, Mumbai",
}

# Cohesive Cricket Analytics Palette (Emerald Pitch, Indigo, Gold, Crimson, Slate)
PALETTE = {
    "primary": "#0E5A3E",
    "secondary": "#1B365D",
    "accent": "#D9A441",
    "highlight": "#B83A3A",
    "slate": "#486581",
    "teal": "#1F7A8C",
    "muted": "#829AB1",
    "bg": "#F8FAFC",
    "grid": "#E2E8F0",
}

CLUSTER_PALETTE = ["#0E5A3E", "#1B365D", "#D9A441", "#B83A3A", "#1F7A8C", "#6B4E71"]
