import logging
import os
from utils.load_save_functions import load_settings


class Logger:
    """
    Logger object, based on the standard python logging module.
    """
    def __init__(self, name: str, file_path: str):
        """
        Initialization.

        :param name: str, name of the logging file
        :param file_path: str, name of the file path
        """
        os.environ["NUMEXPR_MAX_THREADS"] = (
            "8"  # set the number of threads for numexpr (avoid logger warning)
        )
        self.settings = load_settings()
        self.name = name
        self.file_path = file_path
        print(self.file_path)
        print(os.path.dirname(self.file_path))
        if not os.path.exists(self.file_path):
            os.makedirs(self.file_path)

        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.INFO)

        # Check if the logger already has handlers to avoid duplicate logs
        if not self.logger.handlers:
            # Create file handler
            file_handler = logging.FileHandler(f"{self.file_path}/{self.name}.log")
            file_handler.setLevel(logging.INFO)

            # Create stream handler
            stream_handler = logging.StreamHandler()
            stream_handler.setLevel(logging.INFO)

            # Create formatter and add it to the handlers
            formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
            file_handler.setFormatter(formatter)
            stream_handler.setFormatter(formatter)

            # Add handlers to the logger
            self.logger.addHandler(file_handler)
            self.logger.addHandler(stream_handler)

    def info(self, message: str):
        """
        Method to log information into the log file.

        :param message: str, message to passed on.
        """
        self.logger.info(message)

    def warning(self, message: str):
        """
        Method to log warnings into the log file.

        :param message: str, message to passed on.
        """
        self.logger.warning(message)

    def error(self, message: str):
        """
        Method to log errors into the log file.

        :param message: str, message to passed on.
        """
        self.logger.error(message)

    def __str__(self):
        return f"""
        Logger object
        Name: {self.name}
        Log file path: {self.file_path}
        """
