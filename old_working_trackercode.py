"""
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import csv
from datetime import datetime
import time

URL = "https://live.waitz.io/4vxie66a29ct"
FILE_NAME = "gt_rec_data.csv"

def is_crc_open():
    now = datetime.now()
    day = now.weekday()  # Monday is 0, Sunday is 6
    hour = now.hour
    minute = now.minute
    current_time = hour + (minute / 60)

    # Mon-Fri: 5:30 AM - 11 PM
    if 0 <= day <= 4:
        return 5.5 <= current_time < 23.0
    # Sat: 9 AM - 10 PM
    elif day == 5:
        return 9.0 <= current_time < 22.0
    # Sun: 12 PM - 11 PM
    elif day == 6:
        return 12.0 <= current_time < 23.0
    return False

def collect_data():
    if not is_crc_open():
        print(f"[{datetime.now().strftime('%H:%M')}] CRC Closed. Battery Saver active.")
        return

    options = Options()
    options.add_argument("--headless") 
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    
    try:
        driver.get(URL)
        wait = WebDriverWait(driver, 40)
        element = wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(), '%')]")))
        
        occupancy = element.text
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        
        with open(FILE_NAME, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([timestamp, occupancy])
            
        print(f"Logged: {timestamp} | Value: {occupancy}")
        
    except Exception as e:
        print(f"[{datetime.now().strftime('%H:%M')}] Check failed (Potential Wi-Fi issue).")
    finally:
        driver.quit()

if __name__ == "__main__":
    # Add headers if file is new
    try:
        with open(FILE_NAME, 'x', newline='') as f:
            csv.writer(f).writerow(["Timestamp", "Occupancy"])
    except FileExistsError:
        pass

    print("GT Rec Tracker Active...")
    while True:
        collect_data()
        time.sleep(900) # Check every 15 minutes
"""