select
    district_id,
    district_name,
    province,
    cropland_share,
    n_effective_crop_cells,
    cropland_fallback,
    case when cropland_fallback then 'Area-weighted (too little cropland)'
         else 'Cropland-weighted' end as rainfall_weighting
from {{ ref('stg_districts') }}
