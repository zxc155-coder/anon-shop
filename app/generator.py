"""Random account generator.

The bot does NOT use a prefilled database of accounts; instead it generates a
plausible-looking record on demand when a purchase is confirmed.
"""

from __future__ import annotations

import random
import secrets
import string
import unicodedata
from dataclasses import dataclass

from .catalog import Product

# --- Source name pools (combined into surnames/given names randomly) ---
_MALE_FIRST_NAMES = (
    "Александр Алексей Андрей Антон Артём Борис Вадим Валентин Виктор Виталий "
    "Владимир Владислав Геннадий Георгий Григорий Даниил Денис Дмитрий Евгений "
    "Егор Иван Игнат Игорь Илья Кирилл Константин Лев Леонид Максим Марк Матвей "
    "Михаил Никита Николай Олег Павел Пётр Роман Руслан Святослав Семён Сергей "
    "Станислав Степан Тимофей Тимур Фёдор Эдуард Юрий Ярослав"
).split()

_FEMALE_FIRST_NAMES = (
    "Александра Алёна Алина Алла Анастасия Ангелина Анна Антонина Валентина "
    "Валерия Варвара Василиса Вера Виктория Галина Дарья Диана Евгения "
    "Екатерина Елена Елизавета Жанна Зоя Инна Ирина Кира Ксения Лариса Лидия "
    "Любовь Людмила Маргарита Марина Мария Надежда Наталья Нина Оксана Ольга "
    "Полина Раиса Светлана София Софья Татьяна Ульяна Юлия Яна"
).split()

_LAST_NAMES_MALE = (
    "Иванов Петров Сидоров Смирнов Кузнецов Попов Васильев Соколов Михайлов "
    "Новиков Фёдоров Морозов Волков Алексеев Лебедев Семёнов Егоров Павлов "
    "Козлов Степанов Николаев Орлов Андреев Макаров Никитин Захаров Зайцев "
    "Соловьёв Борисов Яковлев Григорьев Романов Воробьёв Сергеев Кузьмин "
    "Фролов Александров Дмитриев Королёв Гусев Киселёв Ильин Максимов Поляков"
).split()


@dataclass(frozen=True)
class GeneratedAccount:
    """One freshly-generated account record."""

    first_name: str
    last_name: str
    login: str
    password: str
    balance: int
    category: str  # "yandex_split" | "wb"


def _female_surname(male_surname: str) -> str:
    """Convert a Russian male surname to its female form (simple heuristics)."""
    if male_surname.endswith(("ов", "ев", "ин")):
        return male_surname + "а"
    if male_surname.endswith("ий"):
        return male_surname[:-2] + "ая"
    if male_surname.endswith("ой"):
        return male_surname[:-2] + "ая"
    return male_surname + "а"


def _password(length: int) -> str:
    """Generate a cryptographically-random alphanumeric password."""
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def _translit(text: str) -> str:
    """Very small ru→latin transliteration used to build a login from a surname."""
    table = {
        "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e",
        "ж": "zh", "з": "z", "и": "i", "й": "i", "к": "k", "л": "l", "м": "m",
        "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
        "ф": "f", "х": "h", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch",
        "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
    }
    text = unicodedata.normalize("NFC", text).lower()
    return "".join(table.get(ch, ch) for ch in text)


def generate_account(product: Product) -> GeneratedAccount:
    """Generate a fresh fake account matching the product limit."""
    use_female = random.random() < 0.5
    if use_female:
        first = random.choice(_FEMALE_FIRST_NAMES)
        last = _female_surname(random.choice(_LAST_NAMES_MALE))
    else:
        first = random.choice(_MALE_FIRST_NAMES)
        last = random.choice(_LAST_NAMES_MALE)

    if product.category == "yandex_split":
        login = f"split{_translit(last)}_{random.randint(1, 9)}@yandex.ru"
    elif product.category == "wb":
        login = f"wb_{_translit(first)}_{random.randint(1, 9)}@mail.ru"
    else:
        login = f"user_{_translit(last)}_{random.randint(10, 99)}@mail.ru"

    password = _password(random.randint(8, 10))

    return GeneratedAccount(
        first_name=first,
        last_name=last,
        login=login,
        password=password,
        balance=product.limit_rub,
        category=product.category,
    )
