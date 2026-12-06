"""Display-only masking of company and person names that appear in the 36 CFPB complaints.
Complaints are public CFPB data, but the demo should not put a real company next to an unchecked
allegation. Extraction and eval always use the original text."""
import re

NAMES = ["Law Offices of Robert A. Schuerger Co., L.P.A", "Robert A. Schuerger", "Bureaus Investment Group Portfolio, NO. 15, LLC",
         "https : //www.thebueaus.cpm/", "Portfolio Recovery Associates, LLC", "Portfolio Recovery Associates",
         "Portfolio Recovery Services", "Portfolio Recovery Solutions", "Receivable Performances Management",
         "Receivable Performance Management", "Receivable Performanc", "Monterey Collection services", "Sequium Asset Solution",
         "Credit Management LP", "KIMBALL TIREY ST. JOHN", "Kimball Tirey St John", "Jefferson Capitol llc", "SIMM Associates",
         "GE Money Bank", "Money Source", "Gold Acceptance", "LVNV Funding", "Lvnv funding", "Bank of America", "Wells Fargo",
         "Capital One", "Synchrony", "JC Penney", "Wayfair", "Way fair", "PayPal", "Pay Pal", "TransUnion", "Citi bank",
         "US bank", "Citi", "Amerihome", "Chase Bank", "CMRE", "ARS", "BOA", "United", "Ashley"]
_RX = re.compile("|".join(rf"\b{re.escape(n)}" for n in sorted(NAMES, key=len, reverse=True)), re.IGNORECASE)


def mask(text: str) -> str:
    return _RX.sub("[company]", text)
