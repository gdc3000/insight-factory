select
    response_id,
    account_id,
    responded_at,
    survey,
    answer
from {{ source('survey', 'responses') }}
