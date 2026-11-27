"""Optional python-can SocketCAN adapters."""

from __future__ import annotations

from collections.abc import Iterator

from .codec import RawCanFrame


class SocketCanAdapter:
    """Thin CAN-FD adapter imported lazily for capture-only portability."""

    def __init__(self, channel: str = "vcan0") -> None:
        """Initialize a lazy SocketCAN bus."""
        import can

        self._can = can
        self._bus = can.Bus(interface="socketcan", channel=channel, fd=True)

    def send(self, frame: RawCanFrame) -> None:
        """Transmit one extended CAN-FD frame."""
        self._bus.send(
            self._can.Message(
                arbitration_id=frame.can_id,
                data=frame.data,
                is_extended_id=frame.is_extended_id,
                is_fd=frame.is_fd,
            )
        )

    def receive(self, timeout: float = 0.1) -> Iterator[RawCanFrame]:
        """Yield available frames until the timeout expires."""
        while (message := self._bus.recv(timeout)) is not None:
            yield RawCanFrame(
                message.arbitration_id, bytes(message.data), message.is_extended_id, message.is_fd
            )
