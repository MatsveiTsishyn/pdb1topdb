

# Logger -----------------------------------------------------------------------
class Logger:
    """Minimalistic logger."""

    # Constructor --------------------------------------------------------------
    def __init__(
            self,
            verbose: bool,
        ):
        self.verbose = verbose
        self.warning_list: list[str] = []

    # Methods ------------------------------------------------------------------
    def log(self, log_str: str) -> None:
        """Log."""
        if self.verbose:
            print(log_str)

    def warning(self, log_str: str) -> None:
        """Memorize warning and log it."""
        warning_str = f"WARNING: {log_str}"
        self.warning_list.append(warning_str)
        if self.verbose:
            print(warning_str)

