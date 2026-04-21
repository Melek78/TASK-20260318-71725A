"""
Desensitization / masking helpers for sensitive data in API responses.
"""


def mask_phone(phone: str | None) -> str | None:
    """Mask phone: keep first 3 and last 4 digits. e.g. 138****1234"""
    if not phone or len(phone) < 7:
        return phone
    return phone[:3] + "*" * (len(phone) - 7) + phone[-4:]


def mask_id_number(id_number: str | None) -> str | None:
    """Mask ID number: keep first 3 and last 3. e.g. 110***456"""
    if not id_number or len(id_number) < 6:
        return id_number
    return id_number[:3] + "*" * (len(id_number) - 6) + id_number[-3:]


def mask_email(email: str | None) -> str | None:
    """Mask email: keep first 2 chars and domain. e.g. ab***@example.com"""
    if not email or "@" not in email:
        return email
    local, domain = email.split("@", 1)
    if len(local) <= 2:
        masked_local = local + "***"
    else:
        masked_local = local[:2] + "***"
    return f"{masked_local}@{domain}"


def mask_name(name: str | None) -> str | None:
    """Mask name: keep first character. e.g. 张** or J**"""
    if not name or len(name) < 1:
        return name
    return name[0] + "*" * (len(name) - 1)


FIELD_MASKERS = {
    "phone": mask_phone,
    "id_number": mask_id_number,
    "email": mask_email,
    "contact": mask_phone,
    "patient_name": mask_name,
}


def apply_desensitization(data: dict, fields: list[str] | None = None) -> dict:
    """Apply masking to a dict based on field names matching known sensitive patterns."""
    result = data.copy()
    target_fields = fields or list(FIELD_MASKERS.keys())
    for field in target_fields:
        if field in result and result[field] is not None:
            masker = FIELD_MASKERS.get(field)
            if masker:
                result[field] = masker(result[field])
    return result
