"""Application errors that map to safe client responses."""


class AppError(Exception):
    def __init__(self, message: str, status_code: int = 400, code: str = "bad_request") -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


class LLMError(AppError):
    def __init__(self, message: str, code: str = "llm_error") -> None:
        super().__init__(message, status_code=502, code=code)
