"""Speech ordering and failure handling without playing audio on the test host."""

import asyncio
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from wopr.config import WOPRConfig
from wopr.core.voice import VoiceSynthesizer
from wopr.session import Session


async def test_login_waits_for_both_utterances(monkeypatch):
    messages = []
    started = []
    first, second = asyncio.Event(), asyncio.Event()
    greeting, question = asyncio.Event(), asyncio.Event()

    async def play(text):
        started.append(text)
        if len(started) == 1:
            greeting.set()
            await first.wait()
        else:
            question.set()
            await second.wait()

    async def write(text):
        messages.append(text)

    config = WOPRConfig()
    config.audio.sound_effects = False
    read = AsyncMock(side_effect=["joshua", "quit"])
    session = Session(write, read, AsyncMock(), AsyncMock(), config=config, skip_intro=True, fast_mode=True)
    monkeypatch.setattr(session.voice, "_mac", True)
    monkeypatch.setattr(session.voice, "_say_mac", play)
    story = asyncio.create_task(session.run())
    try:
        await asyncio.wait_for(greeting.wait(), 2)
        await asyncio.sleep(.6)  # Exceed the old half-second gap.
        assert started == ["Greetings, Professor Falken."]
        assert "SHALL WE PLAY" not in "".join(messages)
        first.set()
        await asyncio.wait_for(question.wait(), 2)
        assert "SHALL WE PLAY A GAME?" in "".join(messages)
        assert started == ["Greetings, Professor Falken.", "Shall we play a game?"]
        await asyncio.sleep(1.1)  # A long utterance must outlast the text delay.
        assert read.await_count == 1
        second.set()
        await asyncio.wait_for(story, 2)
        assert read.await_count == 2
    finally:
        if not story.done():
            story.cancel()
            await asyncio.gather(story, return_exceptions=True)


async def test_mac_uses_native_command_and_configured_rate(monkeypatch):
    voice = VoiceSynthesizer(rate=135)
    monkeypatch.setattr(voice, "_mac", True)
    process = SimpleNamespace(returncode=0, communicate=AsyncMock(return_value=(None, b"")))
    spawn = AsyncMock(return_value=process)
    monkeypatch.setattr(asyncio, "create_subprocess_exec", spawn)
    await voice.speak_phrase("play_game")
    assert spawn.await_args.args == ("/usr/bin/say", "-v", "Fred", "-r", "135", "Shall we play a game?")
    process.communicate.assert_awaited_once()


async def test_mac_cancellation_reaps_child(monkeypatch):
    voice = VoiceSynthesizer()
    monkeypatch.setattr(voice, "_mac", True)
    launched = asyncio.Event()

    async def long_utterance():
        launched.set()
        await asyncio.Event().wait()

    process = SimpleNamespace(returncode=None, communicate=long_utterance, kill=Mock(), wait=AsyncMock())
    monkeypatch.setattr(asyncio, "create_subprocess_exec", AsyncMock(return_value=process))
    task = asyncio.create_task(voice.speak_phrase("greeting"))
    await asyncio.wait_for(launched.wait(), 1)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    process.kill.assert_called_once()
    process.wait.assert_awaited_once()


async def test_voice_failure_keeps_text_available(monkeypatch, caplog):
    voice = VoiceSynthesizer()
    monkeypatch.setattr(voice, "_mac", True)
    spawn = AsyncMock(side_effect=OSError("missing speech engine"))
    monkeypatch.setattr(asyncio, "create_subprocess_exec", spawn)
    await voice.speak_phrase("greeting")
    await voice.speak_phrase("play_game")
    assert not voice.enabled
    assert "missing speech engine" in caplog.text
    spawn.assert_awaited_once()


async def test_non_mac_engine_serializes_phrases(monkeypatch):
    voice = VoiceSynthesizer()
    monkeypatch.setattr(voice, "_mac", False)
    engine = Mock()
    monkeypatch.setitem(sys.modules, "pyttsx3", SimpleNamespace(init=Mock(return_value=engine)))
    try:
        await asyncio.gather(voice.speak_phrase("greeting"), voice.speak_phrase("play_game"))
        assert [call.args[0] for call in engine.say.call_args_list] == [
            "Greetings, Professor Falken.", "Shall we play a game?"
        ]
        assert engine.runAndWait.call_count == 2
    finally:
        voice.stop()


@pytest.mark.parametrize("flags", [{"no_voice": True}, {"no_sound": True}])
def test_silent_options_skip_speech(flags):
    session = Session(AsyncMock(), AsyncMock(), AsyncMock(), AsyncMock(), config=WOPRConfig(), **flags)
    try:
        assert session.voice is None
    finally:
        if session.audio:
            session.audio.cleanup()
