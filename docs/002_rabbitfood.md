# RabbitFood storage

See [automatic setup](../README.md#automatic-table-setup) and the [versioned definition](../migrations/002_rabbitfood.sql). Verify food logging, undo and journal totals after migration. Retain both tables and their data when rolling back code.

## Existing RabbitFood installations

If both RabbitFood tables exist without fluid columns, apply only the following addition in the verified working database after backup. Existing rows retain unknown fluid amounts. New installations already include these columns.

```sql
BEGIN;
ALTER TABLE happi.foods ADD COLUMN fluid_ml INTEGER CHECK (fluid_ml >= 0);
ALTER TABLE happi.food_entries ADD COLUMN fluid_ml INTEGER CHECK (fluid_ml >= 0);
COMMIT;
```
