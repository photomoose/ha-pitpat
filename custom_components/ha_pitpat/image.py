"""The profile photo of PitPat dogs."""

from __future__ import annotations

from homeassistant.components.image import ImageEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import PitPatConfigEntry, PitPatCoordinator
from .entity import PitPatEntity, async_add_dog_entities

PHOTO = EntityDescription(key="photo", translation_key="photo")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PitPatConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the dog photo."""
    async_add_dog_entities(
        entry,
        async_add_entities,
        lambda coordinator, dog_id: [PitPatPhoto(coordinator, dog_id, PHOTO)],
    )


class PitPatPhoto(PitPatEntity, ImageEntity):
    """The dog's profile photo from the PitPat app."""

    def __init__(
        self,
        coordinator: PitPatCoordinator,
        dog_id: str,
        description: EntityDescription,
    ) -> None:
        PitPatEntity.__init__(self, coordinator, dog_id, description)
        ImageEntity.__init__(self, coordinator.hass)
        self._photo_id: str | None = None
        self._update_photo()

    @callback
    def _handle_coordinator_update(self) -> None:
        self._update_photo()
        super()._handle_coordinator_update()

    @callback
    def _update_photo(self) -> None:
        if self._dog_id not in self.coordinator.data:
            return
        photo = self.dog_data.photo
        photo_id = photo.photo_id if photo else None
        if photo_id == self._photo_id:
            return
        self._photo_id = photo_id
        # The state is when the photo last changed, which tells cards to reload.
        self._attr_image_last_updated = dt_util.utcnow() if photo else None
        if photo:
            self._attr_content_type = photo.content_type

    async def async_image(self) -> bytes | None:
        if self._dog_id not in self.coordinator.data:
            return None
        photo = self.dog_data.photo
        return photo.content if photo else None
