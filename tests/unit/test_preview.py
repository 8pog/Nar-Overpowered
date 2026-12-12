import json
from pathlib import Path
from nar.core.system_adapter import MockSystemAdapter
from nar.recovery.engine import BackupRecoveryEngine
from nar.localization.i18n import Translator


def test_translation_parity():
    def keys(d, prefix=""):
        for key, value in d.items():
            if isinstance(value, dict):
                yield from keys(value, prefix + key + ".")
            else:
                assert value
                yield prefix + key

    data = Translator()._data
    assert set(keys(data["en"])) == set(keys(data["ar"]))
    assert all(json.loads(Path("src/nar/localization/phrases.json").read_text("utf8")).values())


def test_tamper(tmp_path):
    r = BackupRecoveryEngine(MockSystemAdapter(), tmp_path / "data")
    r.begin_transaction("preview", "test")
    export = tmp_path / "export.json"
    r.export_backup(export)
    foreign = BackupRecoveryEngine(MockSystemAdapter(), tmp_path / "foreign")
    assert not foreign.import_backup(export).success
    export.write_text(export.read_text("utf8").replace("preview", "tamper"), encoding="utf8")
    assert not r.import_backup(export).success
    assert r.list_transactions()[0].module == "preview"
