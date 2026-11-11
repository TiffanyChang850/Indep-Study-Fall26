import glob
import numpy as np
import pandas as pd
import xarray as xr
from scipy.spatial import cKDTree

# Load the animal occurrence data and convert event dates into datetime format.
# Remove records that are missing a valid date or geographic coordinates.
df = pd.read_csv("Occurrence.tsv", sep="\t")
df["eventDate"] = pd.to_datetime(df["eventDate"], errors="coerce")
df = df.dropna(subset=["eventDate", "decimalLatitude", "decimalLongitude"])

# Extract the year and month from each sighting date for grouping.
df["year"] = df["eventDate"].dt.year
df["month"] = df["eventDate"].dt.month

# Count the number of sightings in each month.
# Define the second week (8th–14th) as the representative temperature sampling period.
monthly = df.groupby(["year", "month"]).size().reset_index(name="sightings")
monthly["start_date"] = pd.to_datetime(
    monthly["year"].astype(str) + "-" +
    monthly["month"].astype(str) + "-08"
)
monthly["end_date"] = monthly["start_date"] + pd.Timedelta(days=6)

# Save the selected sampling periods for reference.
monthly.to_csv("selected_temperature_weeks.csv", index=False)

print("Months with sightings:", len(monthly))
print("Total sightings:", len(df))
print(monthly.to_string(index=False))

# Find all NetCDF files containing ocean temperature data.
temperature_files = sorted(glob.glob("*.nc"))

if not temperature_files:
    raise FileNotFoundError("No NetCDF (.nc) files found in this folder.")

# Open the temperature files together as one dataset, organized by coordinates.
# Data is divided into chunks to make processing large files more manageable.
ds = xr.open_mfdataset(
    temperature_files,
    combine="by_coords",
    chunks={"ocean_time": 24}
)

# Extract the geographic coordinates and ocean mask from the temperature dataset.
# The mask identifies valid ocean grid points.
lat = ds["lat_rho"].values
lon = ds["lon_rho"].values
mask = ds["mask_rho"]

# If the mask changes over time, use its first time step.
if "ocean_time" in mask.dims:
    mask = mask.isel(ocean_time=0)

mask = mask.values

# Select the surface ocean temperature layer from the NetCDF data.
surface_temp = ds["temp"].isel(s_rho=-1)

# Earth's approximate radius in meters, used to calculate geographic distances.
earth_radius = 6371000

# Convert latitude and longitude coordinates into 3D Cartesian coordinates.
# This allows the KDTree to find the geographically nearest grid point.
def to_xyz(latitude, longitude):
    latitude = np.radians(latitude)
    longitude = np.radians(longitude)
    return np.column_stack((
        np.cos(latitude) * np.cos(longitude),
        np.cos(latitude) * np.sin(longitude),
        np.sin(latitude)
    ))

results = []

# Process each animal sighting individually to find its corresponding temperature.
for _, sighting in df.iterrows():

    # Set the temperature sampling period to the 8th through the 14th
    # of the sighting's month.
    start = pd.Timestamp(
        year=int(sighting["year"]),
        month=int(sighting["month"]),
        day=8
    )
    end = start + pd.Timedelta(days=7)

    # Select surface temperature measurements recorded during the sampling week.
    period = surface_temp.sel(ocean_time=slice(
        start, end - pd.Timedelta(seconds=1)
    ))

    # If no temperature measurements exist for this period, record missing values.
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

    # Calculate the average surface temperature at each grid point
    # across all available measurements during the sampling week.
    mean_temp = period.mean(dim="ocean_time", skipna=True).values

    # Identify grid points that are ocean locations with valid coordinates
    # and non-missing average temperature measurements.
    valid = (
        (mask == 1)
        & np.isfinite(lat)
        & np.isfinite(lon)
        & np.isfinite(mean_temp)
    )

    # If no valid ocean temperature grid points are available, record missing values.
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

    # Store the indices and coordinates of all valid ocean grid points.
    grid_indices = np.argwhere(valid)
    grid_lat = lat[valid]
    grid_lon = lon[valid]

    # Build a KDTree from the valid ocean coordinates to efficiently
    # identify the grid point closest to the animal sighting.
    tree = cKDTree(to_xyz(grid_lat, grid_lon))

    # Convert the animal sighting coordinates into Cartesian coordinates.
    sighting_xyz = to_xyz(
        np.array([sighting["decimalLatitude"]]),
        np.array([sighting["decimalLongitude"]])
    )

    # Find the nearest ocean grid point to the animal sighting.
    chord_distance, index = tree.query(sighting_xyz[0])
    eta, xi = grid_indices[index]

    # Convert the 3D chord distance into an approximate distance
    # along Earth's surface, measured in meters.
    distance_m = 2 * earth_radius * np.arcsin(
        min(1, chord_distance / 2)
    )

    # Store the matched temperature, nearest grid coordinates,
    # distance from the sighting, and number of available time measurements.
    results.append({
        "sample_start": start,
        "sample_end": end - pd.Timedelta(days=1),
        "temperature": mean_temp[eta, xi],
        "nearest_latitude": grid_lat[index],
        "nearest_longitude": grid_lon[index],
        "distance_m": distance_m,
        "temperature_times": period.sizes["ocean_time"]
    })

# Convert the temperature matching results into a DataFrame.
# Use the original sighting indices to align each temperature with its occurrence.
temperature_results = pd.DataFrame(results, index=df.index)

# Combine the original animal sighting records with their matched temperature data.
merged = pd.concat([df, temperature_results], axis=1)

# Export the combined dataset for further analysis and visualization.
merged.to_csv("merged_occurrences.csv", index=False)

# Display the number of successful and missing temperature matches.
print("\nTemperature matches:", merged["temperature"].notna().sum())
print("Missing temperatures:", merged["temperature"].isna().sum())
print("Saved merged_occurrences.csv")

# Close the NetCDF dataset to release system resources.
ds.close()
