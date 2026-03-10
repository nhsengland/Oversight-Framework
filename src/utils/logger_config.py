import logging
import logging.handlers
import sys

# Type hinting
from typing import Optional, Type
from types import TracebackType


def addLoggingLevel(levelName, levelNum, methodName=None):
    """
    Adds a new logging level to the `logging` module and the
    currently configured logging class.

    Parameters
    ----------
    levelName : str
        Name of the new logging level.
    levelNum : int
        Numeric value of the new logging level.
    methodName : str, optional
        Convenience method name for the logging level.
        If not specified, `levelName.lower()` is used.

    Raises
    ------
    AttributeError
        If `levelName` or `methodName` is already an attribute in
        the `logging` module or logger class.

    Examples
    --------
    >>> addLoggingLevel("PIPELINE", logging.CRITICAL + 5)
    >>> logger = logging.getLogger()
    >>> logger.setLevel("PIPELINE")
    >>> logger.pipeline("logging message")
    ... # to use a custom logger name, e.g., logger.pipeline_log("logging message")
    >>> addLoggingLevel("PIPELINE", logging.CRITICAL + 5, "pipeline_log")


    Notes
    -----
    This function adds a new logging level to the `logging` module.
    It creates an attribute `levelName` in the `logging` module with the value
    `levelNum`. Additionally, if `methodName` is provided, it creates a
    convenience method for the `logging` module and the logger class.

    See https://docs.python.org/3/library/logging.html#levels for details of default
    logging levels and their numeric values to help when setting your custom level.

    When setting your logging level, everything at and above that level will be
    outputted e.g. logger.setLevel("DEBUG") will output everything at DEBUG, INFO,
    WARNING, ERROR and CRITICAL level.

    So if you wanted a custom level that only outputted messages at that level, you would
    set your custom level to be greater than logging.CRITICAL (see example above).

    References
    ----------
    This function was adapted from the Stack Overflow post
    https://stackoverflow.com/a/35804945/1691778
    which was inspired by the answers to Stack Overflow post
    http://stackoverflow.com/q/2183233/2988730, especially
    http://stackoverflow.com/a/13638084/2988730

    """
    if not methodName:
        methodName = levelName.lower()

    if hasattr(logging, levelName):
        raise AttributeError('{} already defined in logging module'.format(levelName))
    if hasattr(logging, methodName):
        raise AttributeError('{} already defined in logging module'.format(methodName))
    if hasattr(logging.getLoggerClass(), methodName):
        raise AttributeError('{} already defined in logger class'.format(methodName))

    def logForLevel(self, message, *args, **kwargs):
        if self.isEnabledFor(levelNum):
            self._log(levelNum, message, args, **kwargs)

    def logToRoot(message, *args, **kwargs):
        logging.log(levelNum, message, *args, **kwargs)

    logging.addLevelName(levelNum, levelName)
    setattr(logging, levelName, levelNum)
    setattr(logging.getLoggerClass(), methodName, logForLevel)
    setattr(logging, methodName, logToRoot)


def setup_logger(
    console_log_level: int = logging.INFO,
    file_name: Optional[str] = None,
    file_log_level: int = logging.DEBUG,
    catch_errors: bool = True,
) -> logging.Logger:
    """
    Create instance of a logger

    Parameters
    ----------
    console_log_level : int (using logging. reference)
        The level of log to output to the console.
        Default is logging.INFO.
    file_name : str
        The name/path to the output logs, without a file extension.
        Default is None (no log file will be created).
    file_log_level : int (using logging. reference)
        The level of log to output to the file.
        Default is logging.DEBUG.
    catch_errors : bool
        Replace python standard sys.excepthook with a new exception
        handler that sends them to the log.
        Default is True.

    Returns
    -------
    logging.Logger
        A logging object.
    """
    # Send warnings from warnings.warn to the log
    logging.captureWarnings(True)

    # Format and extended format to use in logger output
    basic_format = "[%(asctime)s - %(module)s:%(funcName)s - %(levelname)s] :: %(message)s"
    # Currently extended formats are all equal, but could add additional info if needed
    file_format = basic_format

    # Setup basic logger and set minimum logging level to capture
    logger = logging.getLogger()
    logger.setLevel(min(console_log_level, file_log_level))

    # Setup logging to console
    console_hdlr = logging.StreamHandler(sys.stdout)
    formatter = logging.Formatter(basic_format)
    console_hdlr.setFormatter(formatter)
    console_hdlr.setLevel(console_log_level)
    logger.addHandler(console_hdlr)

    # If passed a filename, setup file logs
    if file_name:
        log_hdlr = logging.FileHandler(file_name)
        formatter = logging.Formatter(file_format)
        log_hdlr.setFormatter(formatter)
        log_hdlr.setLevel(file_log_level)
        logger.addHandler(log_hdlr)

    if catch_errors:
        # Replaces excepthook with our own exception handler
        sys.excepthook = handle_exception
    return logger


def handle_exception(
    exc_type: Type[BaseException],
    exc_value: BaseException,
    exc_traceback: TracebackType,
) -> None:
    """
    Sends uncaught exceptions to the log.

    If the exception is a `KeyboardInterrupt`, the program will exit gracefully
    without logging the exception. For all other uncaught exceptions, an error
    message with the exception details will be logged.

    Parameters
    ----------
    exc_type : Type[BaseException]
        The exception class.
    exc_value : BaseException
        The exception instance.
    exc_traceback : TracebackType
        The traceback object associated with the exception.

    Returns
    -------
    None

    """
    # Allow ending program using Ctrl + C
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return

    logger = logging.getLogger()

    logger.error("Uncaught exception", exc_info=(exc_type, exc_value, exc_traceback))


def clean_up_handlers(logger: logging.Logger):
    """
    Removes and closes handlers of the specified logger to avoid repeated output.

    This function iterates over all handlers associated with the logger and removes them,
    ensuring that no handlers are left attached to the logger after they are closed.

    Parameters
    ----------
    logger : logging.Logger
        The logger instance whose handlers need to be cleaned up.

    Returns
    -------
    None

    """
    handlers = logger.handlers[:]
    for handler in handlers:
        handler.close()
        logger.removeHandler(handler)
