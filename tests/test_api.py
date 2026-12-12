import pytest
from fastapi.testclient import TestClient
from app.main import app, users, categories, records

client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_storage():
    users.clear()
    categories.clear()
    records.clear()
    yield


def test_user_crud():
    created = client.post("/user", json={"name": "Anton"})
    assert created.status_code == 201
    user_id = created.json()["id"]
    assert client.get("/users").json() == [{"id": user_id, "name": "Anton"}]
    assert client.get(f"/user/{user_id}").status_code == 200
    assert client.delete(f"/user/{user_id}").status_code == 204
    assert client.get(f"/user/{user_id}").status_code == 404


def test_category_crud():
    created = client.post("/category", json={"name": "Food"})
    assert created.status_code == 201
    category_id = created.json()["id"]
    assert client.get("/category").status_code == 200
    assert client.delete(f"/category/{category_id}").status_code == 204
    assert client.delete(f"/category/{category_id}").status_code == 404


def test_record_create_filter_get_delete():
    user_id = client.post("/user", json={"name": "Anton"}).json()["id"]
    category_id = client.post("/category", json={"name": "Food"}).json()["id"]
    created = client.post("/record", json={
        "user_id": user_id, "category_id": category_id, "amount": "125.50"
    })
    assert created.status_code == 201
    record = created.json()
    assert record["amount"] == "125.50"
    assert "T" in record["created_at"]
    assert client.get(f"/record/{record['id']}").status_code == 200
    assert len(client.get("/record", params={"user_id": user_id}).json()) == 1
    assert len(client.get("/record", params={"category_id": category_id}).json()) == 1
    assert len(client.get("/record", params={
        "user_id": user_id, "category_id": category_id
    }).json()) == 1
    assert client.delete(f"/record/{record['id']}").status_code == 204
    assert client.get(f"/record/{record['id']}").status_code == 404


def test_record_requires_filter():
    response = client.get("/record")
    assert response.status_code == 400
    assert response.json() == {
        "error": "invalid_request",
        "message": "At least one query parameter ('user_id' or 'category_id') is required for filtration",
    }


def test_record_rejects_unknown_relations():
    response = client.post("/record", json={
        "user_id": 999, "category_id": 999, "amount": "10.00"
    })
    assert response.status_code == 404


def test_deleting_parent_cascades_records():
    user_id = client.post("/user", json={"name": "Anton"}).json()["id"]
    category_id = client.post("/category", json={"name": "Food"}).json()["id"]
    record_id = client.post("/record", json={
        "user_id": user_id, "category_id": category_id, "amount": "10"
    }).json()["id"]
    assert client.delete(f"/user/{user_id}").status_code == 204
    assert client.get(f"/record/{record_id}").status_code == 404
