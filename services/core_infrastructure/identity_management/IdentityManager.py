
from .IdentityService import IdentityService
from .IdentityExceptions import IdentityConfigurationError


class IdentityManager:
    """
    Public interface for consuming Identity Management.
    """

    def __init__(self, identity_service):
        if not isinstance(identity_service, IdentityService):
            raise IdentityConfigurationError(
                "A valid IdentityService instance is required."
            )

        self.identity_service = identity_service

    def create_identity(self, *args, **kwargs):
        return self.identity_service.create_identity(
            *args,
            **kwargs
        )

    def get_identity(self, identity_id):
        return self.identity_service.get_identity(
            identity_id
        )

    def update_identity(self, identity_id, **kwargs):
        return self.identity_service.update_identity(
            identity_id,
            **kwargs
        )

    def deactivate_identity(self, identity_id):
        return self.identity_service.deactivate_identity(
            identity_id
        )

    def reactivate_identity(self, identity_id):
        return self.identity_service.reactivate_identity(
            identity_id
        )

    def delete_identity(self, identity_id):
        return self.identity_service.delete_identity(
            identity_id
        )

    def identity_exists(self, identity_id):
        return self.identity_service.identity_exists(
            identity_id
        )

    def list_identities(self, include_inactive=True):
        return self.identity_service.list_identities(
            include_inactive
        )

    def get_credential_store(self):
        return self.identity_service.get_credential_store()
