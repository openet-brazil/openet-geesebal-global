# API & Parameters

## `model.Image.from_landsat_c2_sr(...)`

Main entry point to compute daily evapotranspiration and surface energy balance components for a single Landsat Collection 2 Level-2 image.

### Key Parameters

| Parameter | Type / Default | Description |
| :--- | :--- | :--- |
| `image` | `ee.Image` | Input Landsat 5, 7, 8, or 9 Collection 2 SR (`T1_L2`) image. |
| `c2_lst_correct` | `bool` (`False`) | Apply Landsat C2 LST correction using `openet-core`. |
| `meteorology_source_inst` | `str` (`'ECMWF/ERA5_LAND/HOURLY'`) | Hourly meteorology `ImageCollection` (e.g., ERA5-Land or NLDAS). |
| `meteorology_source_daily` | `str` (`'ECMWF/ERA5_LAND/DAILY_AGGR'`) | Daily meteorology `ImageCollection` (e.g., ERA5-Land Daily or GRIDMET). |
| `et_reference_source` | `str` / `ee.ImageCollection` | Reference ET asset, or `'eto_calc_grass'` / `'etr_calc_alfafa'` for on-the-fly ASCE calculation from ERA5-Land. |
| `et_reference_band` | `str` | Band name when using an external `et_reference_source` asset. |
| `et_reference_factor` | `float` (`1.0`) | Optional scaling factor applied to reference ET. |
| `flag_g` | `str` (`'default'`) | Soil heat flux formulation (`'default'` or `'g_brazil'`). |
| `ndvi_cold` / `lst_cold` | `int` (`5` / `20`) | Percentiles for cold endmember selection (CIMEC). |
| `ndvi_hot` / `lst_hot` | `int` (`10` / `20`) | Percentiles for hot endmember selection (CIMEC). |

### Main Output Properties

- `.et`: Daily evapotranspiration ($ET_{24h}$, $\text{mm day}^{-1}$)
- `.et_reference`: Daily reference evapotranspiration ($\text{mm day}^{-1}$)
- `.et_fraction`: Evaporative / reference ET fraction ($ET / ET_{\text{ref}}$)
- `.ndvi`, `.ndwi`, `.lai`, `.albedo`, `.emissivity`, `.lst`

---

## `model.Collection(...)`

Maps `openet.geesebal.Image` over a Landsat Collection 2 image collection and supports temporal interpolation (`collection.interpolate()`).

```python
import openet.geesebal as model

col = model.Collection(
    collections=['LANDSAT/LC08/C02/T1_L2', 'LANDSAT/LC09/C02/T1_L2'],
    start_date='2024-01-01',
    end_date='2024-03-01',
    geometry=roi,
    cloud_cover_max=70,
    model_args={
        'c2_lst_correct': True,
        'meteorology_source_inst': 'ECMWF/ERA5_LAND/HOURLY',
        'meteorology_source_daily': 'ECMWF/ERA5_LAND/DAILY_AGGR',
        'et_reference_source': 'eto_calc_grass',
    },
)
```
