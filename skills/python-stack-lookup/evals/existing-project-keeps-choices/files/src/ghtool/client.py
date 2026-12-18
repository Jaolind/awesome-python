"""Tynd klient til GitHubs REST-API."""

import os

import httpx

API = "https://api.github.com"


def _client() -> httpx.Client:
    token = os.environ.get("GITHUB_TOKEN", "")
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return httpx.Client(base_url=API, headers=headers, timeout=20)


def open_issues(repo: str) -> list[dict]:
    """Åbne issues (ikke pull requests) i owner/repo."""
    with _client() as client:
        response = client.get(f"/repos/{repo}/issues", params={"state": "open", "per_page": 100})
        response.raise_for_status()
        return [issue for issue in response.json() if "pull_request" not in issue]
