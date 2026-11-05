
import glob
import numpy as np
import pandas as pd
import xarray as xr
from scipy.spatial import cKDTree

df = pd.read_csv("Occurrence.tsv", sep="\t")
df["eventDate"] = pd.to_datetime(df["eventDate"], errors="coerce")
df = df.dropna(subset=["eventDate", "decimalLatitude", "decimalLongitude"])

df["year"] = df["eventDate"].dt.year
df["month"] = df["eventDate"].dt.month

monthly = df.groupby(["year", "month"]).size().reset_index(name="sightings")
monthly["start_date"] = pd.to_datetime(
    monthly["year"].astype(str) + "-" +
    monthly["month"].astype(str) + "-08"
)
monthly["end_date"] = monthly["start_date"] + pd.Timedelta(days=6)

monthly.to_csv("selected_temperature_weeks.csv", index=False)

print("Months with sightings:", len(monthly))
print("Total sightings:", len(df))
print(monthly.to_string(index=False))

temperature_files = sorted(glob.glob("*.nc"))

if not temperature_files:
    raise FileNotFoundError("No NetCDF (.nc) files found in this folder.")

ds = xr.open_mfdataset(
    temperature_files,
    combine="by_coords",
    chunks={"ocean_time": 24}
)

lat = ds["lat_rho"].values
lon = ds["lon_rho"].values
mask = ds["mask_rho"]

if "ocean_time" in mask.dims:
    mask = mask.isel(ocean_time=0)

mask = mask.values
surface_temp = ds["temp"].isel(s_rho=-1)

earth_radius = 6371000

def to_xyz(latitude, longitude):
    latitude = np.radians(latitude)
    longitude = np.radians(longitude)
    return np.column_stack((
        np.cos(latitude) * np.cos(longitude),
        np.cos(latitude) * np.sin(longitude),
        np.sin(latitude)
    ))

results = []

for _, sighting in df.iterrows():
    start = pd.Timestamp(
        year=int(sighting["year"]),
        month=int(sighting["month"]),
        day=8
    )
    end = start + pd.Timedelta(days=7)

    period = surface_temp.sel(ocean_time=slice(
        start, end - pd.Timedelta(seconds=1)
    ))

    if period.sizes.get("ocean_time", 0) == 0:
        results.append({
            "sample_start": start,
            "sample_end": end - pd.Timedelta(days=1),
            "temperature": np.nan,
            "nearest_latitude": np.nan,
            "nearest_longitude": np.nan,
            "distance_m": np.nan,
            "temperature_times": 0
        })
        continue

    mean_temp = period.mean(dim="ocean_time", skipna=True).values

    valid = (
        (mask == 1)
        & np.isfinite(lat)
        & np.isfinite(lon)
        & np.isfinite(mean_temp)
    )

    if not valid.any():
        results.append({
            "sample_start": start,
            "sample_end": end - pd.Timedelta(days=1),
            "temperature": np.nan,
            "nearest_latitude": np.nan,
            "nearest_longitude": np.nan,
            "distance_m": np.nan,
            "temperature_times": period.sizes["ocean_time"]
        })
        continue

    grid_indices = np.argwhere(valid)
    grid_lat = lat[valid]
    grid_lon = lon[valid]

    tree = cKDTree(to_xyz(grid_lat, grid_lon))
    sighting_xyz = to_xyz(
        np.array([sighting["decimalLatitude"]]),
        np.array([sighting["decimalLongitude"]])
    )

    chord_distance, index = tree.query(sighting_xyz[0])
    eta, xi = grid_indices[index]

    distance_m = 2 * earth_radius * np.arcsin(
        min(1, chord_distance / 2)
    )

    results.append({
        "sample_start": start,
        "sample_end": end - pd.Timedelta(days=1),
        "temperature": mean_temp[eta, xi],
        "nearest_latitude": grid_lat[index],
        "nearest_longitude": grid_lon[index],
        "distance_m": distance_m,
        "temperature_times": period.sizes["ocean_time"]
    })

temperature_results = pd.DataFrame(results, index=df.index)
merged = pd.concat([df, temperature_results], axis=1)

merged.to_csv("merged_occurrences.csv", index=False)

print("\nTemperature matches:", merged["temperature"].notna().sum())
print("Missing temperatures:", merged["temperature"].isna().sum())
print("Saved merged_occurrences.csv")

ds.close()
