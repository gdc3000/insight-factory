select
    account_id || '-' || strftime(snapshot_month, '%Y-%m') as account_month_id,
    account_id,
    snapshot_month as month_end,
    arr,
    paid_seats as billed_seats,
    price_per_seat,
    term_end
from {{ source('billing', 'subscriptions') }}
