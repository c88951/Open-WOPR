"""Text-to-speech voice synthesis for WOPR."""

import asyncio
import logging
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from typing import ClassVar

log = logging.getLogger(__name__)


class VoiceSynthesizer:
    """Cross-platform text-to-speech wrapper."""

    # Key phrases that WOPR speaks
    PHRASES: ClassVar[dict[str, str]] = {
        "greeting": "Greetings, Professor Falken.",
        "play_game": "Shall we play a game?",
        "prefer_chess": "Wouldn't you prefer a good game of chess?",
        "strange_game": "A strange game.",
        "only_winning_move": "The only winning move is not to play.",
        "nice_chess": "How about a nice game of chess?",
        "winner_none": "Winner: None.",
        "fine": "Fine.",
        "which_side": "Which side do you want?",
    }

    def __init__(self, enabled: bool = True, rate: int = 140) -> None:
        self._enabled = enabled
        self._rate = rate
        self._mac = sys.platform == "darwin"
        self._lock = asyncio.Lock()
        self._engine = None
        self._worker = None

    async def _say_mac(self, text: str) -> None:
        # Native say owns its Cocoa event loop and exits after the utterance.
        process = await asyncio.create_subprocess_exec(
            "/usr/bin/say", "-v", "Fred", "-r", str(self._rate), text,
            stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            _, error = await process.communicate()
        finally:
            if process.returncode is None:
                with suppress(ProcessLookupError):
                    process.kill()
                await process.wait()
        if process.returncode:
            raise RuntimeError(error.decode(errors="replace").strip() or f"say exited {process.returncode}")

    def _say_system(self, text: str) -> None:
        # Create and drive the OS speech engine on the same dedicated thread.
        if self._engine is None:
            import pyttsx3

            self._engine = pyttsx3.init()
        self._engine.setProperty("rate", self._rate)
        self._engine.say(text)
        self._engine.runAndWait()

    async def speak(self, text: str) -> None:
        """Finish the current line before starting the next, without blocking the UI."""
        async with self._lock:
            if not self._enabled:
                return
            try:
                if self._mac:
                    playback = self._say_mac(text)
                else:
                    if self._worker is None:
                        self._worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="wopr-voice")
                    playback = asyncio.get_running_loop().run_in_executor(self._worker, self._say_system, text)
                await asyncio.wait_for(playback, timeout=20)
            except (OSError, RuntimeError, ImportError, ValueError, asyncio.TimeoutError) as exc:
                # Speech is optional. Keep the text path playable and expose the failure.
                self._enabled = False
                log.warning("WOPR speech disabled for this session (%r)", exc)

    async def speak_phrase(self, phrase_key: str) -> None:
        if phrase_key in self.PHRASES:
            await self.speak(self.PHRASES[phrase_key])

    def stop(self) -> None:
        if self._worker:
            self._worker.shutdown(wait=False, cancel_futures=True)
            self._worker = None

    @property
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        self._enabled = value

    def set_rate(self, rate: int) -> None:
        self._rate = rate
