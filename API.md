# RealPhotos API Documentation

This document provides an overview of the REST API endpoints available in the RealPhotos project. The API is built using Django REST Framework and supports various operations related to photo management, user authentication, and verification.

## Base URL

The base URL for the API is `http://127.0.0.1:8000/api/` (when running the development server).

## Authentication

This API uses JWT (JSON Web Token) for authentication.

### 1. Obtain JWT Token

*   **Endpoint**: `/api/token/`
*   **Method**: `POST`
*   **Description**: Obtains an access and refresh token pair for a given user.
*   **Request Body**:
    ```json
    {
        "username": "your_username",
        "password": "your_password"
    }
    ```
*   **Response**:
    ```json
    {
        "refresh": "...",
        "access": "..."
    }
    ```

### 2. Refresh JWT Token

*   **Endpoint**: `/api/token/refresh/`
*   **Method**: `POST`
*   **Description**: Refreshes an expired access token using a valid refresh token.
*   **Request Body**:
    ```json
    {
        "refresh": "your_refresh_token"
    }
    ```
*   **Response**:
    ```json
    {
        "access": "..."
    }
    ```

### 3. Google JWT Login

*   **Endpoint**: `/api/token/google/`
*   **Method**: `POST`
*   **Description**: Authenticates a user using a Google JWT.
*   **Request Body**: (Details depend on `GoogleJWTLoginView` implementation, typically a Google ID token)
    ```json
    {
        "id_token": "your_google_id_token"
    }
    ```
*   **Response**: (Similar to token obtain, with access and refresh tokens)

## Photo Management

### 1. Upload Single Photo

*   **Endpoint**: `/api/photos/`
*   **Method**: `POST`
*   **Description**: Uploads a single photo.
*   **Authentication**: Required
*   **Request Body**: `multipart/form-data`
    *   `image`: The image file to upload.
    *   (Other fields as defined by `PhotoUploadView`)

### 2. Get/Update/Delete Photo Detail

*   **Endpoint**: `/api/photos/<uuid:id>/`
*   **Method**: `GET`, `PUT`, `PATCH`, `DELETE`
*   **Description**: Retrieves, updates, or deletes a specific photo by its UUID.
*   **Authentication**: Required

### 3. Upload Batch Photos

*   **Endpoint**: `/api/photos/batch/`
*   **Method**: `POST`
*   **Description**: Uploads multiple photos in a single request.
*   **Authentication**: Required
*   **Request Body**: `multipart/form-data` (typically an array of image files or a zip archive)

### 4. Create Photo Set

*   **Endpoint**: `/api/photo-sets/`
*   **Method**: `POST`
*   **Description**: Creates a new photo set.
*   **Authentication**: Required
*   **Request Body**: (Fields as defined by `PhotoSetUploadView`, e.g., `name`, `description`)

### 5. Get/Update/Delete Photo Set Detail

*   **Endpoint**: `/api/photo-sets/<uuid:id>/`
*   **Method**: `GET`, `PUT`, `PATCH`, `DELETE`
*   **Description**: Retrieves, updates, or deletes a specific photo set by its UUID.
*   **Authentication**: Required

## Verification

### 1. Upload Verification Data

*   **Endpoint**: `/api/verify/`
*   **Method**: `POST`
*   **Description**: Uploads data for verification purposes.
*   **Authentication**: Required
*   **Request Body**: (Fields as defined by `VerificationDataUploadView`)

### 2. Get Verification Data Detail

*   **Endpoint**: `/api/verify/<uuid:photo>/`
*   **Method**: `GET`
*   **Description**: Retrieves verification data associated with a specific photo UUID.
*   **Authentication**: Required

## External Photo Set Management (for external integrations)

These endpoints are likely used by external systems to manage photo sets.

### 1. Create External Photo Set

*   **Endpoint**: `/api/photoset/create/`
*   **Method**: `POST`
*   **Description**: Creates a new external photo set.
*   **Authentication**: Required (likely a different authentication mechanism or specific API key for external systems)

### 2. Get External Photo Set Detail

*   **Endpoint**: `/api/photoset/<uuid:pk>/`
*   **Method**: `GET`
*   **Description**: Retrieves details of an external photo set by its UUID.
*   **Authentication**: Required

### 3. Submit External Photo Set

*   **Endpoint**: `/api/photoset/<uuid:pk>/submit/`
*   **Method**: `POST`
*   **Description**: Submits an external photo set for processing or finalization.
*   **Authentication**: Required

### 4. Upload Images to External Photo Set

*   **Endpoint**: `/api/photoset/<uuid:pk>/upload/`
*   **Method**: `POST`
*   **Description**: Uploads images to an existing external photo set.
*   **Authentication**: Required
*   **Request Body**: `multipart/form-data` (image files)

### 5. Delete Photo from External Photo Set

*   **Endpoint**: `/api/photoset/<uuid:pk>/photos/<uuid:photo_id>/`
*   **Method**: `DELETE`
*   **Description**: Deletes a specific photo from an external photo set.
*   **Authentication**: Required

### 6. Clear All Photos from External Photo Set

*   **Endpoint**: `/api/photoset/<uuid:pk>/clear/`
*   **Method**: `DELETE`
*   **Description**: Clears all photos from an external photo set.
*   **Authentication**: Required

### 7. Verify External Photo Set

*   **Endpoint**: `/api/photoset/<uuid:pk>/verify/`
*   **Method**: `POST`
*   **Description**: Initiates a verification process for an external photo set.
*   **Authentication**: Required

### 8. Get External Photo

*   **Endpoint**: `/api/external-photo/<uuid:id>`
*   **Method**: `GET`
*   **Description**: Retrieves a specific external photo by its UUID.
*   **Authentication**: Required

## Accounts

*   **Endpoint**: `/api/accounts/`
*   **Method**: (Depends on `accounts.urls`)
*   **Description**: Includes URL patterns for user account management. You would need to inspect `accounts/urls.py` for specific endpoints.

---
**Note**: This documentation is generated based on the `RealPhotos/urls.py` file. The exact request/response bodies and error codes would require further inspection of the corresponding Django REST Framework views.