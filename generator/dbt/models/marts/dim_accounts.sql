select
    a.account_id,
    a.created_at,
    a.region,
    a.segment,
    a.acquisition_channel,
    s.onboarding_flow
from {{ source('crm', 'accounts') }} a
left join {{ source('product', 'events') }} s
    on s.account_id = a.account_id and s.event_type = 'signup'
