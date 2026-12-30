"""International phone parsing uses Google's libphonenumber metadata (Python port)."""


def normalize_phone(value: str) -> str:
    value = value.strip()
    if not value:
        return ''
    import phonenumbers
    if not value.startswith('+'):
        raise ValueError('Choose a country calling code or enter an international number.')
    try:
        number = phonenumbers.parse(value, None)
    except phonenumbers.NumberParseException:
        raise ValueError('Enter a valid international phone number.') from None
    if number.extension or not phonenumbers.is_valid_number(number):
        raise ValueError('Enter a valid international phone number without an extension.')
    return phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.E164)


def phone_regions():
    import phonenumbers
    return [{'code': code, 'dial': '+' + str(phonenumbers.country_code_for_region(code))}
            for code in sorted(phonenumbers.SUPPORTED_REGIONS)]
