"""
Example test file to verify test configuration.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    """Test the health check endpoint."""
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"


@pytest.mark.asyncio
async def test_root_endpoint(client: AsyncClient):
    """Test the root endpoint."""
    response = await client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "name" in data
    assert "version" in data
    assert data["status"] == "operational"


# Placeholder for auth tests
@pytest.mark.asyncio
async def test_register_user(client: AsyncClient, sample_user_data):
    """
    Test user registration.

    TODO: Implement once auth service is complete
    """
    response = await client.post("/api/v1/auth/register", json=sample_user_data)
    assert response.status_code == 201


# Placeholder for report tests
@pytest.mark.asyncio
async def test_list_reports(client: AsyncClient):
    """
    Test listing reports.

    TODO: Implement once report service is complete
    """
    response = await client.get("/api/v1/reports")
    assert response.status_code == 200
    assert response.json()["data"] == []
