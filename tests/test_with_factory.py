from app.models import Client, Parking
from tests.factories import ClientFactory, ParkingFactory


def test_create_client_with_factory(app, db):
    count_before = db.session.query(Client).count()
    client = ClientFactory()

    assert client.id is not None
    assert db.session.query(Client).count() == count_before + 1


def test_create_parking_with_factory(app, db):
    count_before = db.session.query(Parking).count()
    parking = ParkingFactory()

    assert parking.id is not None
    assert 0 <= parking.count_available_places <= parking.count_places
    assert db.session.query(Parking).count() == count_before + 1
