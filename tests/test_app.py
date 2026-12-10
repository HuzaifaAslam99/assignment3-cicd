import os
import sys
import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By

# APP_URL = os.getenv("APP_URL", "http://localhost:5000")
APP_URL = os.getenv("APP_URL", "http://127.0.0.1:5000")


@pytest.fixture
def driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    if (
        sys.platform.startswith("linux")
        and os.path.exists("/usr/bin/chromium")
        and os.path.exists("/usr/bin/chromedriver")
    ):
        options.binary_location = "/usr/bin/chromium"
        service = Service("/usr/bin/chromedriver")
        drv = webdriver.Chrome(service=service, options=options)
    else:
        drv = webdriver.Chrome(options=options)

    yield drv
    drv.quit()


def test_homepage_loads(driver):
    driver.get(APP_URL)
    assert "Task Board" in driver.title


def test_create_and_persist_task_in_db(driver):
    driver.get(APP_URL)
    input_box = driver.find_element(By.NAME, "title")
    input_box.clear()
    input_box.send_keys("Selenium DB Persistence Check")
    driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

    driver.refresh()
    assert "Selenium DB Persistence Check" in driver.page_source
