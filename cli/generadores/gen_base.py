from abc import ABC, abstractmethod

class BaseGenerator(ABC):
    def __init__(self, output_path, callback_url):
        self.output_path = "./output/" + output_path
        self.callback_url = callback_url

    @abstractmethod
    def generate(self):
        pass