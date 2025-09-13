import MySQLdb

# Database configuration
db_config = {
    'host': 'localhost',
    'user': 'root',
    'passwd': 'Ammukanu078@',
    'db': 'ammu',
}
  
# Create a connection to the database
conn = MySQLdb.connect(**db_config) 