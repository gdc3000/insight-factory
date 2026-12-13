select
    account_id || '-' || experiment as assignment_id,
    account_id,
    experiment,
    variant,
    assigned_at
from {{ source('product', 'experiment_assignments') }}
