select
    ticket_id,
    account_id,
    created_at,
    ticket_type
from {{ source('support', 'tickets') }}
