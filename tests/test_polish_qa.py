"""The prepared runner preserves evidence and stops on window loss."""
import importlib.util
import json
import io
from pathlib import Path
import sys
import tarfile
import pytest

TOOLS=Path(__file__).parents[1]/'tools'
sys.path.insert(0,str(TOOLS))
spec=importlib.util.spec_from_file_location('polish_qa',TOOLS/'polish_qa.py')
qa=importlib.util.module_from_spec(spec);spec.loader.exec_module(qa)
sys.path.remove(str(TOOLS))


@pytest.mark.parametrize('diagnostic',(False,True))
def test_runner_stops_after_focus_loss_and_preserves_the_report(tmp_path,monkeypatch,diagnostic):
    output=tmp_path/'round'
    calls=[]
    def execute(command,**kwargs):
        calls.append(command)
        report=dict(valid_sample=True,eligible_fps_baseline=not diagnostic,minimized_frames=0,unfocused_frames=1)
        if diagnostic:report['tail_diagnostics']={}
        (output/'first.json').write_text(json.dumps(report))
    monkeypatch.setattr(qa.subprocess,'run',execute)
    with pytest.raises(RuntimeError,match='Invalid window'):
        qa.run([dict(name='first',command=['fixture']),dict(name='second',command=['not-run'])],output)
    assert calls==[['fixture']] and (output/'first.json').is_file()
    assert json.loads((output/'run.json').read_text())['status']=='interrupted_or_failed'
    with pytest.raises(FileExistsError):qa.run([],output)


def test_runner_does_not_turn_process_failure_into_an_acceptance_result(tmp_path,monkeypatch):
    def fail(*args,**kwargs):raise qa.subprocess.CalledProcessError(1,['fixture'])
    monkeypatch.setattr(qa.subprocess,'run',fail)
    output=tmp_path/'failed'
    with pytest.raises(qa.subprocess.CalledProcessError):qa.run([dict(name='broken',command=['fixture'])],output)
    assert json.loads((output/'run.json').read_text())['status']=='interrupted_or_failed'
    assert not (output/'gate.json').exists()


def test_reference_verification_allows_line_endings_but_rejects_changed_game_code(tmp_path,monkeypatch):
    stream=io.BytesIO()
    with tarfile.open(fileobj=stream,mode='w') as archive:
        member=tarfile.TarInfo('src/vigilia/game.py');payload=b'original\n'
        member.size=len(payload);archive.addfile(member,io.BytesIO(payload))
    monkeypatch.setattr(qa.subprocess,'check_output',lambda *args,**kwargs:stream.getvalue())
    source=tmp_path/'src/vigilia/game.py';source.parent.mkdir(parents=True)
    source.write_bytes(b'original\r\n')
    assert qa.verify_reference(tmp_path)['files']==1
    source.write_bytes(b'changed\n')
    with pytest.raises(ValueError,match='reference differs'):qa.verify_reference(tmp_path)
    source.write_bytes(b'original\n');source.with_name('extra.py').write_bytes(b'new\n')
    with pytest.raises(ValueError,match='Unexpected reference modules'):qa.verify_reference(tmp_path)
