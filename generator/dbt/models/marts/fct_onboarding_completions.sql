select
    event_id as completion_id,
    account_id,
    occurred_at as completed_at
from {{ source('product', 'events') }}
where event_type = 'checklist_done'
