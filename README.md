# Indep-Study-Fall26 #
Results for the project from Independent Study in Fall 2026
## Marine Animal Sightings and Ocean Temperature Analysis ##
### 1. Overview ###
This independent study explores the relationship between snubfin dolphin sightings and ocean temperature in the Kimberley region of Western Australia. The project combines animal occurrence records from the Ocean Biodiversity Information System (OBIS) with ocean temperature data from CSIRO to create an integrated dataset linking sightings to nearby environmental conditions. Using data processing, geographic matching, and interactive visualization, the study aims to make large-scale marine tracking data more accessible and support the exploration of potential patterns in animal distribution over time and space.


Data source: Ocean Biodiversity Information System (OBIS)


The goal is to create a manageable data-processing workflow that assigns an estimated ocean temperature to each sighting without downloading the entire temperature archive.
### 2. Process ###
Data Sources and Preparation


The occurrence data are stored in Occurrence.tsv and include observation dates, geographic coordinates, and species information. Ocean temperature data are provided in NetCDF files containing temperature measurements across time and a geographic grid, along with coordinates and an ocean mask to distinguish valid ocean cells from land.
The occurrence records are cleaned by processing dates, converting coordinates to numeric values, and removing records with missing or invalid essential fields.


Sampling Choices and Rationale


The initial approach was to download temperature data for the entire study period and match each occurrence to temperature measurements near its observation date. However, the temperature archive contains many files with frequent measurements over multiple years. Downloading and processing the complete archive was impractical given the project's storage, time, and computational constraints.


I therefore adopted a sampling strategy that uses one representative week per month. This reduces the amount of temperature data required while retaining samples across different months and years.


I selected the second week of each month, from the 8th through the 14th, as the representative sampling period. Using the same calendar dates each month provides a consistent and reproducible rule. Choosing a period near the middle of the month also avoids systematically sampling only the beginning or end of each month.
The average surface temperature at each valid ocean grid point during this week is used as an estimate of that month's temperature. Since this is an approximation rather than the true monthly average, I will evaluate its accuracy using selected complete months.


Matching Sightings to Temperature


Each occurrence is assigned to the representative sampling date whose midpoint is closest to its observation date. The midpoint is represented by the 11th of each month. Consequently, a sighting near a month boundary can be assigned to the neighboring month's sample. For example, a January 31 sighting may use February's representative sample if February 11 is temporally closer.


For each sighting, the code calculates the average surface temperature over the selected week and identifies the nearest valid ocean grid point using geographic coordinates. The output includes the assigned sample period, estimated temperature, nearest grid coordinates, and distance between the recorded sighting and the selected grid point. Missing temperatures are retained when the required time period or a valid ocean grid point is unavailable.


Sampling Strategy Evaluation


To determine whether the second week is a reasonable estimate of the monthly average, I will compare weekly average temperatures with actual monthly averages for selected complete months. A month qualifies for validation if temperature measurements are available for every hour from the first day through the last day, without missing timestamps.
I will calculate the Mean Absolute Error (MAE), Root Mean Squared Error (RMSE), and mean bias in degrees Celsius across valid ocean grid points. Consistently low MAE and RMSE, a mean bias close to zero, and small differences between weekly and monthly averages would provide evidence that the second week is a suitable sample. The results will be used to assess whether the strategy is sufficiently accurate for this project.


Tools


The project uses Python, pandas, NumPy, xarray, and SciPy. Pandas is used to clean occurrence records and process dates; xarray handles the NetCDF temperature files; NumPy supports numerical calculations; and SciPy's spatial KD-tree is used to find the nearest valid ocean grid point.
### 3. Limitations ### 
The sampling strategy reduces storage and computational requirements, but it introduces several limitations. The second week may not represent temperature conditions throughout the entire month, particularly when temperatures change rapidly or unusual ocean conditions occur. The validation metrics will help quantify this difference, although results from selected months may not represent every season or year.


Assigning sightings to the nearest representative date can also result in a sighting being matched to a sample from a neighboring calendar month. In addition, the nearest valid ocean grid point may be some distance from the recorded animal location, meaning its temperature may not perfectly represent conditions at the exact sighting location.


Missing temperature measurements or unavailable sampling periods may result in unmatched sightings. Finally, occurrence records represent reported observations rather than a complete count of the dolphin population. Differences in sightings may reflect observation effort, survey coverage, or other environmental factors. Findings will therefore be interpreted as exploratory associations rather than proof that temperature causes changes in dolphin abundance or distribution.
### 4. Product ###
The main product is a cleaned and merged dataset linking each occurrence record to an estimated local ocean temperature. The workflow produces:


selected_temperature_weeks.csv: Lists the representative sampling weeks needed for the occurrence records.


merged_occurrences.csv: Contains the cleaned occurrence records, assigned sampling periods, estimated temperatures, nearest ocean grid coordinates, and distances to those grid points.


temperature_sampling_validation.csv: Reports the number of ocean grid points compared and the MAE, RMSE, and mean bias for each month that qualifies for validation.


The final report will summarize the number of matched and unmatched sightings, the validation results, and the limitations identified during processing.
### 5. Future Advances ###
Future work could compare the second-week strategy with other sampling periods or full monthly averages across more months to determine whether another approach performs better. Additional environmental variables, such as salinity or ocean currents, could also be incorporated to explore whether multiple ocean conditions are associated with recorded sightings.


Spatial and seasonal visualizations could help identify patterns in the data. If sufficient information about survey effort and environmental conditions becomes available, statistical or machine learning models could be developed to investigate temporal patterns in recorded sightings while accounting for limitations in the available observations.

### 6. Citation/Copyright ###
Copyright and Licensing


This project uses marine animal occurrence data from the Ocean Biodiversity Information System (OBIS) and ocean temperature data from the CSIRO Data Access Portal.


OBIS occurrence data: OBIS promotes open access and follows the FAIR principles (Findable, Accessible, Interoperable, and Reusable). Data providers retain ownership of their datasets, and users are expected to cite both the original data providers and OBIS. Although many OBIS datasets use Creative Commons Attribution (CC BY 4.0), individual datasets may have different licensing conditions. I will verify the license attached to the specific dolphin occurrence dataset and follow its attribution and reuse requirements.


CSIRO temperature data: The temperature data are subject to the CSIRO Data Licence provided with the collection. This licence grants a royalty-free, non-exclusive, non-transferable right to use the data for non-commercial purposes. However, it restricts redistribution of the original data and limits the distribution of products containing the data. Certain free, non-editable digital outputs, such as PDFs, are permitted under the licence conditions. I will credit CSIRO, respect these restrictions, and verify whether any proposed sharing of processed data is permitted.


Responsible Data Use


The occurrence records contain observation dates and geographic coordinates. I will use these records to explore relationships between recorded dolphin sightings and local ocean conditions. The analysis will not treat reported sightings as a complete count of the dolphin population or make unsupported claims about abundance, behavior, or causal effects.


The original datasets will be kept separate from processed outputs. Data cleaning, sampling decisions, and temperature-matching procedures will be documented to support transparency and reproducibility. Missing values will not be interpreted as confirmed zero temperatures or zero sightings.


Data Integrity and Transparency


The project will document how the datasets are processed, how representative temperature weeks are selected, and how sightings are matched to nearby ocean grid points. The second-week sampling strategy will be evaluated against complete monthly temperature averages using MAE, RMSE, and mean bias.
The final report will present the validation results and acknowledge uncertainty in the temperature estimates. This helps prevent the approximate weekly averages from being misrepresented as exact monthly averages.


Attribution and Sharing


The final report will cite both original data sources and acknowledge the relevant providers. It will also clarify that the methods, results, and conclusions are my own and do not imply endorsement by OBIS or CSIRO.


Before sharing code or processed datasets publicly, I will review the applicable licenses to ensure that the sharing method is permitted. In particular, I will not assume that the CSIRO temperature values can be redistributed simply because they have been merged with occurrence records. Any shared outputs will include appropriate source attribution and a description of the processing methods.

