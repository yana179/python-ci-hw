import pytest

from app.models import Client, ClientParking, Parking


@pytest.mark.parametrize("route", ["/clients", "/clients/1"])
def test_get_routes_status_200(client, route):
    response = client.get(route)
    assert response.status_code == 200


def test_create_client(client, db):
    payload = {
        "name": "Анна",
        "surname": "Смирнова",
        "credit_card": "9999-8888-7777-6666",
        "car_number": "Е777КХ99",
    }
    response = client.post("/clients", json=payload)
    assert response.status_code == 201
    assert response.json["id"] is not None
    assert db.session.query(Client).count() == 3


def test_create_parking(client, db):
    payload = {
        "address": "г. Санкт-Петербург, Невский пр., д. 1",
        "opened": True,
        "count_places": 20,
        "count_available_places": 20,
    }
    response = client.post("/parkings", json=payload)
    assert response.status_code == 201
    assert response.json["id"] is not None
    assert db.session.query(Parking).count() == 2


@pytest.mark.parking
def test_enter_parking(client, db):
    parking_before = db.session.get(Parking, 1)
    assert parking_before.opened is True
    places_before = parking_before.count_available_places

    response = client.post(
        "/client_parkings",
        json={"client_id": 2, "parking_id": 1},
    )
    assert response.status_code == 201

    parking_after = db.session.get(Parking, 1)
    assert parking_after.count_available_places == places_before - 1

    log = db.session.query(ClientParking).filter_by(client_id=2, parking_id=1).first()
    assert log is not None
    assert log.time_in is not None
    assert log.time_out is None


@pytest.mark.parking
def test_exit_parking(client, db):
    # Сначала фиксируем заезд клиента №2
    enter_resp = client.post(
        "/client_parkings",
        json={"client_id": 2, "parking_id": 1},
    )
    assert enter_resp.status_code == 201

    parking_before = db.session.get(Parking, 1)
    places_before = parking_before.count_available_places

    # Выполняем выезд клиента №2
    exit_resp = client.delete(
        "/client_parkings",
        json={"client_id": 2, "parking_id": 1},
    )
    assert exit_resp.status_code == 200

    parking_after = db.session.get(Parking, 1)
    assert parking_after.count_available_places == places_before + 1

    log = db.session.query(ClientParking).filter_by(client_id=2, parking_id=1).first()
    assert log.time_out is not None
    assert log.time_out >= log.time_in


@pytest.mark.parking
def test_exit_parking_no_card(client, db):
    # Дополнительный тест: выезд без карты должен вернуть ошибку 400
    client_no_card = Client(
        name="Олег",
        surname="Безкартов",
        credit_card=None,
        car_number="М001ММ77",
    )
    db.session.add(client_no_card)
    db.session.commit()

    client.post(
        "/client_parkings",
        json={"client_id": client_no_card.id, "parking_id": 1},
    )
    response = client.delete(
        "/client_parkings",
        json={"client_id": client_no_card.id, "parking_id": 1},
    )
    assert response.status_code == 400
