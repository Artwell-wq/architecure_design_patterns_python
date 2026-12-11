class Requests:
    """Singleton that holds the request counter for the whole process.

    Call Requests.get_instance(); never build it with Requests() elsewhere.
    The first call creates the object, every later call returns the same one.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.count = 0
            cls._instance.last_path = None
            cls._instance.last_seconds = None
        return cls._instance

    @classmethod
    def get_instance(cls):
        return cls()
