"""Optional python-can SocketCAN adapters."""

from __future__ import annotations

from collections.abc import Iterator
from types import TracebackType
from typing import Self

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

    def __enter__(self) -> Self:
        """Keep the bus open for the mission lifetime."""
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Release the kernel socket."""
        self._bus.shutdown()

    def receive_one(self, timeout: float) -> RawCanFrame | None:
        """Receive one frame and remove only standard CAN-FD zero padding."""
        message = self._bus.recv(timeout)
        if message is None:
            return None
        data = bytes(message.data)
        # Garuda v1 has a 20-byte header, four bytes per channel, and a four-byte CRC.
        if len(data) >= 24 and data[0] == 1:
            length = 24 + 4 * data[19]
            dlc_length = next((n for n in (24, 32, 48, 64) if n >= length), None)
            if len(data) == dlc_length and not any(data[length:]):
                data = data[:length]
        return RawCanFrame(message.arbitration_id, data, message.is_extended_id, message.is_fd)

    def receive(self, timeout: float = 0.1) -> Iterator[RawCanFrame]:
        """Yield available frames until the timeout expires."""
        while (frame := self.receive_one(timeout)) is not None:
            yield frame
