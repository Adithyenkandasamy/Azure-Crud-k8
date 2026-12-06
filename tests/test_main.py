import pytest
from fastapi.testclient import TestClient

from app import main


@pytest.fixture(autouse=True)
def reset_store():
    main.items_db.clear()
    main.next_id = 1
    yield
    main.items_db.clear()
    main.next_id = 1


client = TestClient(main.app)


def test_health_check():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_crud_lifecycle():
    # Create
    create_res = client.post("/items", json={"name": "Widget", "description": "A basic widget"})
    assert create_res.status_code == 201
    created = create_res.json()
    assert created == {"id": 1, "name": "Widget", "description": "A basic widget"}

    # List
    list_res = client.get("/items")
    assert list_res.status_code == 200
    assert list_res.json() == [created]

    # Get by ID
    get_res = client.get("/items/1")
    assert get_res.status_code == 200
    assert get_res.json() == created

    # Update
    update_res = client.put("/items/1", json={"name": "Widget Pro", "description": "Updated"})
    assert update_res.status_code == 200
    assert update_res.json() == {"id": 1, "name": "Widget Pro", "description": "Updated"}

    # Delete
    delete_res = client.delete("/items/1")
    assert delete_res.status_code == 204

    # Verify deleted
    missing_res = client.get("/items/1")
    assert missing_res.status_code == 404


def test_not_found_errors():
    assert client.get("/items/999").status_code == 404
    assert client.put("/items/999", json={"name": "Missing"}).status_code == 404
    assert client.delete("/items/999").status_code == 404


def test_list_items_empty():
    res = client.get("/items")
    assert res.status_code == 200
    assert res.json() == []


def test_create_item_optional_description_and_incrementing_ids():
    first = client.post("/items", json={"name": "First"})
    second = client.post("/items", json={"name": "Second", "description": "Two"})

    assert first.status_code == 201
    assert first.json() == {"id": 1, "name": "First", "description": None}
    assert second.status_code == 201
    assert second.json() == {"id": 2, "name": "Second", "description": "Two"}


def test_validation_errors():
    assert client.post("/items", json={}).status_code == 422
    client.post("/items", json={"name": "Valid"})
    assert client.put("/items/1", json={}).status_code == 422
