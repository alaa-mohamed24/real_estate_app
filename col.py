import sqlite3

conn = sqlite3.connect("instance/real_estate.db")
conn.execute(
    "ALTER TABLE properties ADD COLUMN offer_type VARCHAR(20) NOT NULL DEFAULT 'sale'"
)
conn.commit()
conn.close()
print("DONE")