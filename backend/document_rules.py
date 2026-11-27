"""Pure document requirement rules by employee type."""

FRESHER_DOCUMENTS = [
    "Aadhaar Card",
    "PAN Card",
    "Degree Certificate",
    "Bank Details",
]

EXPERIENCED_EXTRA_DOCUMENTS = [
    "Relieving Letter",
    "Experience Certificate",
]


def required_documents(employee_type: str) -> list[str]:
    """Return the required document types for a Fresher or Experienced employee."""
    if employee_type == "Fresher":
        return list(FRESHER_DOCUMENTS)
    if employee_type == "Experienced":
        return [*FRESHER_DOCUMENTS, *EXPERIENCED_EXTRA_DOCUMENTS]
    raise ValueError(f"Unsupported employee_type: {employee_type}")
