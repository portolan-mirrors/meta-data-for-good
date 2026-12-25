# COG validation

`tools/validate_cogs.py` ran `rio_cogeo.cogeo.cog_validate` (strict=False) on a fixed random sample of the publisher's GeoTIFFs and on every COG this catalog hosts.

| Collection | File | Valid COG | Errors | Warnings |
|---|---|---|---|---|
| chm-v2 | [0210211011.tif](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/forests/v2/global/dinov3_global_chm_v2_ml3/chm/0210211011.tif) | yes | - | - |
| chm-v2 | [1202203331.tif](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/forests/v2/global/dinov3_global_chm_v2_ml3/chm/1202203331.tif) | yes | - | - |
| chm-v2 | [3001210021.tif](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/forests/v2/global/dinov3_global_chm_v2_ml3/chm/3001210021.tif) | yes | - | - |
| chm-v2 | [1221220020.tif](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/forests/v2/global/dinov3_global_chm_v2_ml3/chm/1221220020.tif) | yes | - | - |
| chm-v2 | [1302033303.tif](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/forests/v2/global/dinov3_global_chm_v2_ml3/chm/1302033303.tif) | yes | - | - |
| chm-v2 | [1223023212.tif](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/forests/v2/global/dinov3_global_chm_v2_ml3/chm/1223023212.tif) | yes | - | - |
| chm-v2-10m (mean) | [1210133.tif](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/forests/v2/global/dinov3_global_chm_v2_ml3_10m_mean/chm/1210133.tif) | yes | - | - |
| chm-v2-10m (mean) | [0033203.tif](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/forests/v2/global/dinov3_global_chm_v2_ml3_10m_mean/chm/0033203.tif) | yes | - | - |
| chm-v2-10m (p95) | [1221112.tif](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/forests/v2/global/dinov3_global_chm_v2_ml3_10m_p95/chm/1221112.tif) | yes | - | - |
| chm-v2-10m (p95) | [3110301.tif](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/forests/v2/global/dinov3_global_chm_v2_ml3_10m_p95/chm/3110301.tif) | yes | - | - |
| chm-v1 | [021333233.tif](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/forests/v1/alsgedi_global_v6_float/chm/021333233.tif) | no | The file is greater than 512xH or 512xW, but is not tiled | The file is greater than 512xH or 512xW, it is recommended to include internal overviews |
| chm-v1 | [002220220.tif](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/forests/v1/alsgedi_global_v6_float/chm/002220220.tif) | no | The file is greater than 512xH or 512xW, but is not tiled | The file is greater than 512xH or 512xW, it is recommended to include internal overviews |
| chm-v1 | [123020032.tif](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/forests/v1/alsgedi_global_v6_float/chm/123020032.tif) | no | The file is greater than 512xH or 512xW, but is not tiled | The file is greater than 512xH or 512xW, it is recommended to include internal overviews |
| chm-v1-downsampled | [meta_chm_lat=-0.0_lon=-140.0_p95.tif](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/forests/v1/alsgedi_global_v6_float_epsg4326_v3_10deg/meta_chm_lat=-0.0_lon=-140.0_p95.tif) | no | The file is greater than 512xH or 512xW, but is not tiled | The file is greater than 512xH or 512xW, it is recommended to include internal overviews |
| chm-v1-downsampled | [meta_chm_lat=-50.0_lon=170.0_p95.tif](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/forests/v1/alsgedi_global_v6_float_epsg4326_v3_10deg/meta_chm_lat=-50.0_lon=170.0_p95.tif) | no | The file is greater than 512xH or 512xW, but is not tiled | The file is greater than 512xH or 512xW, it is recommended to include internal overviews |
| hrsl-general | [cog_globallat_-10_lon_120_general-v1.5.2.tif](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/hrsl-cogs/hrsl_general/v1.5/cog_globallat_-10_lon_120_general-v1.5.2.tif) | yes | - | - |
| hrsl-general | [cog_globallat_30_lon_-10_general-v1.5.2.tif](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/hrsl-cogs/hrsl_general/v1.5/cog_globallat_30_lon_-10_general-v1.5.2.tif) | yes | - | - |
| hrsl-general | [cog_globallat_70_lon_10_general-v1.5.1.tif](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/hrsl-cogs/hrsl_general/v1.5/cog_globallat_70_lon_10_general-v1.5.1.tif) | yes | - | - |
| hrsl-general | [cog_globallat_-40_lon_-60_general-v1.1.tif](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/hrsl-cogs/hrsl_general/v1/cog_globallat_-40_lon_-60_general-v1.1.tif) | yes | - | - |
| hrsl-general | [cog_globallat_40_lon_20_general-v1.1.tif](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/hrsl-cogs/hrsl_general/v1/cog_globallat_40_lon_20_general-v1.1.tif) | yes | - | - |
| hosted | `canopy-height/chm-v1/acquisition-date.tif` | yes | - | - |
| hosted | `canopy-height/chm-v2-10m/overview-mean.tif` | yes | - | - |
| hosted | `canopy-height/chm-v2-10m/overview-p95.tif` | yes | - | - |
| hosted | `electrical-grid/grid-rasters/cote-divoire/cote-divoire.tif` | yes | - | - |
| hosted | `electrical-grid/grid-rasters/dr-congo/dr-congo.tif` | yes | - | - |
| hosted | `electrical-grid/grid-rasters/malawi/malawi.tif` | yes | - | - |
| hosted | `electrical-grid/grid-rasters/nigeria/nigeria.tif` | yes | - | - |
| hosted | `electrical-grid/grid-rasters/overview.tif` | yes | - | - |
| hosted | `electrical-grid/grid-rasters/uganda/uganda.tif` | yes | - | - |
| hosted | `electrical-grid/grid-rasters/zambia/zambia.tif` | yes | - | - |
| hosted | `population-density/hrsl-children-under-five/overview.tif` | yes | - | - |
| hosted | `population-density/hrsl-elderly-60-plus/overview.tif` | yes | - | - |
| hosted | `population-density/hrsl-general/overview.tif` | yes | - | - |
| hosted | `population-density/hrsl-men/overview.tif` | yes | - | - |
| hosted | `population-density/hrsl-women/overview.tif` | yes | - | - |
| hosted | `population-density/hrsl-women-of-reproductive-age-15-49/overview.tif` | yes | - | - |
| hosted | `population-density/hrsl-youth-15-24/overview.tif` | yes | - | - |
