select
    district_id,
    district_name,
    province,
    cropland_share,
    n_cells,
    n_crop_cells,
    n_effective_crop_cells,
    cropland_fallback
from {{ source('zdw', 'districts') }}
