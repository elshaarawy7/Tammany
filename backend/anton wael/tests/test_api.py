import requests

BASE_URL = "https://tammany-production-2ddc4c48.up.railway.app"


def test_chat_status():
    response = requests.get(f"{BASE_URL}/api/v1/chat/status", timeout=15)
    assert response.status_code == 200
    print("Status response:", response.json())


if __name__ == "__main__":
    test_chat_status()
