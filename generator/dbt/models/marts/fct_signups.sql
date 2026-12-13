select
    event_id as signup_id,
    account_id,
    occurred_at as signed_up_at,
    onboarding_flow
from {{ source('product', 'events') }}
where event_type = 'signup'
