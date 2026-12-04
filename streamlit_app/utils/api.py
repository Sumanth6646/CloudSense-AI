import os

import requests


DEFAULT_API_URL = (
    "https://cloudsense-ai-backend.onrender.com"
)


def get_api_url():
    return os.getenv(
        "API_BASE_URL",
        DEFAULT_API_URL
    ).rstrip("/")


def check_backend_connection():
    try:
        response = requests.get(
            f"{get_api_url()}/health",
            timeout=60
        )

        response.raise_for_status()

        return {
            "connected": True,
            "data": response.json(),
            "message": "Backend connected successfully."
        }

    except requests.exceptions.RequestException as error:
        return {
            "connected": False,
            "data": None,
            "message": str(error)
        }


def upload_billing_file(file):
    response = requests.post(
        f"{get_api_url()}/api/billing/upload",
        files={
            "file": (
                file.name,
                file.getvalue(),
                file.type or "text/csv"
            )
        },
        timeout=120
    )

    response.raise_for_status()

    return response.json()


def post_json(endpoint, data):
    response = requests.post(
        f"{get_api_url()}{endpoint}",
        json=data,
        timeout=120
    )

    response.raise_for_status()

    return response.json()