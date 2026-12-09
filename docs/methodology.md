# Methodology

The **OpenET geeSEBAL** model is based on the Surface Energy Balance Algorithm for Land (SEBAL; Bastiaanssen et al., 1998a, 1998b), adapted for automated cloud-based execution in Google Earth Engine (Laipelt et al., 2021) and extended in **OpenET geeSEBAL Global** for worldwide application.

## 1. Surface Energy Balance

SEBAL estimates instantaneous latent heat flux ($LE$) as the residual of the surface energy balance:

$$LE = R_n - H - G$$

where $R_n$ is instantaneous net radiation, $H$ is instantaneous sensible heat flux, and $G$ is instantaneous soil heat flux.

### Net Radiation ($R_n$)

$$R_n = (1 - \alpha) R_{s\downarrow} + R_{l\downarrow} - R_{l\uparrow} - (1 - \varepsilon_0) R_{l\downarrow}$$

where $\alpha$ is surface albedo (Tasumi et al., 2008; Ke et al., 2016), $R_{s\downarrow}$ is incoming short-wave radiation, $R_{l\downarrow}$ is incoming long-wave radiation, $R_{l\uparrow}$ is outgoing long-wave radiation, and $\varepsilon_0$ is broad-band surface emissivity:

$$R_{l\downarrow} = 0.85 \left(-\ln(\tau_{sw})\right)^{0.09} \sigma T_a^4$$

$$R_{l\uparrow} = \varepsilon_0 \sigma T_s^4$$

where $\tau_{sw}$ is broad-band atmospheric transmissivity (ASCE-EWRI, 2005) and $\sigma$ is the Stefan-Boltzmann constant.

### Land Surface Temperature Correction ($T_{s,\text{corr}}$)

Landsat Collection 2 $LST$ is adjusted to a common elevation datum ($T_{s,\text{dem}}$) using SRTM elevation with a lapse rate of $6.5\,^\circ\text{C}\,\text{km}^{-1}$, and terrain slope/aspect effects are corrected following Jaafar and Ahmad (2019) and Allen et al. (2006):

$$T_{s,\text{corr}} = T_{s,\text{dem}} + \frac{G_{sc} \, d_r \, \tau_{sw} (\cos\theta_{\text{slope}} - \cos\theta_{\text{flat}})}{\rho_a \, c_p \cdot 0.05}$$

### Soil Heat Flux ($G$)

Following Bastiaanssen (2000):

$$G = R_n (T_s - 273.15)(0.0038 + 0.0074 \alpha)(1 - 0.98 \, \text{NDVI}^4)$$

For water bodies ($\text{NDWI} > 0$), **geeSEBAL Global** sets $G = 0.2 \, R_n$.

### Sensible Heat Flux ($H$) & Iterative Calibration

$$H = \rho \, c_p \frac{dT}{r_{ah}}, \qquad dT = a + b \, T_s$$

where $a$ and $b$ are calibrated per scene from extreme endmembers:
- **Cold (wet) endmember**: $H_{\text{cold}} = 0$, $dT_{\text{cold}} = 0$, $LE_{\text{cold}} = R_n - G$.
- **Hot (dry) endmember**: $LE_{\text{hot}} = 0$, $H_{\text{hot}} = R_{n,\text{hot}} - G_{\text{hot}}$, $dT_{\text{hot}} = \frac{H_{\text{hot}} r_{ah,\text{hot}}}{\rho_{\text{hot}} c_p}$.

Atmospheric stability is corrected iteratively using Monin-Obukhov similarity theory ($L$, $\psi_m$, $\psi_h$) to update friction velocity $u_*$ and aerodynamic resistance $r_{ah}$.

### Daily Evapotranspiration ($ET_{24h}$)

From instantaneous $LE$, the evaporative fraction $\Lambda$ is computed and assumed constant during daytime:

$$\Lambda = \frac{LE}{R_n - G}, \qquad ET_{24h} = \frac{\Lambda \, R_{n24h}}{\lambda}$$

where $R_{n24h}$ is daily net radiation computed following FAO-56 (Allen et al., 1998) and $\lambda$ is the latent heat of vaporization of water.

---

## 2. Automated Endmember Selection (CIMEC)

Hot and cold endmembers are selected automatically using a simplified CIMEC approach (Allen et al., 2013) based on $\text{NDVI}$ and $T_s$ quantiles:

| Endmember | Selection Rule | Quantile |
| :--- | :--- | :--- |
| **Cold (wet)** | Highest $\text{NDVI}$ values from pre-candidates | 5% |
| **Cold (wet)** | Coldest $T_s$ values from remaining pixels | 20% |
| **Hot (dry)** | Lowest $\text{NDVI}$ values from pre-candidates | 10% |
| **Hot (dry)** | Hottest $T_s$ values from remaining pixels | 20% |

---

---

## 4. Model Inputs & Data Sources

| Input | Source | Spatial Resolution | Temporal Resolution | GEE Snippet |
| :--- | :--- | :--- | :--- | :--- |
| Surface reflectance & LST | Landsat 5 / 7 / 8 / 9 C2 L2 | 30 m | 16-day | `LANDSAT/LT05\|LE07\|LC08\|LC09/C02/T1_L2` |
| Air temp., humidity, pressure, wind, $R_{s\downarrow}$ | ERA5-Land Hourly | ~11 km | Hourly | `ECMWF/ERA5_LAND/HOURLY` |
| Daily $T_{\min}$, $T_{\max}$, $R_{s\downarrow}$, Precip. | ERA5-Land Daily | ~11 km | Daily | `ECMWF/ERA5_LAND/DAILY_AGGR` |
| Elevation | NASA SRTM | 30 m | Static | `USGS/SRTMGL1_003` |



---

## 5. Model Outputs & Metadata

OpenET geeSEBAL returns daily `et` alongside intermediate and auxiliary bands: `ndvi`, `emissivity`, `ndwi`, `lai`, `albedo`, `lst`, `et_reference`, and `et_fraction`. Original scene metadata is preserved (`system:index`, `system:time_start`, `SPACECRAFT_ID`, `SOLAR_ZENITH_ANGLE`).

---

## 6. Key References

- Allen, R.G. et al. (2013). *Automated Calibration of the METRIC-Landsat Evapotranspiration Process*. JAWRA, 49, 563–576.
- Bastiaanssen, W.G.M. et al. (1998a, 1998b). *A remote sensing surface energy balance algorithm for land (SEBAL)*. J. Hydrol., 212–213, 198–229.
- Jaafar, H.H., Ahmad, F.A. (2019). *Time series trends of Landsat-based ET using automated calibration in METRIC and SEBAL*. Remote Sens. Environ., 238, 111034.
- Laipelt, L. et al. (2021). *Long-term monitoring of evapotranspiration using the SEBAL algorithm and Google Earth Engine cloud computing*. ISPRS J. Photogramm. Remote Sens., 178, 81–96.
- Laipelt, L. et al. (2020). *Assessment of an Automated Calibration of the SEBAL Algorithm to Estimate Dry-Season Surface Energy Partitioning in a Forest–Savanna Transition in Brazil*.
 Melton, F. et al. (2022). *OpenET: Filling a Critical Data Gap in Water Management for the Western United States*. JAWRA, 58(6), 971–994. 
  USGS Publications
- Volk, J.M. et al. (2024). *Assessing the Accuracy of OpenET Satellite-Based Evapotranspiration Data to Support Water Resource and Land Management Applications*. Nature Water, 2, 193–205.
 
