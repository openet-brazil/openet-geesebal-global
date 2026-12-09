import math
import ee


def asce_et_ref_daily(daily_img, elev=None, ref_type="grass"):
    """Compute daily ASCE/FAO-56 Standardized Reference ET [mm/day] from ERA5-Land DAILY_AGGR."""
    if elev is None:
        elev = ee.Image("USGS/SRTMGL1_003").select(0)

    tmin = daily_img.select("temperature_2m_min").subtract(273.15)
    tmax = daily_img.select("temperature_2m_max").subtract(273.15)
    tmean = tmin.add(tmax).multiply(0.5)
    tdew = daily_img.select("dewpoint_temperature_2m").subtract(273.15)

    ea = tdew.expression("0.6108 * exp((17.27 * td) / (td + 237.3))", {"td": tdew})
    es_min = tmin.expression("0.6108 * exp((17.27 * t) / (t + 237.3))", {"t": tmin})
    es_max = tmax.expression("0.6108 * exp((17.27 * t) / (t + 237.3))", {"t": tmax})
    es = es_min.add(es_max).multiply(0.5)

    delta = tmean.expression(
        "4098.0 * (0.6108 * exp((17.27 * t) / (t + 237.3))) / ((t + 237.3) ** 2)",
        {"t": tmean},
    )
    pres = elev.expression("101.3 * (((293.0 - 0.0065 * z) / 293.0) ** 5.26)", {"z": elev})
    gamma = pres.multiply(0.000665)

    u10 = daily_img.select("u_component_of_wind_10m")
    v10 = daily_img.select("v_component_of_wind_10m")
    u2 = u10.hypot(v10).multiply(4.87 / math.log(67.8 * 10.0 - 5.42))

    rs = daily_img.select("surface_solar_radiation_downwards_sum").divide(1e6)
    doy = ee.Date(daily_img.get("system:time_start")).getRelative("day", "year").add(1)
    lat_rad = ee.Image.pixelLonLat().select("latitude").multiply(math.pi / 180.0)
    dr = ee.Number(1.0).add(ee.Number(0.033).multiply(doy.multiply(2.0 * math.pi / 365.0).cos()))
    decl = ee.Number(0.409).multiply(doy.multiply(2.0 * math.pi / 365.0).subtract(1.39).sin())
    ws = lat_rad.tan().multiply(decl.tan()).multiply(-1.0).clamp(-1.0, 1.0).acos()
    ra = (
        ws.multiply(lat_rad.sin()).multiply(decl.sin())
        .add(lat_rad.cos().multiply(decl.cos()).multiply(ws.sin()))
        .multiply(ee.Number(24.0 * 60.0 / math.pi * 0.0820).multiply(dr))
    )
    rso = elev.multiply(2e-5).add(0.75).multiply(ra).max(0.1)
    rns = rs.multiply(0.77)
    rnl = (
        tmax.add(273.15).pow(4).add(tmin.add(273.15).pow(4)).multiply(0.5 * 4.903e-9)
        .multiply(ea.max(0.01).sqrt().multiply(-0.14).add(0.34))
        .multiply(rs.divide(rso).clamp(0.3, 1.0).multiply(1.35).subtract(0.35))
    )
    rn = rns.subtract(rnl)

    cn, cd = (900.0, 0.34) if ref_type == "grass" else (1600.0, 0.38)
    num = (
        delta.multiply(rn).multiply(0.408)
        .add(gamma.multiply(cn).divide(tmean.add(273.0)).multiply(u2).multiply(es.subtract(ea).max(0)))
    )
    den = delta.add(gamma.multiply(u2.multiply(cd).add(1.0)))
    return num.divide(den).max(0).rename("et_reference")


def nldas_gridmet(time_start, meteorology_source_inst, meteorology_source_daily):
    """
    Load NLDAS-2 and GRIDMET meteorology for the target image time

    Parameters
    ----------
    time_start : ee.Number, int, str
        Image property: time start of the image.
    meteorology_source_inst : ee.ImageCollection, str
        Instantaneous meteorological data.
    meteorology_source_daily :  ee.ImageCollection, str
        Daily meteorological data.

    Returns
    -------
    ee.Image

    Notes
    -----
    Accepted collections:
    Inst : NASA/NLDAS/FORA0125_H002
    Daily : IDAHO_EPSCOR/GRIDMET
    """
    # Get date information
    time_start = ee.Number(time_start)

    # Filtering Daily data
    meteorology_daily = (
        ee.ImageCollection(meteorology_source_daily)
        .filterDate(ee.Date(time_start).advance(-1, 'day'), ee.Date(time_start))
        .first()
    )

    # Instantaneous data
    meteorology_inst_collection = ee.ImageCollection(meteorology_source_inst)

    # Linear interpolation
    previous_time = time_start.subtract(2 * 60 * 60 * 1000)
    next_time = time_start.add(2 * 60 * 60 * 1000)

    previous_image = (
        meteorology_inst_collection.filterDate(previous_time, time_start)
        .limit(1, 'system:time_start', False).first()
    )

    next_image = (
        meteorology_inst_collection.filterDate(time_start, next_time)
        .limit(1, 'system:time_start', True).first()
    )

    image_prev_time = ee.Number(previous_image.get('system:time_start'))
    image_next_time = ee.Number(next_image.get('system:time_start'))
    delta_time = time_start.subtract(image_prev_time).divide(image_next_time.subtract(image_prev_time))

    # Incoming shortwave down [W m-2]
    rs_24h = meteorology_daily.select(['srad'], ['rs_24h'])

    # Minimum air temperature [K]
    tmin = meteorology_daily.select(['tmmn'], ['tmin'])

    # Maximum air temperature [K]
    tmax = meteorology_daily.select(['tmmx'], ['tmax'])

    # Instantaneous short wave radiation [W m-2]
    rs_inst = (
        next_image.select('shortwave_radiation')
        .subtract(previous_image.select('shortwave_radiation'))
        .multiply(delta_time)
        .add(previous_image.select('shortwave_radiation'))
        .rename('rs_inst')
    )

    # Specific humidity [Kg Kg-1]
    q_med = (
        next_image.select('specific_humidity')
        .subtract(previous_image.select('specific_humidity'))
        .multiply(delta_time)
        .add(previous_image.select('specific_humidity'))
    )

    # Air temperature [C]
    tair = (
        next_image.select('temperature')
        .subtract(previous_image.select('temperature'))
        .multiply(delta_time)
        .add(previous_image.select('temperature'))
        .rename('tair')
    )

    # Wind speed u [m s-1]
    wind_u = (
        next_image.select('wind_u')
        .subtract(previous_image.select('wind_u'))
        .multiply(delta_time)
        .add(previous_image.select('wind_u'))
    )

    # Wind speed u [m s-1]
    wind_v = (
        next_image.select('wind_v')
        .subtract(previous_image.select('wind_v'))
        .multiply(delta_time)
        .add(previous_image.select('wind_v'))
    )

    wind_med = wind_u.expression(
        'sqrt(ux_u ** 2 + ux_v ** 2)', {'ux_u': wind_u, 'ux_v': wind_v}
    )

    # Wind speed [m s-1] (FAO56 Eqn 47)
    wind_med = wind_med.expression(
        'ux * (4.87) / log(67.8 * z - 5.42)', {'ux': wind_med, 'z': 10.0}
    ).rename('ux')

    # Pressure [kPa]
    p_med = (
        next_image.select('pressure')
        .subtract(previous_image.select('pressure'))
        .multiply(delta_time)
        .add(previous_image.select('pressure'))
        .divide(ee.Number(1000))
    )

    # Actual vapor pressure [kPa] (Shuttleworth Eqn 2.10)
    ea = p_med.expression('(1 / 0.622) * Q * P', {'Q': q_med, 'P': p_med})

    # Saturated vapor pressure [kPa] (FAO56 Eqn 11)
    esat = tair.expression(
        '0.6108 * (exp((17.27 * T_air) / (T_air + 237.3)))', {'T_air': tair}
    )

    # Relative humidity (%)  (FAO56 Eqn 10)
    rh = ea.divide(esat).multiply(100).rename('rh')

    # Surface temperature correction based on precipitation and reference ET

    # Accumulation time period
    accum_period = -60

    # Accum meteo data
    gridmet_accum = (
        ee.ImageCollection(meteorology_source_daily)
        .filterDate(ee.Date(time_start).advance(accum_period, 'days'), ee.Date(time_start))
    )

    # Reference ET
    etr_accum = gridmet_accum.select('etr').sum()

    # Precipitation
    precipt_accum = gridmet_accum.select('pr').sum()

    # Ratio between precipt/etr
    ratio = precipt_accum.divide(etr_accum)

    # Temperature adjustment offset (Allen2013 Eqn 8)
    tfac = etr_accum.expression('2.6 - 13 * ratio', {'ratio': ratio})
    tfac = ee.Image(tfac.where(ratio.gt(0.2), 0)).rename('tfac')

    # Resample
    tmin = tmin.subtract(273.15).resample('bilinear')
    tmax = tmax.subtract(273.15).resample('bilinear')
    tair = tair.resample('bilinear')
    wind_med = wind_med.resample('bilinear')
    rh = rh.resample('bilinear')
    rs_inst = rs_inst.resample('bilinear')
    rs_24h = rs_24h.resample('bilinear')

    return [tmin, tmax, tair, wind_med, rh, rs_inst, rs_24h, tfac]


def era5land(time_start, meteorology_source_inst, meteorology_source_daily):
    """
    Load ERA5-Land meteorology for the target image time

    Parameters
    ----------
    time_start : ee.Number, int, str
        Image property: time start of the image.
    meteorology_source_inst : ee.ImageCollection, str
        Instantaneous meteorological data.
    meteorology_source_daily :  ee.ImageCollection, str
        Daily meteorological data.

    Returns
    -------
    ee.Image

    Notes
    -----
    Accepted collections:
    Inst : ECMWF/ERA5_LAND/HOURLY
    Daily : projects/openet/assets/meteorology/era5land/na/daily
            projects/openet/assets/meteorology/era5land/sa/daily
    """

    # Get date information
    time_start = ee.Number(time_start)

    # Filtering Daily data (align to 00:00 UTC of the image date so we don't shift to D+1)
    start_date = ee.Date(ee.Date(time_start).format('YYYY-MM-dd'))
    meteorology_daily = (
        ee.ImageCollection(meteorology_source_daily)
        .filterDate(start_date, start_date.advance(1, 'day'))
        .first()
    )

    # Instantaneous data
    meteorology_inst_collection = ee.ImageCollection(meteorology_source_inst)

    # Linear interpolation
    previous_time = time_start.subtract(1 * 60 * 60 * 1000)
    next_time = time_start.add(1 * 60 * 60 * 1000)

    previous_image = (
        meteorology_inst_collection.filterDate(previous_time, time_start)
        .limit(1, 'system:time_start', False).first()
    )

    next_image = (
        meteorology_inst_collection.filterDate(time_start, next_time)
        .limit(1, 'system:time_start', True).first()
    )

    image_prev_time = ee.Number(previous_image.get('system:time_start'))
    image_next_time = ee.Number(next_image.get('system:time_start'))

    delta_time = time_start.subtract(image_prev_time).divide(image_next_time.subtract(image_prev_time))

    # Get daily band names to support both projects/openet/assets and ECMWF/ERA5_LAND/DAILY_AGGR
    daily_band_names = meteorology_daily.bandNames()

    # Incoming shortwave down [W m-2]
    # The band is called "surface_solar_radiation_downwards_sum" in ECMWF/ERA5_LAND/DAILY_AGGR
    # and "surface_solar_radiation_downwards" in projects/openet/assets
    rs_band = ee.Algorithms.If(
        daily_band_names.contains('surface_solar_radiation_downwards'),
        'surface_solar_radiation_downwards',
        'surface_solar_radiation_downwards_sum'
    )
    rs_24h = (
        meteorology_daily.select([rs_band], ['rs_24h'])
        .divide(1 * 60 * 60 * 24)
    )

    # Minimum air temperature [K]
    tmin = meteorology_daily.select(['temperature_2m_min'], ['tmin'])

    # Maximum air temperature [K]
    tmax = meteorology_daily.select(['temperature_2m_max'], ['tmax'])

    # Instantaneous incoming shortwave radiation [W m-2]
    rs_inst = (
        ee.ImageCollection(meteorology_source_inst)
        .filterDate(ee.Date(time_start), ee.Date(time_start).advance(1, 'hour'))
        .select('surface_solar_radiation_downwards_hourly')
        .mean()
        .divide(1 * 60 * 60)
        .rename('rs_inst')
    )

    # Air temperature [C]
    # TODO: LL- Change all temperatures to K ?
    tair = (
        next_image.select('temperature_2m')
        .subtract(previous_image.select('temperature_2m'))
        .multiply(delta_time)
        .add(previous_image.select('temperature_2m'))
        .subtract(273.15)
        .rename('tair')
    )

    # Wind speed [m/s]
    wind_u = (
        next_image.select('u_component_of_wind_10m')
        .subtract(previous_image.select('u_component_of_wind_10m'))
        .multiply(delta_time)
        .add(previous_image.select('u_component_of_wind_10m'))
    )

    wind_v = (
        next_image.select('v_component_of_wind_10m')
        .subtract(previous_image.select('v_component_of_wind_10m'))
        .multiply(delta_time)
        .add(previous_image.select('v_component_of_wind_10m'))
    )

    wind_med = wind_u.expression(
        'sqrt(ux_u ** 2 + ux_v ** 2)', {'ux_u': wind_u, 'ux_v': wind_v}
    )

    wind_med = wind_med.expression(
        'ux * (4.87) / log(67.8 * z - 5.42)', {'ux': wind_med, 'z': 10.0}
    ).rename('ux')

    # Dew point temperature [°K]
    tdp = (
        next_image.select('dewpoint_temperature_2m')
        .subtract(previous_image.select('dewpoint_temperature_2m'))
        .multiply(delta_time)
        .add(previous_image.select('dewpoint_temperature_2m'))
        .rename('tdp')
    )

    # Actual vapour pressure [kPa]
    ea = tdp.expression(
        '0.6108 * (exp((17.27 * T_air) / (T_air + 237.3)))', {'T_air': tdp.subtract(273.15)}
    )

    # SATURATED VAPOR PRESSURE [kPa]
    esat = tair.expression('0.6108 * (exp((17.27 * T_air) / (T_air + 237.3)))', {'T_air': tair})

    # RELATIVE HUMIDITY (%)
    rh = ea.divide(esat).multiply(100).rename('rh')

    # Surface temperature correction based on precipitation and reference ET
    # Accumulation time period
    accum_period = -60

    # Accum meteo data
    # Precipitation (support both total_precipitation and total_precipitation_sum)
    pr_band = ee.Algorithms.If(
        daily_band_names.contains('total_precipitation'),
        'total_precipitation',
        'total_precipitation_sum'
    )
    precipt_accum = (
        ee.ImageCollection(meteorology_source_daily)
        .filterDate(ee.Date(time_start).advance(accum_period, 'days'), ee.Date(time_start))
        .select([pr_band]).sum().multiply(1000).rename('total_precipitation')
    )

    # Reference ET (uses regional SA asset when available, falling back globally to ASCE alfalfa)
    etr_sa = (
        ee.ImageCollection('projects/ee-openetbrazil/assets/meteorological/daily/era5-land/sa')
        .filterDate(ee.Date(time_start).advance(accum_period, 'days'), ee.Date(time_start))
        .select('etr_asce').sum()
    )
    daily_60d_mean = (
        ee.ImageCollection('ECMWF/ERA5_LAND/DAILY_AGGR')
        .filterDate(ee.Date(time_start).advance(accum_period, 'days'), ee.Date(time_start))
        .mean()
        .set('system:time_start', ee.Date(time_start).advance(-30, 'days').millis())
    )
    etr_global = asce_et_ref_daily(daily_60d_mean, ref_type='alfalfa').multiply(60)
    etr_accum = etr_sa.unmask(etr_global)

    # Ratio between precipt/etr
    ratio = precipt_accum.divide(etr_accum).rename('ratio')

    # Temperature adjustment offset (Allen2013 Eqn 8)
    tfac = etr_accum.expression('2.6 - 13 * ratio', {'ratio': ratio})
    tfac = ee.Image(tfac.where(ratio.gt(0.2), 0)).rename('tfac')

    # Resample
    tmin = tmin.subtract(273.15).resample('bilinear')
    tmax = tmax.subtract(273.15).resample('bilinear')

    tair = tair.resample('bilinear')
    wind_med = wind_med.resample('bilinear')
    rh = rh.resample('bilinear')
    rs_inst = rs_inst.resample('bilinear')
    rs_24h = rs_24h.resample('bilinear')

    return [tmin, tmax, tair, wind_med, rh, rs_inst, rs_24h, tfac]
