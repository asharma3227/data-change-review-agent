{{ config(materialized='table') }}

select customer_id, email
from {{ ref('stg_customers') }}
