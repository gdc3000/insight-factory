-- One row per day from billing's first month to the last day in the data, so cumulative metrics stop there.
with days as (
    {{ dbt.date_spine('day', "make_date(2023, 1, 1)", "make_date(2027, 1, 1)") }}
)
select cast(date_day as date) as date_day
from days
where date_day <= (select max(snapshot_month) from {{ source('billing', 'subscriptions') }})
