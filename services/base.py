from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass
class ServiceResult:
    success: bool
    data: Any = None
    error: Optional[str] = None
    errors: Optional[Dict] = None

    @property
    def is_error(self):
        return not self.success

    @classmethod
    def ok(cls, data: Any = None):
        return cls(success=True, data=data)

    @classmethod
    def error(cls, message: str, errors: Optional[Dict] = None):
        return cls(success=False, error=message, errors=errors)


class BaseService:
    def __init__(self):
        self._errors = []

    def add_error(self, error: str, field: str = None):
        self._errors.append({'field': field, 'error': error})

    def clear_errors(self):
        self._errors = []

    @property
    def has_errors(self):
        return len(self._errors) > 0

    def to_result(self, data: Any = None):
        if self.has_errors:
            return ServiceResult.error(
                '; '.join([e['error'] for e in self._errors]),
                {'errors': self._errors}
            )
        return ServiceResult.ok(data)
