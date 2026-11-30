from app import create_app


def test_home_page_loads():
    app = create_app("testing")
    client = app.test_client()
    response = client.get("/")
    assert response.status_code == 200
    assert b"Student Performance Prediction" in response.data


def test_404_page():
    app = create_app("testing")
    response = app.test_client().get("/does-not-exist")
    assert response.status_code == 404
    assert b"Page not found" in response.data
