from abc import ABC, abstractmethod


class Watcher(ABC):
    def __init__(self, *args):
        self.senders = args # It will be an array of Senders
    
    @abstractmethod
    def watch(self, func):
        pass
