# RealPhotos Project

This project is a Django web application with a REST API, designed for managing photos. It leverages Django REST Framework for API functionalities and includes features for image processing or analysis, utilizing libraries like Pillow, timm, torch, torchvision, and transformers. Asynchronous tasks are handled efficiently with Celery and Redis. The integration with OpenAI suggests advanced AI/ML capabilities within the application. The project uses Pytest for robust testing.

## Getting Started (Backend)

Follow these instructions to set up and run the backend of the project locally.

### Prerequisites

*   Python 3.9+
*   `pip` (Python package installer)
*   Docker (for running Redis)

### Local Setup

1.  **Clone the repository** (if you haven't already):
    ```bash
    git clone <repository_url>
    cd RealPhotos-2
    ```

2.  **Create a Virtual Environment** (recommended):
    ```bash
    python -m venv .venv
    ```

3.  **Activate the Virtual Environment**:
    *   **On Windows**:
        ```bash
        .venv\Scripts\activate
        ```
    *   **On macOS/Linux**:
        ```bash
        source .venv/bin/activate
        ```

4.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

5.  **Apply database migrations**:
    ```bash
    python manage.py makemigrations
    python manage.py migrate
    ```

6.  **Create a superuser** (optional admin access):
    ```bash
    python manage.py createsuperuser
    ```

7.  **Start the Django development server** (Backend API: http://127.0.0.1:8000/):
    ```bash
    python manage.py runserver
    ```

8.  **Start Redis and Celery worker for async tasks (verification)**:
    *   Run Redis using Docker:
        ```bash
        docker run -d -p 6379:6379 --name redis redis:7
        ```
    *   Start Celery worker:
        ```bash
        celery -A RealPhotos worker -l info --pool=solo
        ```

---

**Note**: This documentation is based on an analysis of the project's file structure and `requirements.txt`, combined with provided instructions. Specific configurations might need to be adjusted based on the actual content of `RealPhotos/settings.py` and any `.env` files.