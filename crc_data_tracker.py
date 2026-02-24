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
import requests # Added to check internet connectivity

URL = "https://live.waitz.io/4vxie66a29ct"
FILE_NAME = "gt_rec_data.csv"

def is_crc_open():
    """Checks if the CRC is currently open based on GT hours."""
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

    # RETRY LOOP: Gives the Wi-Fi 3 chances to connect before skipping the window
    for attempt in range(3):
        driver = None # Initialize driver variable for safe cleanup
        try:
            # Step 1: Quick Connectivity Check
            # If this fails, it's a network issue, not a code issue.
            requests.get("https://www.google.com", timeout=5)
            
            # Step 2: Setup Selenium
            options = Options()
            options.add_argument("--headless")
            options.add_argument("--no-sandbox") # Added for stability in different network environments
            options.add_argument("--disable-dev-shm-usage")
            
            driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
            
            # Step 3: Scrape Waitz
            driver.get(URL)
            wait = WebDriverWait(driver, 45) # Increased slightly for campus Wi-Fi lag
            element = wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(), '%')]")))
            
            occupancy = element.text
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
            day_of_week = datetime.now().strftime("%A")
            
            # Step 4: Write to CSV
            with open(FILE_NAME, 'a', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([timestamp, day_of_week, occupancy])
                
            print(f"Logged: {timestamp} | Day: {day_of_week} | Value: {occupancy}")
            return  # Success! Exit the function and the loop.

        except Exception as e:
            # If it's a network error, print attempt and wait 30s
            print(f"[{datetime.now().strftime('%H:%M')}] Attempt {attempt + 1} failed (Network/Wi-Fi issue).")
            if attempt < 2:
                time.sleep(30) # Wait 30 seconds for the Mac to finish switching Wi-Fi
            else:
                print("All 3 attempts failed. Skipping this 15-minute interval.")
        
        finally:
            if driver:
                driver.quit()

if __name__ == "__main__":
    # Add headers if file is new
    try:
        with open(FILE_NAME, 'x', newline='') as f:
            csv.writer(f).writerow(["Timestamp", "Day", "Occupancy"])
    except FileExistsError:
        pass

    print(f"GT Rec Tracker Active for James Zaharias...")
    while True:
        collect_data()
        time.sleep(900) # Check every 15 minutes