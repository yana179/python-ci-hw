from datetime import datetime, timedelta

import pytest

from app.app import create_app
from app.app import db as _db
from app.models import Client, ClientParking, Parking


@pytest.fixture
def app():
    _app = create_app()
    _app.config["TESTING"] = True
    _app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite://"

    with _app.app_context():
        _db.create_all()

        client_1 = Client(
            id=1,
            name="Иван",
            surname="Иванов",
            credit_card="1111-2222-3333-4444",
            car_number="А111АА77",
        )
        client_2 = Client(
            id=2,
            name="Петр",
            surname="Петров",
            credit_card="5555-6666-7777-8888",
            car_number="В222ВВ77",
        )
        parking = Parking(
            id=1,
            address="г. Москва, ул. Пушкина, д. 10",
            opened=True,
            count_places=10,
            count_available_places=9,
        )
        _db.session.add_all([client_1, client_2, parking])
        _db.session.commit()

        log = ClientParking(
            client_id=client_1.id,
            parking_id=parking.id,
            time_in=datetime.now() - timedelta(hours=2),
            time_out=datetime.now() - timedelta(hours=1),
        )
        _db.session.add(log)
        _db.session.commit()

        yield _app

        _db.session.close()
        _db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(app):
    with app.app_context():
        yield _db
