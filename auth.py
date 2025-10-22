"""
Authentication module for API access
"""

import requests
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)


class APIAuthenticator:
    """Handle JWT authentication for LocalLine API requests"""

    def __init__(self, base_url: str, username: str, password: str):
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password
        self.session = requests.Session()
        self._jwt_token = None

    def authenticate(self) -> bool:
        """
        Authenticate with the API using username/password to obtain JWT token
        Returns True if successful, False otherwise
        """
        try:
            # Prepare the authentication request
            token_url = f"{self.base_url}/token"

            headers = {
                "accept": "application/json",
                "Content-Type": "application/json",
                # "X-CSRFTOKEN": "96DnFW1xSnc40M8ONbzUaUeteG8yJKtn",
            }

            payload = {"username": self.username, "password": self.password}

            logger.info(f"Requesting token from {token_url}")

            # Make the authentication request
            response = requests.post(token_url, json=payload, headers=headers)

            if response.status_code == 200:
                token_data = response.json()
                self._jwt_token = token_data.get("access") or token_data.get("token")

                if self._jwt_token:
                    # Set up the session with JWT authentication
                    self.session.headers.update(
                        {
                            "Authorization": f"Bearer {self._jwt_token}",
                            "Content-Type": "application/json",
                            "Accept": "application/json",
                        }
                    )
                    logger.info("JWT authentication successful")
                    return True
                else:
                    logger.error("No JWT token received in response")
                    return False
            else:
                logger.error(
                    f"Authentication failed: {response.status_code} - {response.text}"
                )
                return False

        except Exception as e:
            logger.error(f"Authentication error: {str(e)}")
            return False

    def get_jwt_token(self) -> Optional[str]:
        """Get the current JWT token"""
        return self._jwt_token

    def is_authenticated(self) -> bool:
        """Check if we have a valid JWT token"""
        return self._jwt_token is not None

    def get_authenticated_session(self) -> requests.Session:
        """Get authenticated session for making API requests"""
        if not self.is_authenticated():
            raise ValueError("Not authenticated. Call authenticate() first.")
        return self.session

    def make_request(self, method: str, endpoint: str, **kwargs) -> requests.Response:
        """Make authenticated request to API"""
        if not self.is_authenticated():
            raise ValueError("Not authenticated. Call authenticate() first.")

        url = f"{self.base_url}/{endpoint.lstrip('/')}"

        try:
            response = self.session.request(method, url, **kwargs)
            response.raise_for_status()
            return response
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {str(e)}")
            raise
