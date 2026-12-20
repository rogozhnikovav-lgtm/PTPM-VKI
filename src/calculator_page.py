from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


class CalculatorPage:
    """Page Object для https://www.globalsqa.com/angularJs-protractor/SimpleCalculator/"""

    URL = "https://www.globalsqa.com/angularJs-protractor/SimpleCalculator/"

    # Приватные локаторы (кортежи By)
    _FIRST_INPUT = (By.CSS_SELECTOR, "input[ng-model='a']")
    _SECOND_INPUT = (By.CSS_SELECTOR, "input[ng-model='b']")
    _OPERATION_SELECT = (By.CSS_SELECTOR, "select[ng-model='operation']")
    _RESULT = (By.CSS_SELECTOR, "b.result")

    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, 10)

    def open(self):
        self.driver.get(self.URL)
        self.wait.until(EC.presence_of_element_located(self._FIRST_INPUT))
        return self

    def enter_first_number(self, value):
        field = self.wait.until(EC.element_to_be_clickable(self._FIRST_INPUT))
        field.clear()
        field.send_keys(str(value))

    def enter_second_number(self, value):
        field = self.wait.until(EC.element_to_be_clickable(self._SECOND_INPUT))
        field.clear()
        field.send_keys(str(value))

    def select_operation(self, operation):
        """operation: '+', '-', '*', '/', '**'"""
        from selenium.webdriver.support.ui import Select
        select = Select(self.wait.until(EC.presence_of_element_located(self._OPERATION_SELECT)))
        select.select_by_value(operation)

    def get_result(self):
        element = self.wait.until(EC.presence_of_element_located(self._RESULT))
        text = element.text.strip()
        return text.split("=")[-1].strip()

    def calculate(self, a, b, operation):
        """Удобный комбинированный метод для одного расчёта."""
        self.enter_first_number(a)
        self.enter_second_number(b)
        self.select_operation(operation)
        return self.get_result()