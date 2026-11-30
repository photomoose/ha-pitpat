"""Tests for the dog's profile photo."""

import logging
from http import HTTPStatus

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.ha_pitpat.api import image_type
from custom_components.ha_pitpat.const import API_BASE_URL
from custom_components.ha_pitpat.coordinator import NO_PHOTO_ID

from .conftest import DOG, DOG_ID, USER_ID
from .test_init import _entry, _mock_endpoints, _monitor, _tick

PHOTO_ID = "5b7f3c1e-2d4a-4e8b-9c6d-0a1b2c3d4e5f"
NEW_PHOTO_ID = "9e8d7c6b-5a49-4382-a1b0-c9d8e7f6a5b4"
PNG = b"\x89PNG\r\n\x1a\n" + b"png data"
JPEG = b"\xff\xd8\xff\xe0" + b"jpeg data"


def _photo_url(photo_id: str) -> str:
    return f"{API_BASE_URL}/api/Users/{USER_ID}/Dogs/{DOG_ID}/Photos/{photo_id}"


def _photo_calls(aioclient_mock: AiohttpClientMocker) -> int:
    return sum("/Photos/" in call[1].path for call in aioclient_mock.mock_calls)


def _mock_with_photo(
    aioclient_mock: AiohttpClientMocker,
    monkeypatch: pytest.MonkeyPatch,
    photo_id: str | None,
    **photo: object,
) -> None:
    monkeypatch.setitem(DOG, "ProfilePhotoId", photo_id)
    _mock_endpoints(aioclient_mock, _monitor(0))
    if photo_id:
        aioclient_mock.get(_photo_url(photo_id), **photo)


async def _setup(hass: HomeAssistant) -> None:
    entry = _entry(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_photo_on_image_entity_and_tracker(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    monkeypatch: pytest.MonkeyPatch,
    hass_client,
    hass_client_no_auth,
) -> None:
    # PitPat labels PNG photos as JPEG.
    _mock_with_photo(
        aioclient_mock,
        monkeypatch,
        PHOTO_ID,
        content=PNG,
        headers={"Content-Type": "image/jpeg"},
    )
    await _setup(hass)

    image = hass.states.get("image.rex_photo")
    assert image.state != STATE_UNKNOWN
    resp = await (await hass_client()).get("/api/image_proxy/image.rex_photo")
    assert resp.status == HTTPStatus.OK
    assert resp.content_type == "image/png"
    assert await resp.read() == PNG

    picture = hass.states.get("device_tracker.rex").attributes["entity_picture"]
    assert picture == f"/api/ha_pitpat/photo/{DOG_ID}/{PHOTO_ID}"
    # Served without signing in, like photos of people.
    client = await hass_client_no_auth()
    resp = await client.get(picture)
    assert resp.status == HTTPStatus.OK
    assert resp.content_type == "image/png"
    assert await resp.read() == PNG

    # Only photos already downloaded are served.
    for path in (
        f"/api/ha_pitpat/photo/{DOG_ID}/{NEW_PHOTO_ID}",
        f"/api/ha_pitpat/photo/other-dog/{PHOTO_ID}",
    ):
        assert (await client.get(path)).status == HTTPStatus.NOT_FOUND
    assert _photo_calls(aioclient_mock) == 1


async def test_photo_downloaded_only_when_it_changes(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    monkeypatch: pytest.MonkeyPatch,
    freezer: FrozenDateTimeFactory,
    hass_client_no_auth,
) -> None:
    freezer.move_to("2026-11-16T18:15:00+00:00")
    _mock_with_photo(aioclient_mock, monkeypatch, PHOTO_ID, content=PNG)
    await _setup(hass)
    first_state = hass.states.get("image.rex_photo").state

    # A full update with the same photo doesn't download it again.
    _mock_with_photo(aioclient_mock, monkeypatch, PHOTO_ID, content=PNG)
    await _tick(hass, freezer, 3600)
    assert _photo_calls(aioclient_mock) == 0
    assert hass.states.get("image.rex_photo").state == first_state

    # A new photo in the app is downloaded and replaces the old one.
    _mock_with_photo(aioclient_mock, monkeypatch, NEW_PHOTO_ID, content=JPEG)
    await _tick(hass, freezer, 3600)
    assert _photo_calls(aioclient_mock) == 1
    assert hass.states.get("image.rex_photo").state != first_state
    picture = hass.states.get("device_tracker.rex").attributes["entity_picture"]
    assert picture.endswith(NEW_PHOTO_ID)
    client = await hass_client_no_auth()
    assert await (await client.get(picture)).read() == JPEG
    old = f"/api/ha_pitpat/photo/{DOG_ID}/{PHOTO_ID}"
    assert (await client.get(old)).status == HTTPStatus.NOT_FOUND


async def test_failed_photo_download_keeps_previous_and_retries(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    monkeypatch: pytest.MonkeyPatch,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to("2026-11-16T18:15:00+00:00")
    _mock_with_photo(aioclient_mock, monkeypatch, PHOTO_ID, content=PNG)
    await _setup(hass)

    _mock_with_photo(aioclient_mock, monkeypatch, NEW_PHOTO_ID, status=500)
    await _tick(hass, freezer, 3600)
    picture = hass.states.get("device_tracker.rex").attributes["entity_picture"]
    assert picture.endswith(PHOTO_ID)

    _mock_with_photo(aioclient_mock, monkeypatch, NEW_PHOTO_ID, content=JPEG)
    await _tick(hass, freezer, 3600)
    assert _photo_calls(aioclient_mock) == 1
    picture = hass.states.get("device_tracker.rex").attributes["entity_picture"]
    assert picture.endswith(NEW_PHOTO_ID)


@pytest.mark.parametrize(
    ("photo_id", "photo"),
    [
        (None, {}),
        (NO_PHOTO_ID, {}),
        (PHOTO_ID, {"status": 500}),
        (PHOTO_ID, {"text": "<html>", "headers": {"Content-Type": "text/html"}}),
    ],
)
async def test_no_photo(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    monkeypatch: pytest.MonkeyPatch,
    hass_client,
    photo_id: str | None,
    photo: dict,
) -> None:
    _mock_with_photo(aioclient_mock, monkeypatch, photo_id, **photo)
    await _setup(hass)

    assert hass.states.get("image.rex_photo").state == STATE_UNKNOWN
    assert "entity_picture" not in hass.states.get("device_tracker.rex").attributes
    assert hass.states.get("sensor.rex_weight").state == "12.5"
    resp = await (await hass_client()).get("/api/image_proxy/image.rex_photo")
    assert resp.status != HTTPStatus.OK


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        (PNG, "image/png"),
        (JPEG, "image/jpeg"),
        (b"GIF89a...", "image/gif"),
        (b"RIFF\x00\x00\x00\x00WEBPVP8 ", "image/webp"),
        (b"<html>", None),
        (b"", None),
    ],
)
def test_image_type(content: bytes, expected: str | None) -> None:
    assert image_type(content) == expected


async def test_photo_failure_logs_status_without_secrets(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG, logger="custom_components.ha_pitpat")
    _mock_with_photo(aioclient_mock, monkeypatch, PHOTO_ID, status=503)
    await _setup(hass)

    message = next(
        r.getMessage() for r in caplog.records if "Could not fetch photo" in r.message
    )
    assert "ClientResponseError 503" in message
    assert "/Photos/<photo id>" in message
    # Neither the photo ID (which keeps its address private) nor the token.
    assert PHOTO_ID not in caplog.text
    assert "Bearer" not in caplog.text
    assert "access" not in message
