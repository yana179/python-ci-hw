import random

import factory
import factory.fuzzy as fuzzy

from app.app import db
from app.models import Client, Parking


class ClientFactory(factory.alchemy.SQLAlchemyModelFactory):
    class Meta:
        model = Client
        sqlalchemy_session = db.session
        sqlalchemy_session_persistence = "commit"

    name = factory.Faker("first_name", locale="ru_RU")
    surname = factory.Faker("last_name", locale="ru_RU")
    credit_card = factory.LazyAttribute(
        lambda _: random.choice([None, "4276-1234-5678-9012"])
    )
    car_number = fuzzy.FuzzyText(length=6, prefix="А", suffix="77")


class ParkingFactory(factory.alchemy.SQLAlchemyModelFactory):
    class Meta:
        model = Parking
        sqlalchemy_session = db.session
        sqlalchemy_session_persistence = "commit"

    address = factory.Faker("address", locale="ru_RU")
    opened = fuzzy.FuzzyChoice([True, False])
    count_places = fuzzy.FuzzyInteger(10, 100)
    count_available_places = factory.LazyAttribute(
        lambda obj: random.randint(0, obj.count_places)
    )
