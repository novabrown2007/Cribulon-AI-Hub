
class ResourceManager:
    """Tracks resources and cleans them up in reverse order."""

    def __init__(self):
        self._resources = []
        self._closed = False

    @property
    def resource_count(self):
        return len(self._resources)

    @property
    def is_closed(self):
        return self._closed

    def register(self, resource, cleanup=None):
        if self._closed:
            raise RuntimeError(
                "Cannot register resources after cleanup."
            )

        if resource is None:
            raise ValueError(
                "Cannot register a None resource."
            )

        if cleanup is None:
            cleanup = getattr(resource, "close", None)

            if not callable(cleanup):
                cleanup = getattr(resource, "cleanup", None)

        if not callable(cleanup):
            raise ValueError(
                "A resource must have a cleanup method or callback."
            )

        self._resources.append(
            (resource, cleanup)
        )

        return resource

    def cleanup(self):
        if self._closed:
            return []

        errors = []

        while self._resources:
            resource, cleanup = self._resources.pop()

            try:
                cleanup()
            except Exception as exc:
                errors.append(exc)

        self._closed = True

        return errors

    def close(self):
        return self.cleanup()

    def __enter__(self):
        if self._closed:
            raise RuntimeError(
                "A closed resource manager cannot be reused."
            )

        return self

    def __exit__(self, exc_type, exc_value, traceback):
        errors = self.cleanup()

        if errors and exc_type is None:
            raise ExceptionGroup(
                "One or more test resources failed to clean up.",
                errors
            )

        return False
