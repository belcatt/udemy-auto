import os
import time
import argparse
from getpass import getpass

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from dotenv import load_dotenv

BRAVE_PATH = "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"
# UDEMY_LOGIN_URL = "https://www.udemy.com/join/login-popup/"
UDEMY_LOGIN_URL = "https://www.udemy.com/join/login-popup/?passwordredirect=True"

def get_credentials(prompt_password=False):
    load_dotenv()  # reads .env if present
    email = os.getenv("UDEMY_EMAIL")
    password = os.getenv("UDEMY_PASSWORD")
    print(f"Loaded .env. Email: {email}, Password: {'set' if password else 'missing'}")

    if not email:
        email = input("Udemy email/phone: ").strip()

    if prompt_password or not password:
        password = getpass("Udemy password (input hidden): ")

    return email, password

def build_driver():
    options = webdriver.ChromeOptions()
    options.binary_location = BRAVE_PATH
    options.add_argument("--start-maximized")
    options.add_argument("--disable-notifications")
    options.add_experimental_option("detach", True)  # keep browsper open after Python exits
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--disable-blink-features=AutomationControlled")

    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)

def login_udemy(driver, email, password, timeout=60):
    driver.get("https://www.udemy.com/join/login-popup/")
    wait = WebDriverWait(driver, timeout)

    # 1) Cookie banner (best-effort; ignore if absent)
    try:
        accept = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "#onetrust-accept-btn-handler"))
        )
        accept.click()
        time.sleep(0.3)
    except TimeoutException:
        pass

    # 2) Find email field (several fallbacks)
    email_locators = [
        (By.NAME, "email"),
        (By.CSS_SELECTOR, 'input[type="email"]'),
        (By.CSS_SELECTOR, 'input[data-purpose="email"]'),
    ]
    password_locators = [
        (By.NAME, "password"),
        (By.CSS_SELECTOR, 'input[type="password"]'),
        (By.CSS_SELECTOR, 'input[data-purpose="password"]'),
    ]

    def find_first(locators):
        last_exc = None
        for how, what in locators:
            try:
                return wait.until(EC.presence_of_element_located((how, what)))
            except TimeoutException as e:
                last_exc = e
        if last_exc:
            raise last_exc

    email_input = find_first(email_locators)
    password_input = find_first(password_locators)

    # 3) Fill & submit
    email_input.clear()
    email_input.send_keys(email)
    email_input.send_keys(Keys.TAB)
    time.sleep(0.2)

    password_input.clear()
    password_input.send_keys(password)
    # Try submit via ENTER first
    password_input.send_keys(Keys.ENTER)

    # Sometimes ENTER doesn't trigger; try explicit submit button as fallback.
    try:
        WebDriverWait(driver, 4).until(EC.url_changes("https://www.udemy.com/join/login-popup/"))
    except TimeoutException:
        try:
            submit = driver.find_element(By.CSS_SELECTOR, 'button[type="submit"], button[data-purpose="login-submit"]')
            submit.click()
        except Exception:
            pass

    # 4) Post-login signals
    try:
        wait.until(EC.any_of(
            EC.url_contains("/home/"),
            EC.url_contains("/organization/home/"),
            EC.presence_of_element_located((By.CSS_SELECTOR, '[data-purpose="header-user-menu"]')),
            EC.presence_of_element_located((By.CSS_SELECTOR, 'a[href*="/home/my-courses/learning/"], a[aria-label*="My learning"]'))
        ))
    except TimeoutException:
        # Dump quick debug info and leave browser open for inspection
        current_url = driver.current_url
        try:
            snippet = driver.page_source[:1200]
        except Exception:
            snippet = "<could not fetch page_source>"
        raise RuntimeError(
            f"Login did not complete in {timeout}s.\nURL now: {current_url}\n\n"
            f"HTML snippet:\n{snippet}"
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prompt-password", action="store_true",
                        help="Prompt for password instead of using UDEMY_PASSWORD env var")
    args = parser.parse_args()

    email, password = get_credentials(prompt_password=args.prompt_password)
    if not email or not password:
        print("Email and password required.")
        return

    driver = build_driver()
    try:
        login_udemy(driver, email, password)
        print("Login appears successful. Leaving browser open.")
        time.sleep(10)
    finally:
        # Uncomment to auto-close after run:
        # driver.quit()
        pass

if __name__ == "__main__":
    main()

