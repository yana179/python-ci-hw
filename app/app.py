from datetime import datetime
from typing import Any, Dict

from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///parking.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)

    from .models import Client, ClientParking, Parking

    with app.app_context():
        db.create_all()

    def _get_data() -> Dict[str, Any]:
        if request.is_json:
            return request.get_json(silent=True) or {}
        return request.form.to_dict()

    @app.route("/clients", methods=["GET"])
    def get_clients():
        clients = db.session.query(Client).all()
        return jsonify([client.to_json() for client in clients]), 200

    @app.route("/clients/<int:client_id>", methods=["GET"])
    def get_client_by_id(client_id: int):
        client = db.session.get(Client, client_id)
        if not client:
            return jsonify({"error": "Клиент не найден"}), 404
        return jsonify(client.to_json()), 200

    @app.route("/clients", methods=["POST"])
    def create_client():
        data = _get_data()
        name = data.get("name")
        surname = data.get("surname")
        if not name or not surname:
            return jsonify({"error": "Поля name и surname обязательны"}), 400

        new_client = Client(
            name=name,
            surname=surname,
            credit_card=data.get("credit_card"),
            car_number=data.get("car_number"),
        )
        db.session.add(new_client)
        db.session.commit()
        return jsonify(new_client.to_json()), 201

    @app.route("/parkings", methods=["POST"])
    def create_parking():
        data = _get_data()
        address = data.get("address")
        count_places = data.get("count_places")
        if not address or count_places is None:
            return (
                jsonify({"error": "Поля address и count_places обязательны"}),
                400,
            )

        count_places = int(count_places)
        opened_val = data.get("opened", True)
        if isinstance(opened_val, str):
            opened = opened_val.lower() in ("true", "1", "yes")
        else:
            opened = bool(opened_val)

        count_available = int(data.get("count_available_places", count_places))

        new_parking = Parking(
            address=address,
            opened=opened,
            count_places=count_places,
            count_available_places=count_available,
        )
        db.session.add(new_parking)
        db.session.commit()
        return jsonify(new_parking.to_json()), 201

    @app.route("/client_parkings", methods=["POST"])
    def enter_parking():
        data = _get_data()
        client_id = data.get("client_id")
        parking_id = data.get("parking_id")
        if not client_id or not parking_id:
            return (
                jsonify({"error": "Передайте client_id и parking_id"}),
                400,
            )

        client = db.session.get(Client, int(client_id))
        parking = db.session.get(Parking, int(parking_id))
        if not client or not parking:
            return jsonify({"error": "Клиент или парковка не найдены"}), 404

        if not parking.opened:
            return jsonify({"error": "Парковка закрыта"}), 400

        if parking.count_available_places <= 0:
            return jsonify({"error": "Нет свободных мест"}), 400

        existing = (
            db.session.query(ClientParking)
            .filter_by(client_id=client.id, parking_id=parking.id)
            .first()
        )
        if existing:
            return jsonify({"error": "Запись уже существует"}), 400

        parking.count_available_places -= 1
        log = ClientParking(
            client_id=client.id,
            parking_id=parking.id,
            time_in=datetime.now(),
        )
        db.session.add(log)
        db.session.commit()
        return jsonify(log.to_json()), 201

    @app.route("/client_parkings", methods=["DELETE"])
    def exit_parking():
        data = _get_data()
        client_id = data.get("client_id")
        parking_id = data.get("parking_id")
        if not client_id or not parking_id:
            return (
                jsonify({"error": "Передайте client_id и parking_id"}),
                400,
            )

        client = db.session.get(Client, int(client_id))
        parking = db.session.get(Parking, int(parking_id))
        if not client or not parking:
            return jsonify({"error": "Клиент или парковка не найдены"}), 404

        if not client.credit_card:
            return jsonify({"error": "Не привязана карта для оплаты"}), 400

        log = (
            db.session.query(ClientParking)
            .filter_by(client_id=client.id, parking_id=parking.id)
            .first()
        )
        if not log:
            return jsonify({"error": "Запись о заезде не найдена"}), 404

        if log.time_out is not None:
            return jsonify({"error": "Клиент уже выехал"}), 400

        log.time_out = datetime.now()
        if parking.count_available_places < parking.count_places:
            parking.count_available_places += 1

        db.session.commit()
        return jsonify(log.to_json()), 200

    return app
