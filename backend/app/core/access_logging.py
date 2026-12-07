import logging


class UvicornAccessQueryFilter(logging.Filter):
    """アクセスログからクエリ文字列を除外する。"""

    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args

        if (
            record.msg != '%s - "%s %s HTTP/%s" %d'
            or not isinstance(args, tuple)
            or len(args) != 5
        ):
            return False

        path = args[2]

        if not isinstance(path, str):
            return False

        sanitized_path = path.partition("?")[0]

        record.args = (
            args[0],
            args[1],
            sanitized_path,
            args[3],
            args[4],
        )

        return True


def configure_access_logging() -> None:
    """Uvicornのアクセスログフィルターを設定する。"""

    logger = logging.getLogger("uvicorn.access")

    if not any(isinstance(item, UvicornAccessQueryFilter) for item in logger.filters):
        logger.addFilter(UvicornAccessQueryFilter())
