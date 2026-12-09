# OpenET geeSEBAL Global

**OpenET geeSEBAL Global** is the global Google Earth Engine (GEE) Python implementation of the **geeSEBAL** (*Google Earth Engine Surface Energy Balance Algorithm for Land*) evapotranspiration model, maintained by **OpenET Brazil**.

## Key Highlights

- **Global Coverage**: Designed to estimate daily evapotranspiration anywhere in the world using global satellite and reanalysis datasets.
- **Automated Calibration**: Uses automated endmember selection (CIMEC) to calibrate the surface energy balance without requiring local ground measurements.
- **Built-in Reference ET**: Supports on-the-fly ASCE Standardized Reference ET estimation (`grass` and `alfafa`) when regional reference ET products are unavailable.


## Quick Start

```python
import ee
import openet.geesebal as model

ee.Initialize()

img = model.Image.from_landsat_c2_sr(
    ee.Image('LANDSAT/LC08/C02/T1_L2/LC08_220069_20220816'),
    c2_lst_correct=True,
    meteorology_source_inst='ECMWF/ERA5_LAND/HOURLY',
    meteorology_source_daily='ECMWF/ERA5_LAND/DAILY_AGGR',
    et_reference_source='eto_calc_grass',
)

et = img.et
```
