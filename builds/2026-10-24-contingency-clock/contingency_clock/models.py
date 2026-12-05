"""Schema the model fills in. It only reports what is printed on the page."""
from typing import Literal

from pydantic import BaseModel, Field

Event = Literal["earnest_money", "inspection", "financing", "appraisal",
                "title_review", "disclosure_review", "closing"]


class Clause(BaseModel):
    event: Event
    source: Literal["body", "addendum"]
    page: int = Field(description="1-based page number the clause is on")
    quote: str = Field(description="The clause sentence copied exactly as printed")
    number_digits: int | None = Field(description="The number as digits, e.g. 10 from 'ten (10)'. Null if none printed.")
    number_words: str | None = Field(description="The number as printed in words, lowercase, e.g. 'ten'. Null if none printed.")
    unit: Literal["calendar", "business", "unspecified", "not_applicable"] = Field(
        description="calendar or business ONLY if the clause says so. 'unspecified' if it just says 'days'. "
                    "'not_applicable' for a written-out date.")
    anchor: Literal["acceptance", "written_date", "other_event"]
    written_date: str | None = Field(description="YYYY-MM-DD if the clause gives a calendar date, else null")
    stated_time: str | None = Field(description="HH:MM (24h) if the clause states a time of day, else null")
    handwritten_edit: bool = Field(description="True if this clause has any handwriting, strike-through or initials on it")


class Extraction(BaseModel):
    acceptance_date: str | None = Field(description="Date of Acceptance as YYYY-MM-DD. Null if blank or unreadable.")
    acceptance_status: Literal["clear", "blank", "illegible"]
    acceptance_quote: str | None = Field(description="The line holding the Date of Acceptance, copied as printed")
    acceptance_page: int | None
    acceptance_altered: bool = Field(description="True if the Date of Acceptance is struck out, overwritten or has two dates")
    clauses: list[Clause]
