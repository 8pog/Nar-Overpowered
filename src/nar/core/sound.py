"""Optional subtle UI sound feedback (disabled by default, muted in Gaming Mode)."""

from __future__ import annotations

from nar.core.paths import get_asset_path


class SoundManager:
    def __init__(self) -> None:
        self.enabled: bool = False
        self.volume: float = 0.45
        self.muted_by_gaming: bool = False
        self._effects: dict[str, object] = {}

    def configure(self, enabled: bool, volume: float, muted_by_gaming: bool = False) -> None:
        self.enabled = enabled
        self.volume = max(0.0, min(1.0, volume))
        self.muted_by_gaming = muted_by_gaming

    def play(self, name: str) -> None:
        if not self.enabled or self.muted_by_gaming or self.volume <= 0.0:
            return
        wav = get_asset_path("audio", f"{name}.wav")
        if not wav.exists():
            return
        try:
            from PySide6.QtCore import QUrl
            from PySide6.QtMultimedia import QSoundEffect

            eff = self._effects.get(name)
            if eff is None:
                eff = QSoundEffect()
                eff.setSource(QUrl.fromLocalFile(str(wav)))
                self._effects[name] = eff
            eff.setVolume(self.volume)
            eff.play()
        except Exception:
            import threading

            if getattr(self, "worker", None) and self.worker.is_alive():
                return

            def play_sample():
                try:
                    import wave, io, array, winsound

                    data = io.BytesIO()
                    with wave.open(str(wav), "rb") as src, wave.open(data, "wb") as dst:
                        if src.getsampwidth() != 2:
                            return
                        dst.setparams(src.getparams())
                        values = array.array("h", src.readframes(src.getnframes()))
                        dst.writeframes(array.array("h", (round(x * self.volume) for x in values)).tobytes())
                    winsound.PlaySound(data.getvalue(), winsound.SND_MEMORY | winsound.SND_NODEFAULT)
                except (ImportError, OSError, RuntimeError, wave.Error):
                    return

            self.worker = threading.Thread(target=play_sample, daemon=True)
            self.worker.start()
