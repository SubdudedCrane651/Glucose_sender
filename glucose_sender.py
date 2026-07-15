import paho.mqtt.publish as publish
import mysql.connector
import os
import json
import time

class Glucose_Reading:

    def __init__(self):
      self.load_last_glucose()

    def load_mysql_config(self):
            """Load MySQL config from separate JSON file"""
            json_file_path = os.path.join(os.path.expanduser("~"), "Documents", "mysql_config.json")

            if not os.path.exists(json_file_path):
                print("⚠ MySQL config file not found.")
                return None

            try:
                with open(json_file_path, "r") as file:
                    return json.load(file)
            except json.JSONDecodeError as e:
                print(f"❌ Error parsing MySQL config: {e}")
                return None

    def connect_to_mysql(self):
            config = self.load_mysql_config()
            if not config:
                return None

            try:
                connection = mysql.connector.connect(
                    host=config["host"],
                    user=config["user"],
                    password=config["password"],
                    database=config["database"],
                    charset="utf8mb4",
                    #cursorclass="pymysql.cursors.Cursor",
                    connect_timeout=5
                )
                print("✅ Connected to MySQL")
                return connection
            except mysql.connector.Error as err:
                print(f"❌ MySQL connection error: {err}")
                return None

    def load_last_glucose(self):
        config = self.load_mysql_config()
        if not config:
            print("⚠ MySQL config missing or invalid.")
            return

        connection = self.connect_to_mysql()
        if not connection:
            print("⚠ Skipping insert: No valid MySQL connection.")
            return
        
        cursor = connection.cursor()

        # Execute the query
        check_query = "SELECT value FROM glucose_readings ORDER BY timestamp DESC LIMIT 1"
        cursor.execute(check_query)

        row = cursor.fetchone()
        if not row:
            print("⚠ No glucose readings found in database.")
            return

        reading = row[0]

        # 1. Discovery message
        publish.single(
            "homeassistant/sensor/python_info/config",
            '{"name": "Python Info", "state_topic": "glucose/value"}',
            hostname="localhost"
        )
        
        # 2. Actual value
        publish.single(
            "glucose/value",
            reading,
            hostname="localhost"
        )

def main():
    reader = Glucose_Reading()

    try:
        while True:
            reader.load_last_glucose()
            time.sleep(60)  # wait 1 minute
    except KeyboardInterrupt:
        print("Stopping glucose monitor.")

if __name__ == "__main__":
    main()
    
