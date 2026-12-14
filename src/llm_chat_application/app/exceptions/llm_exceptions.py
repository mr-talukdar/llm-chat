class LLMException(Exception):
    """Base Exception for the LLM"""


class LLMTruncationError(LLMException):
    """For When the LLM Stops due to reasons "Length"""


class LLMContentFilterError(LLMException):
    """When the llm stops because of content_filter"""


class LLMHttpError(LLMException):
    def __init__(self, status_code: int, message: str) -> None:
        self.status_code = status_code
        super().__init__(f"HTTP {status_code}: {message}")
