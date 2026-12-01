class DatabaseServiceError(Exception):
    pass


class DatabaseConnectionError(DatabaseServiceError):
    pass


class DatabaseQueryError(DatabaseServiceError):
    pass


class DatabaseTableError(DatabaseServiceError):
    pass


class DatabaseTransactionError(DatabaseServiceError):
    pass
