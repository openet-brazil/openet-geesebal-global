# OpenET geeSEBAL Global

**OpenET geeSEBAL Global** is the global Google Earth Engine (GEE) Python implementation of the **geeSEBAL** (*Google Earth Engine Surface Energy Balance Algorithm for Land*) evapotranspiration model, maintained by **OpenET Brazil**.

## Key Highlights

- **Global Coverage**: Designed to estimate daily evapotranspiration anywhere in the world using global satellite and reanalysis datasets.
- **Automated Calibration**: Uses automated endmember selection (CIMEC) to calibrate the surface energy balance without requiring local ground measurements.
- **Built-in Reference ET**: Supports on-the-fly ASCE Standardized Reference ET estimation (`ETo` and `ETr`) when regional reference ET products are unavailable.
- **Improved Stability & Scalability**: Incorporates refinements for complex terrain, low wind-speed conditions, water bodies, and faster large-scale execution on Google Earth Engine.

## Global 30 m ET Showcase

Regional (32 km × 32 km) comparisons between Landsat Collection 2 RGB and daily 30 m ET estimated with **OpenET geeSEBAL Global** (ERA5-Land + `eto_calc_grass`):

- **Nile Valley, Egypt** (`LC08_175042_20240623`)
- **Agriculture, Denmark** (`LC09_196021_20240720`)
- **Center Pivots, Bahia, Brazil** (`LC08_220068_20240704`)
- **Central Valley, USA** (`LC09_044033_20250714`)

![Global 30 m ET Showcase](assets/global_et_gallery.png)

## Quick Start

```python
import ee
import openet.geesebal as model

ee.Initialize()

img = model.Image.from_landsat_c2_sr(
    ee.Image('LANDSAT/LT05/C02/T1_L2/LT05_223067_20040531'),
    c2_lst_correct=True,
    meteorology_source_inst='ECMWF/ERA5_LAND/HOURLY',
    meteorology_source_daily='ECMWF/ERA5_LAND/DAILY_AGGR',
    et_reference_source='eto_calc_grass',
)

et = img.et
```

## Team & Acknowledgments

**OpenET geeSEBAL Global** is developed and maintained by the **OpenET Brazil** team at the **Institute of Hydraulic Research (IPH)**, **Universidade Federal do Rio Grande do Sul (UFRGS)**, Porto Alegre, RS, Brazil.

This project is affiliated with **OpenET**, supported by the **Google Earth Engine** team, and funded by the **Agência Nacional de Águas e Saneamento Básico (ANA)** of Brazil.
