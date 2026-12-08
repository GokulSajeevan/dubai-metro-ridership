"""Profile one raw ridership part: columns, row count, date range, sort order."""
import sys
import duckdb

sys.stdout.reconfigure(encoding="utf-8")  # DuckDB tables use box-drawing chars
path = sys.argv[1]
con = duckdb.connect()
con.execute(f"CREATE VIEW r AS SELECT * FROM read_csv('{path}', header=true, all_varchar=true)")

print(con.sql("DESCRIBE r"))
print(con.sql("""
    SELECT COUNT(*) AS rows, MIN(txn_date) AS min_date, MAX(txn_date) AS max_date,
           COUNT(DISTINCT txn_date) AS days
    FROM r"""))
print(con.sql("SELECT txn_date, COUNT(*) n FROM r GROUP BY 1 ORDER BY 1"))
print(con.sql("SELECT txn_type, COUNT(*) n FROM r GROUP BY 1 ORDER BY 2 DESC"))
print(con.sql("SELECT line_name, COUNT(*) n FROM r GROUP BY 1 ORDER BY 2 DESC"))
# Is the file sorted by date? Count places where date goes backwards.
print(con.sql("""
    SELECT COUNT(*) AS date_goes_backwards FROM (
      SELECT txn_date, LAG(txn_date) OVER () AS prev FROM r) WHERE txn_date < prev"""))
print(con.sql("SELECT COUNT(*) FILTER (WHERE start_location IS NULL) AS null_start, "
              "COUNT(*) FILTER (WHERE txn_time IS NULL) AS null_time FROM r"))
