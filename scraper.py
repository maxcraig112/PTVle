import pandas as pd
import requests
from bs4 import BeautifulSoup
from io import StringIO

# Wikipedia URL
url = "https://en.wikipedia.org/wiki/List_of_Metro_Trains_Melbourne_railway_stations"

# Fetch the page and parse with BeautifulSoup
response = requests.get(url)
soup = BeautifulSoup(response.text, "lxml")

# Find the first wikitable (the main station table)
table = soup.find("table", {"class": "wikitable"})


# Use StringIO to avoid the warning
df = pd.read_html(StringIO(str(table)), header=0)[0]

# Clean up column names: flatten multi-index, remove bracketed suffixes and extra whitespace
import re
def clean_col(col):
    if isinstance(col, tuple):
        col = col[0]
    col = re.sub(r"\[.*?\]", "", col)  # Remove anything in brackets
    col = col.replace("\xa0", " ")  # Replace non-breaking spaces
    return col.strip()
df.columns = [clean_col(col) for col in df.columns]


# Map unique part of image src to transport type
transport_map = {
    "Victoria_bus_logo": "Bus",
    "Melbourne_tram_logo": "Tram",
    "Melbourne_skybus_logo": "SkyBus",
    "Victoria_coach_logo": "Coach",
    "Melbourne_ferry_logo": "Ferry",
}

# Extract transport connection types
rows = table.find_all("tr")
transport_types = []
for row in rows[1:]:  # skip header
    cells = row.find_all("td")
    types = []
    if len(cells) > 2:
        # Use all contents of the cell for robust src extraction
        import re
        cell_content = ''.join(str(x) for x in cells[1].contents)
        srcs = re.findall(r'src=["\']([^"\']+\.svg\.png)["\']', cell_content)
        for src in srcs:
            if src.startswith("//upload.wikimedia.org") and src.endswith(".svg.png"):
                for key, value in transport_map.items():
                    if key in src:
                        types.append(value)
    transport_types.append(types)



# Ensure the list matches the DataFrame length
df["Transport connections"] = [[]] + transport_types[1:]


# Remove citations from any string value in the DataFrame
df = df.applymap(lambda x: re.sub(r"\[\d+\]", "", str(x)).strip() if isinstance(x, str) else x)

# Only keep 'Distance from Southern Cross.1' and rename it
if "Distance from Southern Cross.1" in df.columns:
    df = df.rename(columns={"Distance from Southern Cross.1": "Distance from Southern Cross"})
    if "Distance from Southern Cross" in df.columns and "Distance from Southern Cross" != "Distance from Southern Cross.1":
        df = df.drop(columns=["Distance from Southern Cross"], errors='ignore')

# Save to JSON
df.to_json("melbourne_metro_stations.json", orient="records", force_ascii=False, indent=2)

# Print a sample for verification
print(df[["Station", "Transport connections"]].head(10))
print("Saved table with transport connection types to melbourne_metro_stations.json")