
from .AuthenticationService import AuthenticationService


class AuthenticationManager:
    """
    Public interface for the Authentication Service.
    """

    def __init__(self, authentication_service):
        if not isinstance(authentication_service, AuthenticationService):
            raise TypeError(
                "authentication_service must be an AuthenticationService."
            )

        self.authentication_service = authentication_service

    def register_password(self, identity_id, password):
        return self.authentication_service.register_password(
            identity_id, password
        )

    def authenticate(self, identity_id, password):
        return self.authentication_service.authenticate(
            identity_id, password
        )

    def validate_session(self, session_token):
        return self.authentication_service.validate_session(session_token)

    def logout(self, session_token):
        return self.authentication_service.logout(session_token)

    def revoke_all_sessions(self, identity_id):
        return self.authentication_service.revoke_all_sessions(identity_id)

    def list_sessions(self, identity_id):
        return self.authentication_service.list_sessions(identity_id)

    def change_password(self, identity_id, current_password, new_password):
        return self.authentication_service.change_password(
            identity_id, current_password, new_password
        )

    def create_password_reset_token(self, identity_id):
        return self.authentication_service.create_password_reset_token(
            identity_id
        )

    def reset_password(self, reset_token, new_password):
        return self.authentication_service.reset_password(
            reset_token, new_password
        )

    def is_registered(self, identity_id):
        return self.authentication_service.is_registered(identity_id)
