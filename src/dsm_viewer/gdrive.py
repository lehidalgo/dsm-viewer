"""Google Drive client using Application Default Credentials (ADC).

Usage:
    1. Run once: gcloud auth application-default login --scopes=https://www.googleapis.com/auth/drive.readonly
    2. Configure folder ID in config.yaml
    3. Client auto-discovers credentials from ~/.config/gcloud/
"""

from __future__ import annotations

import io
import json
import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from google.auth import default
from google.auth.exceptions import DefaultCredentialsError
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

if TYPE_CHECKING:
    from google.auth.credentials import Credentials
    from googleapiclient._apis.drive.v3 import DriveResource

logger = logging.getLogger(__name__)

DRIVE_SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]

# Pagination settings for Drive API
FOLDER_LIST_PAGE_SIZE = 100  # Folders per request (smaller for responsiveness)
FILE_LIST_PAGE_SIZE = 1000  # Files per request (larger for efficiency)


@dataclass
class DriveFile:
    """Represents a file in Google Drive."""

    id: str
    name: str
    mime_type: str
    modified_time: str | None = None
    size: int | None = None


@dataclass
class DriveFolder:
    """Represents a folder in Google Drive."""

    id: str
    name: str
    modified_time: str | None = None


class GoogleDriveClient:
    """Client for reading files from Google Drive using ADC.

    Uses Application Default Credentials for authentication:
    - Local dev: `gcloud auth application-default login`
    - GCP: Attached service account
    - CI/CD: GOOGLE_APPLICATION_CREDENTIALS env var
    """

    def __init__(self) -> None:
        """Initialize client - credentials loaded lazily via ADC."""
        self._credentials: Credentials | None = None
        self._service: DriveResource | None = None

    @property
    def credentials(self) -> Credentials:
        """Get or create credentials using ADC."""
        if self._credentials is None:
            self._credentials, _ = default(scopes=DRIVE_SCOPES)
        return self._credentials

    @property
    def service(self) -> DriveResource:
        """Get or create Drive API service."""
        if self._service is None:
            self._service = build("drive", "v3", credentials=self.credentials)
        return self._service

    def list_folders(self, parent_id: str = "root") -> list[DriveFolder]:
        """List folders in Drive or within a parent folder.

        Args:
            parent_id: Parent folder ID. Defaults to "root".

        Returns:
            List of DriveFolder objects.
        """
        query = f"'{parent_id}' in parents and mimeType='application/vnd.google-apps.folder' and trashed=false"

        results = (
            self.service.files()
            .list(
                q=query,
                fields="files(id, name, modifiedTime)",
                orderBy="modifiedTime desc",
                pageSize=FOLDER_LIST_PAGE_SIZE,
            )
            .execute()
        )

        return [
            DriveFolder(
                id=f["id"],
                name=f["name"],
                modified_time=f.get("modifiedTime"),
            )
            for f in results.get("files", [])
        ]

    def list_files(
        self,
        folder_id: str,
        mime_types: list[str] | None = None,
    ) -> list[DriveFile]:
        """List files in a folder.

        Args:
            folder_id: Folder ID to list files from.
            mime_types: Optional list of MIME types to filter by.

        Returns:
            List of DriveFile objects.
        """
        query = f"'{folder_id}' in parents and trashed=false"
        if mime_types:
            type_filter = " or ".join(f"mimeType='{mt}'" for mt in mime_types)
            query += f" and ({type_filter})"

        results = (
            self.service.files()
            .list(
                q=query,
                fields="files(id, name, mimeType, modifiedTime, size)",
                orderBy="name",
                pageSize=FILE_LIST_PAGE_SIZE,
            )
            .execute()
        )

        return [
            DriveFile(
                id=f["id"],
                name=f["name"],
                mime_type=f["mimeType"],
                modified_time=f.get("modifiedTime"),
                size=int(f["size"]) if f.get("size") else None,
            )
            for f in results.get("files", [])
        ]

    def download_file(self, file_id: str) -> bytes:
        """Download file contents.

        Args:
            file_id: ID of the file to download.

        Returns:
            File contents as bytes.
        """
        request = self.service.files().get_media(fileId=file_id)
        buffer = io.BytesIO()
        downloader = MediaIoBaseDownload(buffer, request)

        done = False
        while not done:
            _, done = downloader.next_chunk()

        buffer.seek(0)
        return buffer.read()

    def download_text(self, file_id: str, encoding: str = "utf-8") -> str:
        """Download file and decode as text.

        Args:
            file_id: ID of the file to download.
            encoding: Text encoding (default: utf-8).

        Returns:
            File contents as string.
        """
        return self.download_file(file_id).decode(encoding)

    def download_json(self, file_id: str) -> dict[str, Any]:
        """Download and parse a JSON file.

        Args:
            file_id: ID of the JSON file.

        Returns:
            Parsed JSON as dictionary.
        """
        content = self.download_text(file_id)
        return json.loads(content)

    def get_folder_info(self, folder_id: str) -> DriveFolder | None:
        """Get folder metadata.

        Args:
            folder_id: Folder ID.

        Returns:
            DriveFolder object or None if not found.
        """
        try:
            result = (
                self.service.files()
                .get(fileId=folder_id, fields="id, name, modifiedTime")
                .execute()
            )
            return DriveFolder(
                id=result["id"],
                name=result["name"],
                modified_time=result.get("modifiedTime"),
            )
        except Exception as e:
            logger.warning("Failed to get folder info for %s: %s", folder_id, e)
            return None

    def list_projects(self, root_folder_id: str) -> list[dict[str, Any]]:
        """List DSM projects (top-level folders).

        Args:
            root_folder_id: ID of the root folder containing projects.

        Returns:
            List of project metadata dictionaries.
        """
        folders = self.list_folders(root_folder_id)
        projects = []

        for folder in folders:
            executions = self.list_folders(folder.id)
            projects.append(
                {
                    "name": folder.name,
                    "id": folder.id,
                    "modified_time": folder.modified_time,
                    "execution_count": len(executions),
                }
            )

        return projects

    def list_executions(self, project_folder_id: str) -> list[dict[str, Any]]:
        """List execution folders within a project.

        Args:
            project_folder_id: ID of the project folder.

        Returns:
            List of execution metadata dictionaries.
        """
        folders = self.list_folders(project_folder_id)
        executions = []

        for folder in folders:
            files = self.list_files(folder.id)
            executions.append(
                {
                    "name": folder.name,
                    "id": folder.id,
                    "modified_time": folder.modified_time,
                    "file_count": len(files),
                }
            )

        return executions


def check_adc_configured() -> bool:
    """Check if Application Default Credentials are configured.

    Returns:
        True if ADC credentials are available.
    """
    try:
        default(scopes=DRIVE_SCOPES)
        return True
    except DefaultCredentialsError:
        return False


def get_adc_setup_instructions() -> str:
    """Get instructions for setting up ADC.

    Returns:
        Setup instructions as string.
    """
    return """
To access Google Drive, set up Application Default Credentials:

1. Install Google Cloud CLI: https://cloud.google.com/sdk/docs/install

2. Run authentication:
   gcloud auth application-default login \\
     --scopes=https://www.googleapis.com/auth/drive.readonly

3. Sign in with your Google account in the browser

4. Restart dsm-viewer

Your credentials will be stored in:
  ~/.config/gcloud/application_default_credentials.json
""".strip()


def run_adc_login() -> bool:
    """Run gcloud auth application-default login to set up ADC.

    Opens a browser for Google authentication.

    Returns:
        True if authentication succeeded, False otherwise.
    """
    import shutil
    import subprocess

    # Check if gcloud is installed
    gcloud_path = shutil.which("gcloud")
    if not gcloud_path:
        logger.error(
            "gcloud CLI not found. Install from: https://cloud.google.com/sdk/docs/install"
        )
        return False

    # Build the gcloud auth command
    cmd = [
        gcloud_path,
        "auth",
        "application-default",
        "login",
        f"--scopes={','.join(DRIVE_SCOPES)}",
    ]

    logger.info("Opening browser for Google authentication...")
    try:
        result = subprocess.run(cmd, check=True)
        return result.returncode == 0
    except subprocess.CalledProcessError as e:
        logger.error("Authentication failed: %s", e)
        return False
    except FileNotFoundError:
        logger.error("gcloud command not found")
        return False


def ensure_adc_configured(auto_login: bool = True) -> bool:
    """Ensure ADC is configured, optionally running login if not.

    Args:
        auto_login: If True, automatically run gcloud auth if ADC not configured.

    Returns:
        True if ADC is configured (or was successfully configured).
    """
    if check_adc_configured():
        return True

    if not auto_login:
        return False

    print("Google Drive access requires authentication.")
    print("Opening browser for Google sign-in...")
    print("")

    if run_adc_login():
        # Verify it worked
        if check_adc_configured():
            print("\nAuthentication successful!")
            return True
        else:
            print("\nAuthentication completed but credentials not found.")
            return False
    else:
        print("\nAuthentication failed or was cancelled.")
        return False


if __name__ == "__main__":
    # Quick test
    logging.basicConfig(level=logging.INFO)

    if not check_adc_configured():
        print("ADC not configured!")
        print(get_adc_setup_instructions())
    else:
        print("ADC configured, testing connection...")
        client = GoogleDriveClient()
        folders = client.list_folders("root")
        print(f"Found {len(folders)} folders in root:")
        for f in folders[:10]:
            print(f"  - {f.name} ({f.id})")
