
import sqlite3

# Connect to database
connection = sqlite3.connect("careertrack.db")

# Create cursor
cursor = connection.cursor()

# Create table
cursor.execute("""
CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company TEXT NOT NULL,
    role TEXT NOT NULL,
    status TEXT DEFAULT 'Applied'
)
""")

# Insert data
cursor.execute("""
INSERT INTO applications (company, role, status)
VALUES (?, ?, ?)
""", ("TCS", "Python Developer", "Applied"))

# Save changes
connection.commit()

# Retrieve data
cursor.execute("SELECT * FROM applications")

results = cursor.fetchall()

for application in results:
    print(application)

# Close connection
connection.close()
