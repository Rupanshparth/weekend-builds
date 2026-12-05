"""One vision call per photo: transcribe the plate. The model never decodes or guesses."""
import base64
import time
from typing import Literal, Optional

from openai import OpenAI
from pydantic import BaseModel

from . import config


class Field(BaseModel):
    value: Optional[str]        # exactly as printed, null if not readable
    readable: Literal["clear", "partly", "no"]


class Plate(BaseModel):
    brand: Field
    model_number: Field
    serial_number: Field
    refrigerant: Field
    manufacture_date: Field  # only if a manufacture date is printed as a date (e.g. "APR 2014", "8/2014")


INSTRUCTIONS = """You read a photo of an air-conditioner or heat-pump data plate and transcribe four fields exactly as printed: brand name, model number, serial number, refrigerant, and a manufacture date ONLY if one is printed as a date (not decoded from the serial; value as printed, else null with readable "no").
For each field: readable = clear if every character is plainly visible; partly if some characters are covered, blurred or uncertain; no if the field is missing or covered. If readable is partly or no, value must be null. Never fill in or guess a character. Do not decode or interpret anything.
The photo may be a real plate or synthetic test data."""


def extract(client: OpenAI, image_bytes: bytes) -> tuple[Plate, dict, float]:
    url = "data:image/jpeg;base64," + base64.b64encode(image_bytes).decode()
    content = [{"type": "input_image", "detail": "high", "image_url": url},
               {"type": "input_text", "text": "Transcribe the plate."}]
    last = None
    for attempt in range(3):
        start = time.monotonic()
        try:
            resp = client.responses.parse(model=config.MODEL, instructions=INSTRUCTIONS,
                                          input=[{"role": "user", "content": content}], text_format=Plate)
            if resp.output_parsed is None:
                raise ValueError("no parsable output")
            return (resp.output_parsed, {"input_tokens": resp.usage.input_tokens,
                                         "output_tokens": resp.usage.output_tokens}, time.monotonic() - start)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"extract failed after 3 attempts: {last}")
