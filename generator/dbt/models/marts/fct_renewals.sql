select
    renewal_id,
    account_id,
    renewal_date,
    outcome,
    arr_before as arr_up_for_renewal,
    arr_after as renewed_arr,
    arr_before - arr_after as churned_arr,
    seats_before,
    seats_after
from {{ source('billing', 'renewals') }}
