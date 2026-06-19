import os
import time
from selenium import webdriver
from selenium.common import NoSuchElementException, TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.wait import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from dotenv import load_dotenv

load_dotenv()

EMAIL = os.environ.get("EMAIL")
PASSWORD = os.environ.get("PASSWORD")
NAME = os.environ.get("NAME")
URL = "https://appbrewery.github.io/gym/"

chrome_options = webdriver.ChromeOptions()
chrome_options.add_experimental_option("detach", True)

user_data_dir = os.path.join(os.getcwd(), "chrome_profile")
chrome_options.add_argument(f"--user-data-dir={user_data_dir}")

driver = webdriver.Chrome(options=chrome_options)
driver.get(URL)

wait = WebDriverWait(driver,2)

def retry(func,retries=7,description=None):
    for i in range(retries):
        print(f"Trying {description}. Attempt: {i+1}")
        try:
            return func()
        except (TimeoutException,NoSuchElementException):
            if i == retries-1:
                raise
            time.sleep(1)
    return None


def login():
    login_element = wait.until(EC.element_to_be_clickable((By.ID,"login-button")))
    login_element.click()
    time.sleep(2)
    email_element = driver.find_element(by=By.NAME,value="email")
    email_element.clear()
    email_element.send_keys(EMAIL)

    password_element = driver.find_element(by=By.NAME,value="password")
    password_element.clear()
    password_element.send_keys(PASSWORD)

    submit_login = driver.find_element(By.ID, "submit-button")
    submit_login.click()

    wait.until(EC.element_to_be_clickable((By.ID, "schedule-page")))

def book_class(booking_button):
    booking_button.click()
    wait.until(lambda d: booking_button.text == "Booked")

retry(login,description="login")

all_class = driver.find_elements(By.CSS_SELECTOR, "div[id^='class-card-']")
booked_classes = 0
waitlist_classes = 0
already_booked = 0
processed_class = []

for each_class in all_class:
    day_group = each_class.find_element(By.XPATH,value="./ancestor::div[contains(@id, 'day-group-')]")
    day_title = day_group.find_element(By.TAG_NAME, "h2").text

    if "Tue" in day_title or "Thu" in day_title:
        time_text = each_class.find_element(By.CSS_SELECTOR,value='p[id^="class-time-"]').text
        if "6:00 PM" in time_text:
            class_name = each_class.find_element(By.CSS_SELECTOR,value='h3[id^="class-name-"]').text
            book_button = each_class.find_element(By.CSS_SELECTOR,value='button[id^="book-button-"]')
            book_status = book_button.text

            class_info = f"{class_name} on {day_title}"
            if book_status == "Booked":
                print(f"✓ Booked: {class_info}")
                already_booked +=1
                processed_class.append(f"[Booked] {class_info}")
            elif book_status == "Waitlisted":
                print(f"✓ Already on waitlist: {class_info}")
                already_booked +=1
                processed_class.append(f"[Waitlisted] {class_info}")
            elif book_status == "Join Waitlist":
                retry(lambda: book_class(book_button), description="Waitlisting")
                print(f"✓ Joined waitlist for: {class_info}")
                processed_class.append(f"[New Waitlist] {class_info}")
                waitlist_classes +=1
                time.sleep(0.5)
            elif book_status == "Book Class":
                retry(lambda: book_class(book_button), description="Booking")
                print(f"✓ Successfully booked: {class_info}")
                processed_class.append(f"[New Booking] {class_info}")
                booked_classes += 1
                time.sleep(0.5)


print("\n---BOOKING SUMMARY---")
print(f"Classes booked: {booked_classes}")
print(f"Waitlists joined: {waitlist_classes}")
print(f"Already booked/waitlisted: {already_booked}")
total_booked = booked_classes+waitlist_classes+already_booked
print(f"Total Tuesday & Thursday 6pm classes processed: {total_booked}")

print("\n---DETAILED CLASS LIST ---")
for class_detail in processed_class:
    print(f" • {class_detail}")

print(f"--- VERIFYING ON MY BOOKINGS PAGE ---")

def get_my_booking():
    my_booking = driver.find_element(By.ID,value="my-bookings-link")
    my_booking.click()

    wait.until(EC.presence_of_element_located((By.ID,"my-bookings-page")))
    all_cards = driver.find_elements(By.CSS_SELECTOR, value="div[id*='card-']")

    if not all_cards:
        raise TimeoutException("No booking cards found - page may not have loaded")
    return all_cards

every_card = retry(get_my_booking, description="Get my bookings")

verified_count = 0
for card in every_card:
    try:
        when_para = card.find_element(By.XPATH, ".//p[strong[text()='When:']]")
        when_text = when_para.text

        if ("Tue" in when_text or "Thu" in when_text) and "6:00 PM" in when_text:
            class_name = card.find_element(By.TAG_NAME,value="h3").text
            print(f"✓ Verified: {class_name}")
            verified_count+=1
    except NoSuchElementException:
        pass

print(f"\n--- VERIFICATION RESULT ---")
print(f"Expected: {total_booked} bookings")
print(f"Found: {verified_count} bookings")

if total_booked == verified_count:
    print("✅ SUCCESS: All bookings verified!")
else:
    print(f"❌ MISMATCH: Missing {total_booked - verified_count} bookings")





