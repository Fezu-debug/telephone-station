import itertools
import math
import re
from datetime import date


# ---------------------------------------------------------------- модель --
# Классы совпадают с диаграммой классов: _ - protected (#), __ - private (-)

class Person:
    """Базовый класс: ФИО человека."""

    def __init__(self, last_name="", first_name="", middle_name=""):
        self._last_name = last_name
        self._first_name = first_name
        self._middle_name = middle_name

    def get_fio(self):
        return f"{self._last_name} {self._first_name} {self._middle_name}"


class Service:
    """Услуга станции: название и цена."""

    def __init__(self, name="", price=0.0):
        if price < 0:
            raise ValueError("Цена услуги не может быть отрицательной")
        self.__name = name
        self.__price = price

    def get_name(self):
        return self.__name

    def get_price(self):
        return self.__price


class Conversation:
    """Один разговор - строка счёта."""

    def __init__(self, minutes=0, cost=0.0):
        if minutes < 0 or cost < 0:
            raise ValueError("Минуты и стоимость не могут быть отрицательными")
        self.__minutes = minutes
        self.__cost = cost

    def get_minutes(self):
        return self.__minutes

    def get_cost(self):
        return self.__cost


class Bill:
    """Счёт за разговоры и услуги."""

    # Общий счётчик: номера счетов выдаются автоматически 1, 2, 3...
    __numbers = itertools.count(1)

    def __init__(self, issue_date=None):
        self.__number = next(Bill.__numbers)
        self.__issue_date = issue_date or date.today()
        self.__is_paid = False
        self.__services = []
        self.__conversations = []

    def is_paid(self):
        return self.__is_paid

    def __check_not_paid(self):
        # Оплаченный счёт менять нельзя
        if self.__is_paid:
            raise RuntimeError("Счёт уже оплачен, изменять его нельзя")

    def add_service(self, service):
        self.__check_not_paid()
        if service not in self.__services:  # одну услугу дважды не берём
            self.__services.append(service)

    # Композиция: счёт сам создаёт разговор
    def add_conversation(self, minutes, cost):
        self.__check_not_paid()
        self.__conversations.append(Conversation(minutes, cost))

    def get_sum(self):
        total = sum(c.get_cost() for c in self.__conversations)
        total += sum(s.get_price() for s in self.__services)
        return total

    def pay(self):
        self.__is_paid = True

    def print_info(self):
        status = "оплачен" if self.__is_paid else "не оплачен"
        return (f"Счёт №{self.__number} от {self.__issue_date:%d.%m.%Y}, "
                f"сумма: {self.get_sum():.2f}, {status}")


def normalize_phone(text):
    """Убирает пробелы и дефисы, проверяет формат: [+]7-15 цифр."""
    phone = re.sub(r"[\s-]", "", text)
    if not re.fullmatch(r"\+?\d{7,15}", phone):
        raise ValueError("Неверный номер телефона (нужно 7-15 цифр, можно с +)")
    return phone


class Subscriber(Person):
    """Абонент станции."""

    def __init__(self, last_name="", first_name="", middle_name="", phone_number=""):
        super().__init__(last_name, first_name, middle_name)
        self.__phone_number = normalize_phone(phone_number)
        self.__connection_date = date.today()
        self.__is_blocked = False
        self.__services = []
        self.__bills = []

    def get_phone_number(self):
        return self.__phone_number

    def is_blocked(self):
        return self.__is_blocked

    # Возвращаем копии списков, чтобы снаружи их нельзя было испортить
    def get_services(self):
        return list(self.__services)

    def get_bills(self):
        return list(self.__bills)

    def add_bill(self, bill):
        self.__bills.append(bill)

    # Заблокированный абонент не может выбирать услуги
    def choose_service(self, service):
        if self.__is_blocked:
            raise RuntimeError("Абонент заблокирован")
        if service not in self.__services:
            self.__services.append(service)

    def pay_bill(self, bill):
        """True - оплатили; False - чужой или уже оплаченный счёт."""
        if bill not in self.__bills or bill.is_paid():
            return False
        bill.pay()
        return True

    def block(self):
        self.__is_blocked = True

    # Добавлена функция разблокировки
    def unblock(self):
        self.__is_blocked = False

    def info(self):
        text = (f"{self.get_fio()}, тел.: {self.__phone_number}, "
                f"подключён: {self.__connection_date:%d.%m.%Y}")
        return text + (", ЗАБЛОКИРОВАН" if self.__is_blocked else "")


class Administrator(Person):
    """Администратор: подключает абонентов, смотрит долги, блокирует."""

    def __init__(self, last_name="", first_name="", middle_name="", login=""):
        super().__init__(last_name, first_name, middle_name)
        self.__login = login
        self.__subscribers = []

    def get_subscribers(self):
        return list(self.__subscribers)

    def connect_subscriber(self, subscriber):
        # Номер телефона у абонентов должен быть уникальным
        for s in self.__subscribers:
            # "+375..." и "375..." - один и тот же номер
            if s.get_phone_number().lstrip("+") == subscriber.get_phone_number().lstrip("+"):
                raise ValueError("Абонент с таким номером уже подключён")
        self.__subscribers.append(subscriber)

    def get_unpaid_bills(self):
        return [bill for _, bill in self.get_unpaid_with_owners()]

    # Пары (абонент, счёт): сразу видно, чей счёт
    def get_unpaid_with_owners(self):
        return [(s, bill) for s in self.__subscribers
                for bill in s.get_bills() if not bill.is_paid()]

    # Блокировать можно только подключённого абонента
    def block_subscriber(self, subscriber):
        if subscriber not in self.__subscribers:
            raise ValueError("Абонент не подключён к станции")
        subscriber.block()

    def about(self):
        return f"{self.get_fio()}, логин: {self.__login}"


# ------------------------------------------------------------- интерфейс --

admin = None  # создаётся при запуске в create_admin()
catalog = [Service("Определитель номера", 5),
           Service("Роуминг", 12.5),
           Service("Голосовая почта", 3)]


# Данные администратора вводятся при запуске
def create_admin():
    print("=== Вход администратора ===")
    last_name = read_text("Введите фамилию: ")
    first_name = read_text("Введите имя: ")
    middle_name = read_text("Введите отчество: ")
    login = read_text("Введите логин: ")
    return Administrator(last_name, first_name, middle_name, login)


def show_menu():
    print()
    print(f"=== Телефонная станция. Администратор: {admin.about()} ===")
    print("1 - Подключить абонента")
    print("2 - Показать абонентов")
    print("3 - Добавить услугу в перечень станции")
    print("4 - Выбрать услугу абонентом")
    print("5 - Выставить счёт абоненту")
    print("6 - Оплатить счёт")
    print("7 - Показать неоплаченные счета")
    print("8 - Заблокировать абонента")
    print("9 - Выход")


# Проверка ввода: цикл повторяется, пока значение некорректно
def read_text(prompt):
    while True:
        text = input(prompt).strip()
        if text:
            return text
        print("Ошибка ввода!\nПовторите ввод")


def read_int(prompt, min_value, max_value):
    while True:
        try:
            value = int(input(prompt))
            if min_value <= value <= max_value:
                return value
        except ValueError:
            pass
        print(f"Ошибка ввода! Нужно целое число от {min_value} до {max_value}")


def read_float(prompt):
    while True:
        try:
            value = float(input(prompt).replace(",", "."))
            if math.isfinite(value) and value >= 0:  # отсекаем inf и nan
                return value
        except ValueError:
            pass
        print("Ошибка ввода! Нужно неотрицательное число")


def read_phone(prompt):
    while True:
        try:
            return normalize_phone(input(prompt))
        except ValueError as ex:
            print("Ошибка:", ex)


# Выбор абонента по номеру; None, если абонентов ещё нет
def select_subscriber():
    subscribers = admin.get_subscribers()
    if not subscribers:
        print("Абонентов нет! Сначала подключите абонента (пункт 1)")
        return None
    for i, s in enumerate(subscribers, 1):
        print(f"{i}. {s.info()}")
    return subscribers[read_int("Введите номер абонента: ", 1, len(subscribers)) - 1]


def connect_subscriber():
    last_name = read_text("Введите фамилию абонента: ")
    first_name = read_text("Введите имя абонента: ")
    middle_name = read_text("Введите отчество абонента: ")
    phone = read_phone("Введите номер телефона: ")
    try:
        subscriber = Subscriber(last_name, first_name, middle_name, phone)
        admin.connect_subscriber(subscriber)
        print("Абонент подключён:", subscriber.info())
    except ValueError as ex:
        print("Ошибка:", ex)


def show_subscribers():
    subscribers = admin.get_subscribers()
    if not subscribers:
        print("Абонентов нет!")
        return
    print("---------------------------------------------")
    for i, s in enumerate(subscribers, 1):
        print(f"{i}. {s.info()}")
        names = ", ".join(sv.get_name() for sv in s.get_services()) or "не выбраны"
        print(f"   Услуги: {names}; счетов: {len(s.get_bills())}")
    print("---------------------------------------------")


def add_service_to_catalog():
    name = read_text("Введите название услуги: ")
    price = read_float("Введите цену услуги: ")
    catalog.append(Service(name, price))
    print("Услуга добавлена в перечень")


def choose_service():
    subscriber = select_subscriber()
    if subscriber is None:
        return
    print("Доступные услуги:")
    for i, sv in enumerate(catalog, 1):
        print(f"{i}. {sv.get_name()} - {sv.get_price():.2f}")
    item = read_int("Введите номер услуги: ", 1, len(catalog))
    try:
        subscriber.choose_service(catalog[item - 1])
        print("Услуга выбрана")
    except RuntimeError as ex:
        print("Ошибка:", ex)


# Разговоры вводятся вручную, выбранные абонентом услуги добавляются сами
def issue_bill():
    subscriber = select_subscriber()
    if subscriber is None:
        return
    bill = Bill()
    print("Введите разговоры за период (длительность 0 - закончить ввод)")
    while True:
        minutes = read_int("Длительность разговора, мин: ", 0, 10000)
        if minutes == 0:
            break
        bill.add_conversation(minutes, read_float("Стоимость разговора: "))
    for service in subscriber.get_services():
        bill.add_service(service)
    subscriber.add_bill(bill)
    print("Счёт выставлен:", bill.print_info())


def pay_bill():
    subscriber = select_subscriber()
    if subscriber is None:
        return
    unpaid = [b for b in subscriber.get_bills() if not b.is_paid()]
    if not unpaid:
        print("У абонента нет неоплаченных счетов")
        return
    for i, b in enumerate(unpaid, 1):
        print(f"{i}. {b.print_info()}")
    item = read_int("Введите номер оплачиваемого счёта: ", 1, len(unpaid))
    if subscriber.pay_bill(unpaid[item - 1]):
        print("Счёт оплачен")
    else:
        print("Оплатить счёт не удалось")


def show_unpaid_bills():
    pairs = admin.get_unpaid_with_owners()
    if not pairs:
        print("Неоплаченных счетов нет!")
        return
    print("---------------------------------------------")
    for s, bill in pairs:
        print(f"{s.get_fio()} ({s.get_phone_number()}): {bill.print_info()}")
    total = sum(bill.get_sum() for _, bill in pairs)
    print(f"Всего неоплаченных счетов: {len(pairs)} на сумму {total:.2f}")
    print("---------------------------------------------")


def block_subscriber():
    subscriber = select_subscriber()
    if subscriber is None:
        return
    if subscriber.is_blocked():
        print("Абонент уже заблокирован")
        L = input("Хотите ли вы разблокировать абонента? (да/нет): ").strip().lower()

        if L == "да":
            subscriber.unblock()
            print("Абонент разблокирован:", subscriber.info())
        else:
            print("Разблокировка отменена")

    else:
        try:
            admin.block_subscriber(subscriber)
            print("Абонент заблокирован:", subscriber.info())
        except ValueError as ex:
            print("Ошибка:", ex)


def main():
    global admin
    actions = {1: connect_subscriber, 2: show_subscribers,
               3: add_service_to_catalog, 4: choose_service,
               5: issue_bill, 6: pay_bill,
               7: show_unpaid_bills, 8: block_subscriber}
    try:
        admin = create_admin()
        while True:
            show_menu()
            try:
                choice = int(input("> "))
            except ValueError:
                choice = -1
            if choice == 9:
                break
            if choice in actions:
                actions[choice]()
            else:
                print("Такого пункта меню нет!")
    except (KeyboardInterrupt, EOFError):  # Ctrl+C / конец ввода
        print("\nВвод прерван")
    print("Работа завершена")


if __name__ == "__main__":
    main()
