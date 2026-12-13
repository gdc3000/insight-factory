select
    account_id || '-' || strftime(week_ending, '%Y-%m-%d') as account_week_id,
    account_id,
    week_ending,
    paid_seats,
    active_seats
from {{ source('product', 'seat_activity_weekly') }}
