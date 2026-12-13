select
    change_id,
    deal_id,
    account_id,
    change_date,
    change_type,
    channel,
    arr_change,
    seats_change,
    synced_at
from {{ source('billing', 'arr_changes') }}
