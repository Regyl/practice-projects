class TelegramDeliveryError(RuntimeError):
    """Telegram did not confirm delivery."""


class TelegramRateLimitError(TelegramDeliveryError):
    """Telegram requested a delay before future sends."""
