select
    activity_id,
    account_id,
    occurred_at,
    activity_type
from {{ source('crm', 'activities') }}
