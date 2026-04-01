import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from main import app, get_db, Base, ItemDB, UserDB

# Setup test DB
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    # Setup - run before each test
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    # Teardown - run after each test
    pass

@pytest.fixture
def admin_user():
    user_data = {"username": "admin1", "password": "password123", "role": "admin"}
    client.post("/register", json=user_data)
    response = client.post("/login", data={"username": "admin1", "password": "password123"})
    return response.json()["access_token"]

@pytest.fixture
def normal_user():
    user_data = {"username": "user1", "password": "password123", "role": "user"}
    client.post("/register", json=user_data)
    response = client.post("/login", data={"username": "user1", "password": "password123"})
    return response.json()["access_token"]

def test_register():
    response = client.post("/register", json={"username": "newuser", "password": "testpassword", "role": "user"})
    assert response.status_code == 200
    assert response.json()["username"] == "newuser"
    assert response.json()["role"] == "user"

def test_login():
    client.post("/register", json={"username": "logintester", "password": "testpassword", "role": "user"})
    response = client.post("/login", data={"username": "logintester", "password": "testpassword"})
    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"

def test_create_item_admin(admin_user):
    headers = {"Authorization": f"Bearer {admin_user}"}
    item_data = {"name": "Test Item", "description": "This is a test", "price": 100.0}
    response = client.post("/items/", json=item_data, headers=headers)
    assert response.status_code == 201
    assert response.json()["name"] == "Test Item"

def test_create_item_user_forbidden(normal_user):
    headers = {"Authorization": f"Bearer {normal_user}"}
    item_data = {"name": "Test Item 2", "description": "This is a test 2", "price": 200.0}
    response = client.post("/items/", json=item_data, headers=headers)
    assert response.status_code == 403

def test_read_items():
    response = client.get("/items/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_read_item(admin_user):
    headers = {"Authorization": f"Bearer {admin_user}"}
    item_data = {"name": "Read Item", "description": "Test", "price": 50.0}
    create_response = client.post("/items/", json=item_data, headers=headers)
    item_id = create_response.json()["id"]

    response = client.get(f"/items/{item_id}")
    assert response.status_code == 200
    assert response.json()["name"] == "Read Item"

def test_update_item_admin(admin_user):
    headers = {"Authorization": f"Bearer {admin_user}"}
    item_data = {"name": "Update Item", "description": "Test", "price": 50.0}
    create_response = client.post("/items/", json=item_data, headers=headers)
    item_id = create_response.json()["id"]

    update_data = {"name": "Updated Item", "description": "Updated Test", "price": 75.0}
    response = client.put(f"/items/{item_id}", json=update_data, headers=headers)
    assert response.status_code == 200
    assert response.json()["name"] == "Updated Item"

def test_update_item_user_forbidden(admin_user, normal_user):
    # Admin creates item
    admin_headers = {"Authorization": f"Bearer {admin_user}"}
    item_data = {"name": "Item To Update", "price": 10.0}
    create_response = client.post("/items/", json=item_data, headers=admin_headers)
    item_id = create_response.json()["id"]

    # Normal user tries to update
    user_headers = {"Authorization": f"Bearer {normal_user}"}
    update_data = {"name": "Hacked Item", "price": 100.0}
    response = client.put(f"/items/{item_id}", json=update_data, headers=user_headers)
    assert response.status_code == 403

def test_delete_item_admin(admin_user):
    headers = {"Authorization": f"Bearer {admin_user}"}
    item_data = {"name": "Delete Item", "price": 50.0}
    create_response = client.post("/items/", json=item_data, headers=headers)
    item_id = create_response.json()["id"]

    response = client.delete(f"/items/{item_id}", headers=headers)
    assert response.status_code == 204

def test_delete_item_user_forbidden(admin_user, normal_user):
    # Admin creates item
    admin_headers = {"Authorization": f"Bearer {admin_user}"}
    item_data = {"name": "Item To Delete", "price": 10.0}
    create_response = client.post("/items/", json=item_data, headers=admin_headers)
    item_id = create_response.json()["id"]

    # Normal user tries to delete
    user_headers = {"Authorization": f"Bearer {normal_user}"}
    response = client.delete(f"/items/{item_id}", headers=user_headers)
    assert response.status_code == 403
