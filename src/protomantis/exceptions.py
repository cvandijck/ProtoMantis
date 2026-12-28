class CodedError(Exception):
    """An error that ends the console script with its own exit code."""

    exit_code: int = 1


class UnknownError(CodedError):
    """An error the application did not expect."""

    exit_code = 1


class InputFileError(CodedError):
    """A file given on the command line that can't be used."""

    exit_code = 2
