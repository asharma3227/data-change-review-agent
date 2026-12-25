select customer_id, email, customer_segment
from {{ source('raw', 'customers') }}
