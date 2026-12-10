class StudioCheckError(Exception):
    """A content check failed. The model turns the code into a translated error."""

    def __init__(self, code, detail=None):
        super().__init__(code)
        self.code = code
        self.detail = detail
