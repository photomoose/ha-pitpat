"""Try the PitPat login flow outside Home Assistant.

Usage:
    PITPAT_EMAIL=you@example.com python scripts/try_login.py

Prompts for the password. Prints token metadata, never the tokens themselves.
"""

import asyncio
import getpass
import os
import sys
import time
from datetime import date, timedelta
import types
from pathlib import Path

# Register the package without running its __init__ (which needs Home Assistant).
_pkg = types.ModuleType("pitpat")
_pkg.__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components" / "ha_pitpat")]
sys.modules["pitpat"] = _pkg

import aiohttp  # noqa: E402

from pitpat.api import PitPatApiClient  # noqa: E402
from pitpat.auth import async_login, async_refresh  # noqa: E402


def _print_fields(obj: dict, indent: str, path: str = "") -> None:
    for key, value in obj.items():
        name = f"{path}{key}"
        if isinstance(value, dict):
            print(f"{indent}{name}: dict")
            _print_fields(value, indent, f"{name}.")
        else:
            shown = f" = {value!r}" if name == "Breed.Name" else ""
            null = " (null)" if value is None else ""
            print(f"{indent}{name}: {type(value).__name__}{null}{shown}")


async def main() -> None:
    email = os.environ.get("PITPAT_EMAIL") or input("Email: ")
    password = getpass.getpass("Password: ")

    async with (
        aiohttp.ClientSession() as login_session,
        aiohttp.ClientSession() as session,
    ):
        tokens = await async_login(login_session, session, email, password)
        print(f"Login OK: sub={tokens.subject}, expires in {tokens.expires_at - time.time():.0f}s")

        refreshed = await async_refresh(session, tokens.refresh_token)
        rotated = refreshed.refresh_token != tokens.refresh_token
        print(f"Refresh OK: refresh token rotated={rotated}")

        client = PitPatApiClient(session, refreshed)
        settings = await client.async_get_settings()
        print(f"Settings: UserId={settings.get('UserId')}, dogs={settings.get('UserDogTotal')}")

        dogs = await client.async_get_dogs(settings["UserId"])
        if "--dog-fields" in sys.argv:
            # Keys and types only (plus the breed name), so nothing personal is printed.
            for i, dog in enumerate(dogs, 1):
                print(f"Dog {i}:")
                _print_fields(dog, "  ")
            return

        if "--photo" in sys.argv:
            # Status, type and size only; the photo itself isn't saved.
            for i, dog in enumerate(dogs, 1):
                photo_id = dog.get("ProfilePhotoId")
                if not photo_id:
                    print(f"Dog {i}: no profile photo")
                    continue
                photo = await client.async_get_dog_photo(
                    settings["UserId"], dog["Id"], photo_id
                )
                print(
                    f"Dog {i}: photo OK, {photo.content_type}, "
                    f"{len(photo.content):,} bytes, starts {photo.content[:4].hex()}"
                )
            return

        for dog in dogs:
            monitor = dog.get("Monitor") or {}
            print(f"Dog: {dog['Name']} ({dog['Id']}), firmware={monitor.get('FirmwareVersion')}")
            status = await client.async_get_monitor(settings["UserId"], dog["Id"])
            battery = ((status or {}).get("BatteryInfo") or {}).get("Value") or {}
            print(f"  Monitor: battery={battery.get('BatteryLevelFraction')}")
            today = date.today()
            months = await client.async_get_activity(
                settings["UserId"], dog["Id"], today - timedelta(days=1), today
            )
            for day in (months[0].get("ActivityDays") or [])[:2] if months else []:
                print(f"  {day['Date'][:10]}: exercise={day['ExerciseMinutes']} min")


asyncio.run(main())
