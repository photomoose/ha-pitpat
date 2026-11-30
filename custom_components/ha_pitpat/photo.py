"""Serves each dog's profile photo at an address that only changes with it.

Like the photos of people in Home Assistant, the address needs no sign-in, so
that it can be an entity picture; it is unguessable because it holds the
photo's random ID. Only photos already downloaded for a signed-in account are
served: a request never causes a call to PitPat.
"""

from __future__ import annotations

import hmac

from aiohttp import web
from homeassistant.components.http import KEY_HASS, HomeAssistantView
from homeassistant.core import HomeAssistant, callback

from .api import DogPhoto
from .const import DOMAIN

PHOTO_URL = f"/api/{DOMAIN}/photo/{{dog_id}}/{{photo_id}}"


def photo_url(dog_id: str, photo: DogPhoto) -> str:
    return PHOTO_URL.format(dog_id=dog_id, photo_id=photo.photo_id)


@callback
def async_register_photo_view(hass: HomeAssistant) -> None:
    """Register the view once, however many accounts are set up."""
    key = f"{DOMAIN}_photo_view"
    if key not in hass.data:
        hass.data[key] = True
        hass.http.register_view(PitPatPhotoView())


class PitPatPhotoView(HomeAssistantView):
    """Returns a dog's cached profile photo."""

    url = PHOTO_URL
    name = f"api:{DOMAIN}:photo"
    requires_auth = False

    async def get(
        self, request: web.Request, dog_id: str, photo_id: str
    ) -> web.Response:
        hass = request.app[KEY_HASS]
        for entry in hass.config_entries.async_loaded_entries(DOMAIN):
            dog_data = (entry.runtime_data.data or {}).get(dog_id)
            photo = dog_data.photo if dog_data else None
            if photo is not None and hmac.compare_digest(photo.photo_id, photo_id):
                return web.Response(
                    body=photo.content,
                    content_type=photo.content_type,
                    # The address changes with the photo.
                    headers={"Cache-Control": "private, max-age=86400"},
                )
        raise web.HTTPNotFound
