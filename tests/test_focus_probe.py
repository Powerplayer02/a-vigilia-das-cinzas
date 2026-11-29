"""Focus metadata is optional, bounded and excludes private window titles/paths."""
import importlib.util
from pathlib import Path

spec=importlib.util.spec_from_file_location('focus_probe',Path(__file__).parents[1]/'tools/focus_probe.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def test_unsupported_platform_is_a_nonfatal_metadata_result(monkeypatch):
    monkeypatch.setattr(module.sys,'platform','other')
    assert module.foreground_process()=={'supported':False}


def test_available_metadata_contains_no_window_titles_or_full_paths():
    result=module.foreground_process()
    assert set(result)<={'supported','foreground_pid','benchmark_pid','same_process','process_name'}
    if result.get('process_name'):
        assert '/' not in result['process_name'] and '\\' not in result['process_name']
