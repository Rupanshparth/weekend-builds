"""One model call per hail report comment: facts only, no free text."""
import time
from typing import Literal

from openai import OpenAI
from pydantic import BaseModel

from . import config

Damage = Literal["vehicle", "window", "roof_or_building", "crop_or_tree", "property_other", "unspecified"]


class Read(BaseModel):
    source: Literal["app_report", "social_or_public", "trained_or_official", "unknown"]
    damage: list[Damage]
    mostly_smaller: bool
    is_correction: bool


INSTRUCTIONS = """You read one comment from a US National Weather Service hail report and fill in facts. No sentences of your own.

source: app_report if it is an mPING app report; social_or_public if it came from social media, Facebook, a public call or relayed public report, or broadcast/media relaying the public; trained_or_official if from a trained spotter, emergency manager, law enforcement, fire, NWS staff, CoCoRaHS observer, a research team (e.g. ICECHIP), an extension office or a media partner; unknown if the comment doesn't say.
damage: every kind of damage the comment says hail caused: vehicle (cars, trucks, windshields, dents), window (house or building windows), roof_or_building, crop_or_tree, property_other (other property named, e.g. a camper or greenhouse property), unspecified ("hail damage" with nothing named). Empty if no damage is described. Phrases like "time of damage was based on radar" are boilerplate, not damage. Hail covering the ground or a road is not damage.
mostly_smaller: true only if the comment says most stones were smaller than the largest, or gives a size range (e.g. "nickel to quarter", "started small"); "up to X" alone is false.
is_correction: true if the comment corrects a previous report."""


def extract(client: OpenAI, comment: str) -> tuple[Read, dict, float]:
    last = None
    for attempt in range(3):
        start = time.monotonic()
        try:
            resp = client.responses.parse(model=config.MODEL, instructions=INSTRUCTIONS,
                                          input=[{"role": "user", "content": f"Comment: {comment}"}], text_format=Read)
            if resp.output_parsed is None:
                raise ValueError("no parsable output")
            return (resp.output_parsed, {"input_tokens": resp.usage.input_tokens,
                                         "output_tokens": resp.usage.output_tokens}, time.monotonic() - start)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"extract failed after 3 attempts: {last}")
