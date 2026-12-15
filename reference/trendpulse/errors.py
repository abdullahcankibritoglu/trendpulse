class DataQualityError(ValueError):
    """Raised when a source cannot produce a trustworthy Silver dataset."""


class SourceIntegrityError(DataQualityError):
    """Raised when a saved raw response no longer matches its recorded checksum."""
